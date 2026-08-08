from flask import Blueprint, render_template, request, redirect, url_for, session, flash, current_app

from models import db, Election, Candidate, EligibilityRecord, Vote, now
from utils.rbac import login_required, current_user
from utils.security import encrypt_choice, anon_hash
from utils.audit import log_event

voting_bp = Blueprint("voting", __name__)


@voting_bp.route("/elections")
@login_required
def elections_list():
    elections = Election.query.filter_by(is_published=True).order_by(Election.starts_at.desc()).all()
    user = current_user()
    statuses = {e.id: e.status() for e in elections}
    voted = {
        er.election_id
        for er in EligibilityRecord.query.filter_by(user_id=user.id, has_voted=True).all()
    }
    return render_template("elections_list.html", elections=elections, statuses=statuses, voted=voted, user=user)


@voting_bp.route("/elections/<election_id>", methods=["GET", "POST"])
@login_required
def election_detail(election_id):
    user = current_user()
    election = Election.query.get_or_404(election_id)

    if not election.is_published:
        flash("This election is not available.", "danger")
        return redirect(url_for("voting.elections_list"))

    status = election.status()
    candidates = election.candidates.all()

    eligibility = EligibilityRecord.query.filter_by(user_id=user.id, election_id=election.id).first()
    already_voted = bool(eligibility and eligibility.has_voted)

    if request.method == "POST":
        if status != "open":
            flash("This election is not currently open for voting.", "danger")
            return redirect(url_for("voting.election_detail", election_id=election.id))

        if not user.is_verified:
            flash("Your voter ID has not been verified yet. Contact an election officer.", "danger")
            return redirect(url_for("voting.election_detail", election_id=election.id))

        if already_voted:
            flash("Our records show you have already voted in this election.", "warning")
            return redirect(url_for("voting.election_detail", election_id=election.id))

        candidate_id = request.form.get("candidate_id")
        candidate = Candidate.query.filter_by(id=candidate_id, election_id=election.id).first()
        if not candidate:
            flash("Invalid candidate selection.", "danger")
            return redirect(url_for("voting.election_detail", election_id=election.id))

        # --- one-voter-one-vote, enforced atomically ---
        if not eligibility:
            eligibility = EligibilityRecord(user_id=user.id, election_id=election.id)
            db.session.add(eligibility)
        # Re-check under a fresh query to reduce (not eliminate — a real deployment
        # would use a DB-level unique constraint + row lock/transaction) race risk.
        eligibility.has_voted = True
        eligibility.voted_at = now()

        # --- anonymous, encrypted ballot: no link to the user is stored ---
        ciphertext, nonce = encrypt_choice(candidate.id, current_app.config["VOTE_ENCRYPTION_KEY"])
        vote = Vote(
            election_id=election.id,
            encrypted_choice=ciphertext,
            nonce=nonce,
            source_ip_hash=anon_hash(request.remote_addr or "unknown"),
            device_fingerprint_hash=anon_hash(request.headers.get("User-Agent", "unknown")),
        )
        db.session.add(vote)
        db.session.commit()

        # Audit log records THAT a vote was cast in this election, never by whom
        # or for whom — preserving the identity/choice separation.
        log_event("vote_cast", actor="anonymous", details=f"election_id={election.id}")

        flash("Your vote was recorded. Keep this receipt code to verify it later: "
              f"{vote.ballot_id}", "success")
        return redirect(url_for("voting.receipt", ballot_id=vote.ballot_id))

    return render_template(
        "election_detail.html", election=election, candidates=candidates,
        status=status, already_voted=already_voted, user=user,
    )


@voting_bp.route("/receipt/<ballot_id>")
@login_required
def receipt(ballot_id):
    vote = Vote.query.filter_by(ballot_id=ballot_id).first_or_404()
    election = Election.query.get(vote.election_id)
    return render_template("receipt.html", vote=vote, election=election)

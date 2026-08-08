import io
import csv
import datetime as dt
from collections import Counter

from flask import (
    Blueprint, render_template, request, redirect, url_for, flash,
    current_app, send_file, jsonify
)

from models import db, User, Election, Candidate, Vote, EligibilityRecord, AuditLog, LoginAttempt
from utils.rbac import roles_required, current_user
from utils.security import decrypt_choice
from utils.audit import log_event, verify_chain

admin_bp = Blueprint("admin", __name__)


def _tally(election: Election):
    votes = Vote.query.filter_by(election_id=election.id).all()
    counts = Counter()
    for v in votes:
        try:
            candidate_id = decrypt_choice(v.encrypted_choice, v.nonce, current_app.config["VOTE_ENCRYPTION_KEY"])
            counts[candidate_id] += 1
        except Exception:
            # Ciphertext failed authentication -> tampering detected, flagged not counted.
            continue
    results = []
    for c in election.candidates.all():
        results.append({"candidate": c, "votes": counts.get(c.id, 0)})
    results.sort(key=lambda r: r["votes"], reverse=True)
    return results, len(votes)


@admin_bp.route("/admin")
@roles_required("admin", "election_officer")
def dashboard():
    elections = Election.query.order_by(Election.created_at.desc()).all()
    total_voters = User.query.filter_by(role="voter").count()
    verified_voters = User.query.filter_by(role="voter", is_verified=True).count()
    high_risk_events = LoginAttempt.query.filter_by(risk_level="HIGH").order_by(
        LoginAttempt.created_at.desc()).limit(10).all()
    chain_ok, broken_id = verify_chain()

    stats_per_election = {}
    for e in elections:
        results, total_votes = _tally(e)
        stats_per_election[e.id] = {"results": results, "total_votes": total_votes, "status": e.status()}

    return render_template(
        "admin_dashboard.html", elections=elections, total_voters=total_voters,
        verified_voters=verified_voters, high_risk_events=high_risk_events,
        chain_ok=chain_ok, broken_id=broken_id, stats=stats_per_election, user=current_user(),
    )


@admin_bp.route("/admin/elections/new", methods=["GET", "POST"])
@roles_required("admin", "election_officer")
def new_election():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        starts_at = dt.datetime.fromisoformat(request.form.get("starts_at"))
        ends_at = dt.datetime.fromisoformat(request.form.get("ends_at"))

        if not title or ends_at <= starts_at:
            flash("Title is required and end time must be after start time.", "danger")
            return render_template("election_form.html")

        election = Election(
            title=title, description=description, starts_at=starts_at, ends_at=ends_at,
            created_by=current_user().id, is_published=False,
        )
        db.session.add(election)
        db.session.commit()
        log_event("election_created", actor=current_user().email, details=title)
        flash("Election created as a draft. Add candidates, then publish it.", "success")
        return redirect(url_for("admin.manage_election", election_id=election.id))

    return render_template("election_form.html")


@admin_bp.route("/admin/elections/<election_id>", methods=["GET", "POST"])
@roles_required("admin", "election_officer")
def manage_election(election_id):
    election = Election.query.get_or_404(election_id)

    if request.method == "POST":
        action = request.form.get("action")
        if action == "add_candidate":
            name = request.form.get("name", "").strip()
            party = request.form.get("party", "").strip()
            bio = request.form.get("bio", "").strip()
            if name:
                db.session.add(Candidate(election_id=election.id, name=name, party=party, bio=bio))
                db.session.commit()
                log_event("candidate_added", actor=current_user().email, details=f"{name} -> {election.title}")
        elif action == "publish":
            if election.candidates.count() < 2:
                flash("Add at least two candidates before publishing.", "danger")
            else:
                election.is_published = True
                db.session.commit()
                log_event("election_published", actor=current_user().email, details=election.title)
        elif action == "unpublish":
            election.is_published = False
            db.session.commit()
            log_event("election_unpublished", actor=current_user().email, details=election.title)
        return redirect(url_for("admin.manage_election", election_id=election.id))

    candidates = election.candidates.all()
    results, total_votes = _tally(election)
    return render_template(
        "election_manage.html", election=election, candidates=candidates,
        results=results, total_votes=total_votes, status=election.status(),
    )


@admin_bp.route("/admin/voters")
@roles_required("admin", "election_officer")
def manage_voters():
    voters = User.query.filter_by(role="voter").order_by(User.created_at.desc()).all()
    return render_template("manage_voters.html", voters=voters)


@admin_bp.route("/admin/voters/<user_id>/verify", methods=["POST"])
@roles_required("admin", "election_officer")
def verify_voter(user_id):
    voter = User.query.get_or_404(user_id)
    voter.is_verified = True
    db.session.commit()
    log_event("voter_id_verified", actor=current_user().email, details=voter.email)
    flash(f"{voter.full_name} verified.", "success")
    return redirect(url_for("admin.manage_voters"))


@admin_bp.route("/admin/voters/<user_id>/toggle-lock", methods=["POST"])
@roles_required("admin", "election_officer")
def toggle_lock(user_id):
    voter = User.query.get_or_404(user_id)
    voter.is_active = not voter.is_active
    db.session.commit()
    log_event("voter_lock_toggled", actor=current_user().email,
               details=f"{voter.email} active={voter.is_active}")
    flash(f"{voter.full_name} is now {'active' if voter.is_active else 'locked'}.", "info")
    return redirect(url_for("admin.manage_voters"))


@admin_bp.route("/admin/audit-log")
@roles_required("admin", "election_officer")
def audit_log():
    entries = AuditLog.query.order_by(AuditLog.id.desc()).limit(300).all()
    chain_ok, broken_id = verify_chain()
    return render_template("audit_log.html", entries=entries, chain_ok=chain_ok, broken_id=broken_id)


@admin_bp.route("/admin/elections/<election_id>/export.csv")
@roles_required("admin", "election_officer")
def export_csv(election_id):
    election = Election.query.get_or_404(election_id)
    results, total_votes = _tally(election)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Election", election.title])
    writer.writerow(["Exported at (UTC)", dt.datetime.utcnow().isoformat()])
    writer.writerow([])
    writer.writerow(["Candidate", "Party", "Votes", "Vote %"])
    for r in results:
        pct = (r["votes"] / total_votes * 100) if total_votes else 0
        writer.writerow([r["candidate"].name, r["candidate"].party or "", r["votes"], f"{pct:.1f}%"])
    writer.writerow([])
    writer.writerow(["Total ballots cast", total_votes])

    mem = io.BytesIO(buf.getvalue().encode("utf-8"))
    log_event("report_exported", actor=current_user().email, details=f"csv:{election.title}")
    return send_file(mem, mimetype="text/csv", as_attachment=True,
                      download_name=f"{election.title.replace(' ', '_')}_results.csv")


@admin_bp.route("/admin/elections/<election_id>/export.pdf")
@roles_required("admin", "election_officer")
def export_pdf(election_id):
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import inch

    election = Election.query.get_or_404(election_id)
    results, total_votes = _tally(election)

    mem = io.BytesIO()
    c = canvas.Canvas(mem, pagesize=letter)
    width, height = letter
    y = height - inch

    c.setFont("Helvetica-Bold", 16)
    c.drawString(inch, y, f"Election Report: {election.title}")
    y -= 0.3 * inch
    c.setFont("Helvetica", 10)
    c.drawString(inch, y, f"Status: {election.status()}   Exported: {dt.datetime.utcnow().isoformat()} UTC")
    y -= 0.2 * inch
    c.drawString(inch, y, f"Total ballots cast: {total_votes}")
    y -= 0.4 * inch

    c.setFont("Helvetica-Bold", 11)
    c.drawString(inch, y, "Candidate")
    c.drawString(4 * inch, y, "Votes")
    c.drawString(5 * inch, y, "%")
    y -= 0.2 * inch
    c.setFont("Helvetica", 10)
    for r in results:
        pct = (r["votes"] / total_votes * 100) if total_votes else 0
        c.drawString(inch, y, r["candidate"].name)
        c.drawString(4 * inch, y, str(r["votes"]))
        c.drawString(5 * inch, y, f"{pct:.1f}%")
        y -= 0.2 * inch
        if y < inch:
            c.showPage()
            y = height - inch

    c.save()
    mem.seek(0)
    log_event("report_exported", actor=current_user().email, details=f"pdf:{election.title}")
    return send_file(mem, mimetype="application/pdf", as_attachment=True,
                      download_name=f"{election.title.replace(' ', '_')}_results.pdf")


@admin_bp.route("/admin/api/live-stats/<election_id>")
@roles_required("admin", "election_officer")
def live_stats(election_id):
    election = Election.query.get_or_404(election_id)
    results, total_votes = _tally(election)
    return jsonify({
        "election": election.title,
        "status": election.status(),
        "total_votes": total_votes,
        "results": [{"name": r["candidate"].name, "votes": r["votes"]} for r in results],
    })

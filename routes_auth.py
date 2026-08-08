import datetime as dt

from flask import Blueprint, render_template, request, redirect, url_for, session, flash, current_app

from models import db, User, OTPCode, LoginAttempt
from utils.security import (
    hash_password, verify_password, generate_mfa_secret, gen_otp_code,
    hash_code, anon_hash, utcnow,
)
from utils.fraud import assess_login_risk
from utils.audit import log_event

auth_bp = Blueprint("auth", __name__)

# In a real deployment this sends via an email/SMS provider. For this demo,
# OTPs are printed to the server console/log instead of being emailed, so the
# whole flow works with zero external configuration.
def _deliver_otp(user: User, code: str, purpose: str):
    print(f"\n[OTP] {purpose.upper()} code for {user.email}: {code}  (valid 5 min)\n")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        voter_id_number = request.form.get("voter_id_number", "").strip()

        if not full_name or not email or not password or not voter_id_number:
            flash("All fields are required.", "danger")
            return render_template("register.html")

        if User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "danger")
            return render_template("register.html")

        if User.query.filter_by(voter_id_number=voter_id_number).first():
            flash("That voter ID number is already registered.", "danger")
            return render_template("register.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "danger")
            return render_template("register.html")

        user = User(
            full_name=full_name,
            email=email,
            password_hash=hash_password(password),
            voter_id_number=voter_id_number,
            role="voter",
            is_verified=False,   # an election officer/admin must verify voter ID
            mfa_secret=generate_mfa_secret(),
        )
        db.session.add(user)
        db.session.commit()
        log_event("user_registered", actor=email, details=f"voter_id={voter_id_number}")
        flash("Account created. An election officer must verify your voter ID before you can vote. "
              "You can log in now.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()
        ip_hash = anon_hash(request.remote_addr or "unknown")
        ua_hash = anon_hash(request.headers.get("User-Agent", "unknown"))

        success = bool(user) and user.is_active and verify_password(password, user.password_hash)

        if user:
            is_new_device = session.get("device_seen") != ua_hash
            risk = assess_login_risk(user.id, ip_hash, success, is_new_device)

            attempt = LoginAttempt(
                user_id=user.id, email_tried=email, success=success,
                ip_hash=ip_hash, user_agent_hash=ua_hash,
                risk_score=risk["score"], risk_level=risk["level"],
            )
            db.session.add(attempt)
            db.session.commit()

            if risk["level"] == "HIGH":
                log_event("suspicious_login", actor=email,
                           details=f"risk={risk}")

            if not user.is_active:
                flash("This account is locked. Contact an election officer.", "danger")
                return render_template("login.html")

            if not success:
                _lock_if_needed(user)
                flash("Invalid email or password.", "danger")
                return render_template("login.html")

            # Password correct -> issue OTP for MFA step, don't fully log in yet.
            code = gen_otp_code()
            otp = OTPCode(
                user_id=user.id, code_hash=hash_code(code), purpose="login",
                expires_at=utcnow() + dt.timedelta(seconds=current_app.config["OTP_VALID_SECONDS"]),
            )
            db.session.add(otp)
            db.session.commit()
            _deliver_otp(user, code, "login")

            session["pending_user_id"] = user.id
            session["device_seen"] = ua_hash
            session["login_risk"] = risk["level"]
            return redirect(url_for("auth.verify_otp"))
        else:
            flash("Invalid email or password.", "danger")
            return render_template("login.html")

    return render_template("login.html")


def _lock_if_needed(user: User):
    window_start = utcnow() - dt.timedelta(minutes=current_app.config["LOGIN_WINDOW_MIN"])
    recent_failures = LoginAttempt.query.filter(
        LoginAttempt.user_id == user.id,
        LoginAttempt.success.is_(False),
        LoginAttempt.created_at >= window_start,
    ).count()
    if recent_failures >= current_app.config["MAX_FAILED_LOGINS"]:
        user.is_active = False
        db.session.commit()
        log_event("account_locked", actor=user.email,
                   details=f"{recent_failures} failed attempts in {current_app.config['LOGIN_WINDOW_MIN']}min")


@auth_bp.route("/verify-otp", methods=["GET", "POST"])
def verify_otp():
    pending_id = session.get("pending_user_id")
    if not pending_id:
        return redirect(url_for("auth.login"))
    user = User.query.get(pending_id)

    if request.method == "POST":
        code = request.form.get("code", "").strip()
        otp = (
            OTPCode.query.filter_by(user_id=user.id, purpose="login", used=False)
            .order_by(OTPCode.created_at.desc())
            .first()
        )
        if not otp or otp.expires_at < utcnow():
            flash("Code expired. Please log in again to receive a new one.", "danger")
            session.pop("pending_user_id", None)
            return redirect(url_for("auth.login"))

        if otp.code_hash != hash_code(code):
            flash("Incorrect code.", "danger")
            return render_template("verify_otp.html", email=user.email)

        otp.used = True
        db.session.commit()

        session["user_id"] = user.id
        session["mfa_passed"] = True
        session["role"] = user.role
        session.pop("pending_user_id", None)

        log_event("login_success", actor=user.email, details=f"risk={session.get('login_risk')}")
        flash(f"Welcome back, {user.full_name}.", "success")

        if user.role == "admin":
            return redirect(url_for("admin.dashboard"))
        if user.role == "election_officer":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("voting.elections_list"))

    return render_template("verify_otp.html", email=user.email)


@auth_bp.route("/logout")
def logout():
    user = None
    if session.get("user_id"):
        from models import User as U
        user = U.query.get(session["user_id"])
    session.clear()
    if user:
        log_event("logout", actor=user.email)
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))

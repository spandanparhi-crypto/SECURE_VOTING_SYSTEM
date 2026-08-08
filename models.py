import uuid
import datetime as dt

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def _uuid():
    return str(uuid.uuid4())


def now():
    return dt.datetime.utcnow()


class User(db.Model):
    """
    A registered person. Role determines what they can do:
      - voter            : can cast one vote per election they're eligible for
      - election_officer : manages candidates/elections, cannot vote-admin results
      - admin             : full control
    Identity fields (name/email/voter_id_number) are kept ONLY here, in the
    user/eligibility layer. The Vote table below never references this table,
    so a vote can never be traced back to a user through a foreign key.
    """
    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.LargeBinary, nullable=False)
    role = db.Column(db.String(20), nullable=False, default="voter")  # voter/election_officer/admin

    # Government / institutional voter ID used only for eligibility verification.
    voter_id_number = db.Column(db.String(64), unique=True, nullable=True)
    is_verified = db.Column(db.Boolean, default=False)  # ID verified by officer/admin
    is_active = db.Column(db.Boolean, default=True)      # false = locked/suspended

    mfa_secret = db.Column(db.String(32), nullable=True)  # base32 TOTP secret
    mfa_enabled = db.Column(db.Boolean, default=True)

    created_at = db.Column(db.DateTime, default=now)

    login_attempts = db.relationship("LoginAttempt", backref="user", lazy="dynamic")


class Election(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    starts_at = db.Column(db.DateTime, nullable=False)
    ends_at = db.Column(db.DateTime, nullable=False)
    is_published = db.Column(db.Boolean, default=False)
    created_by = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=now)

    candidates = db.relationship("Candidate", backref="election", lazy="dynamic",
                                  cascade="all, delete-orphan")

    def status(self):
        n = now()
        if not self.is_published:
            return "draft"
        if n < self.starts_at:
            return "scheduled"
        if n > self.ends_at:
            return "closed"
        return "open"


class Candidate(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    election_id = db.Column(db.String(36), db.ForeignKey("election.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    party = db.Column(db.String(120), nullable=True)
    bio = db.Column(db.Text, nullable=True)


class EligibilityRecord(db.Model):
    """
    Tracks ONLY whether a given user has voted in a given election.
    Deliberately holds no candidate/choice information — this is the sole
    link between identity and "did they vote", kept separate from the
    anonymous Vote table below so a choice can never be tied back to a person.
    """
    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False)
    election_id = db.Column(db.String(36), db.ForeignKey("election.id"), nullable=False)
    has_voted = db.Column(db.Boolean, default=False)
    voted_at = db.Column(db.DateTime, nullable=True)

    __table_args__ = (db.UniqueConstraint("user_id", "election_id", name="uq_user_election"),)


class Vote(db.Model):
    """
    An anonymous ballot. No voter_id / user_id column exists on this model
    by design. candidate_id is stored encrypted (AES-GCM); ballot_id is a
    random token given to the voter as a receipt so they can verify their
    ballot was recorded (without revealing their choice to anyone else).
    """
    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    ballot_id = db.Column(db.String(36), unique=True, nullable=False, default=_uuid)
    election_id = db.Column(db.String(36), db.ForeignKey("election.id"), nullable=False)
    encrypted_choice = db.Column(db.LargeBinary, nullable=False)  # AES-GCM ciphertext of candidate_id
    nonce = db.Column(db.LargeBinary, nullable=False)
    cast_at = db.Column(db.DateTime, default=now)
    # Coarse metadata only, used for fraud-detection features — never identity.
    source_ip_hash = db.Column(db.String(64), nullable=True)
    device_fingerprint_hash = db.Column(db.String(64), nullable=True)


class AuditLog(db.Model):
    """
    Tamper-evident append-only log. Each entry stores a SHA-256 hash of its
    own contents chained to the previous entry's hash (like a mini
    blockchain-of-one), so any retroactive edit or deletion breaks the chain
    and is detectable by verify_chain().
    """
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    timestamp = db.Column(db.DateTime, default=now)
    event_type = db.Column(db.String(64), nullable=False)
    actor = db.Column(db.String(120), nullable=True)  # email or "system"
    details = db.Column(db.Text, nullable=True)
    prev_hash = db.Column(db.String(64), nullable=False)
    entry_hash = db.Column(db.String(64), nullable=False)


class LoginAttempt(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=True)
    email_tried = db.Column(db.String(120), nullable=True)
    success = db.Column(db.Boolean, default=False)
    ip_hash = db.Column(db.String(64), nullable=True)
    user_agent_hash = db.Column(db.String(64), nullable=True)
    risk_score = db.Column(db.Float, default=0.0)
    risk_level = db.Column(db.String(16), default="LOW")
    created_at = db.Column(db.DateTime, default=now)


class OTPCode(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False)
    code_hash = db.Column(db.String(128), nullable=False)
    purpose = db.Column(db.String(32), default="login")  # login/register
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=now)

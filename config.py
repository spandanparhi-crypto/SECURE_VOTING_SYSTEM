import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # NOTE: In production these MUST come from environment variables / a secrets
    # manager, never hard-coded. Defaults here are only for local dev/demo use.
    SECRET_KEY = os.environ.get("VOTING_SECRET_KEY", "dev-secret-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "VOTING_DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'voting.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # AES-256 key used to encrypt vote payloads at rest.
    # Must be 32 bytes (base64-encoded 32-byte key) in production, injected via env var.
    VOTE_ENCRYPTION_KEY = os.environ.get("VOTE_ENCRYPTION_KEY", "dev-only-32-byte-key-please-change!!")

    # How many failed logins within LOGIN_WINDOW_MIN before an account is
    # temporarily locked and flagged for review.
    MAX_FAILED_LOGINS = 5
    LOGIN_WINDOW_MIN = 15

    OTP_VALID_SECONDS = 300  # 5 minutes
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

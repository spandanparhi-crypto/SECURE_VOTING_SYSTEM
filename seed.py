"""
Run once to create an initial admin account:
    python seed.py
"""
import datetime as dt
from app import create_app
from models import db, User, Election, Candidate
from utils.security import hash_password, generate_mfa_secret
from utils.audit import log_event

ADMIN_EMAIL = "admin@voting.local"
ADMIN_PASSWORD = "ChangeMe123!"  # CHANGE THIS after first login in a real deployment

app = create_app()

with app.app_context():
    if not User.query.filter_by(email=ADMIN_EMAIL).first():
        admin = User(
            full_name="System Administrator",
            email=ADMIN_EMAIL,
            password_hash=hash_password(ADMIN_PASSWORD),
            role="admin",
            voter_id_number="ADMIN-0000",
            is_verified=True,
            mfa_secret=generate_mfa_secret(),
        )
        db.session.add(admin)
        db.session.commit()
        log_event("system_init", actor="system", details="Admin account seeded")
        print(f"Created admin account: {ADMIN_EMAIL} / {ADMIN_PASSWORD}")
    else:
        print("Admin account already exists.")

    if Election.query.count() == 0:
        e = Election(
            title="Demo Student Council Election",
            description="A sample election to explore the system.",
            starts_at=dt.datetime.utcnow() - dt.timedelta(minutes=5),
            ends_at=dt.datetime.utcnow() + dt.timedelta(days=7),
            created_by=User.query.filter_by(email=ADMIN_EMAIL).first().id,
            is_published=True,
        )
        db.session.add(e)
        db.session.commit()
        for name, party in [("Aditi Sharma", "Progress Party"), ("Rohan Verma", "Unity Party"),
                             ("Meera Nair", "Independent")]:
            db.session.add(Candidate(election_id=e.id, name=name, party=party))
        db.session.commit()
        log_event("system_init", actor="system", details="Demo election seeded")
        print("Seeded a demo election with 3 candidates (already open for voting).")

print("\nDone. Start the app with:  python app.py")

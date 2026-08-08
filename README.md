# 🗳️ SecureVote
### 🔐 AI-Powered Secure E-Voting System

<p align="center">
  <b>A full-stack secure electronic voting platform with AI-assisted fraud detection, anonymous encrypted ballots, MFA, and tamper-evident auditing.</b>
</p>

<p align="center">

![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Web%20Framework-000000?style=for-the-badge&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Scikit Learn](https://img.shields.io/badge/scikit--learn-ML-F7931E?style=for-the-badge&logo=scikit-learn&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)
![Security](https://img.shields.io/badge/Security-AES--256--GCM-red?style=for-the-badge)

</p>

---

# SecureVote — AI-Powered Secure E-Voting System

A full-stack demo voting platform built with Flask, SQLite, and scikit-learn,
implementing identity verification, anonymous encrypted ballots, AI-assisted
fraud detection, and a tamper-evident audit trail.

## Quick start

```bash
cd voting_system
pip install -r requirements.txt
python seed.py      # creates the DB, an admin account, and a demo election
python app.py        # runs on http://127.0.0.1:5000
```

Seeded admin login: `admin@voting.local` / `ChangeMe123!` — **change this
password immediately in any non-demo deployment.**

OTP/MFA codes are printed to the console instead of emailed, so the whole
flow works with zero external configuration. Swap `_deliver_otp()` in
`routes_auth.py` for a real email/SMS provider to go to production.

## Features implemented

| Area | What's implemented |
|---|---|
| Multi-Factor Authentication | Password + time-limited 6-digit OTP (TOTP-based) before a session is granted |
| Voter ID verification | Registration requires a voter ID number; an election officer/admin must verify it before that account can vote |
| One voter → one vote | Enforced via a separate `EligibilityRecord` table with a unique `(user, election)` constraint, checked at vote time |
| Vote encryption | Each ballot's candidate choice is encrypted with AES-256-GCM before being stored |
| Anonymous voting | The `Vote` table has **no foreign key to the voter** — eligibility ("did they vote") and choice ("who for") are stored in separate tables that can never be joined |
| AI fraud detection | Hybrid engine: explainable rule-based scoring (failed attempts, IP/device changes) + an Isolation Forest model trained per-user on login history once enough data exists, feeding a LOW/MEDIUM/HIGH risk level |
| Real-time dashboard | Turnout, per-candidate live tallies, and recent high-risk security events |
| Tamper-evident audit log | Every sensitive action is recorded in a SHA-256 hash-chained, append-only log; `verify_chain()` detects any retroactive edit or deletion |
| Election scheduling | Elections have `starts_at`/`ends_at`; status (`draft`/`scheduled`/`open`/`closed`) is computed automatically |
| Admin panel | Create/publish elections, manage candidates, verify voter IDs, lock/unlock accounts |
| Suspicious login detection | Repeated failures, rapid IP changes, and new devices raise the risk score and lock the account after 5 failed attempts in 15 minutes |
| Role-based access control | `voter` / `election_officer` / `admin` roles enforced via route decorators |
| Responsive UI | Bootstrap 5, mobile-friendly |
| Report generator | Export election results as CSV or PDF |
| Notifications | OTP delivery on login/registration (console in this demo) |

## Design notes

- **Why no face recognition or blockchain?** Both were deliberately left out.
  Face recognition adds a false sense of security and real privacy/bias risk
  without protecting the invariant that actually matters — that a vote can't
  be tied to a voter. A hash-chained audit log gives the tamper-evidence
  benefit people reach for blockchain for, without the operational overhead
  of a distributed ledger.
- **Identity/choice separation** is the core security property: `User` and
  `EligibilityRecord` know *who voted*; `Vote` knows *what was voted*, with
  no column linking the two. Even a full database dump can't deanonymize a
  ballot.
- **This is a portfolio/demo build**, not an production election system.
  Before any real use it would need: a real email/SMS provider for OTP,
  secrets pulled from environment/secrets-manager (not the defaults in
  `config.py`), HTTPS + secure cookie flags, a proper transactional
  DB-level unique constraint race check on voting, rate limiting, and an
  independent security audit.

## Project structure

```
voting_system/
├── app.py              # Flask app factory
├── config.py            # settings (env-overridable)
├── models.py            # SQLAlchemy models
├── routes_auth.py       # register / login / MFA
├── routes_voting.py     # elections list, ballot casting
├── routes_admin.py      # admin/officer panel, exports, dashboard
├── seed.py               # creates admin + demo election
├── utils/
│   ├── security.py      # password hashing, TOTP, AES-GCM
│   ├── audit.py          # hash-chained audit log
│   ├── fraud.py           # rule-based + Isolation Forest risk scoring
│   └── rbac.py            # role-based access decorators
├── templates/            # Bootstrap 5 Jinja2 templates
└── static/css/style.css
```
SHA-256 Hash Chain   │
                         └──────────────────────┘

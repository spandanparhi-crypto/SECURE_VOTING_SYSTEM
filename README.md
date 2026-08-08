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

## 🚀 Overview

**SecureVote** is a portfolio-grade, full-stack **AI-powered e-voting platform** designed around privacy, authentication, fraud detection, and auditability.

The system combines:

- 🔐 Multi-Factor Authentication
- 🪪 Voter ID Verification
- 🗳️ Anonymous Voting
- 🔒 AES-256-GCM Ballot Encryption
- 🤖 AI-Assisted Fraud Detection
- 🧾 Tamper-Evident Audit Logging
- 📊 Real-Time Election Dashboard
- 👨‍💼 Role-Based Administration
- 📄 CSV & PDF Election Reports

> ⚠️ **Important:** SecureVote is a demonstration/portfolio project and is **not intended for real-world public elections** without substantial additional security engineering and independent auditing.

---

# ✨ Key Features

| 🔧 Feature | 💡 Description |
|---|---|
| 🔑 **Multi-Factor Authentication** | Password + time-limited 6-digit OTP authentication |
| 🪪 **Voter ID Verification** | Voter registration requires verification before voting |
| 🗳️ **One Voter → One Vote** | Eligibility records enforce voting restrictions |
| 🔒 **AES-256-GCM Encryption** | Candidate selections are encrypted before storage |
| 🕵️ **Anonymous Voting** | Voter identity and ballot choice are stored separately |
| 🤖 **AI Fraud Detection** | Rule-based scoring + Isolation Forest anomaly detection |
| 📊 **Real-Time Dashboard** | Turnout, candidate results, and security events |
| 🧾 **Tamper-Evident Audit** | SHA-256 hash-chained append-only audit trail |
| ⏰ **Election Scheduling** | Automatic draft, scheduled, open, and closed states |
| 👨‍💼 **Admin Panel** | Election, candidate, voter, and account management |
| 🚨 **Suspicious Login Detection** | Detects failed attempts, IP changes, and new devices |
| 🛡️ **RBAC** | Voter, election officer, and admin access levels |
| 📱 **Responsive UI** | Bootstrap 5 mobile-friendly interface |
| 📄 **Report Generator** | Export election results to CSV/PDF |
| 📩 **OTP Notifications** | Console-based OTP delivery for demo purposes |

---

# 🏗️ System Architecture

```text
                         ┌──────────────────────┐
                         │      USER / VOTER    │
                         └──────────┬───────────┘
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │   Flask Web Layer    │
                         │  Authentication/RBAC │
                         └──────────┬───────────┘
                                    │
                 ┌──────────────────┼──────────────────┐
                 │                  │                  │
                 ▼                  ▼                  ▼
        ┌────────────────┐ ┌────────────────┐ ┌────────────────┐
        │     MFA /      │ │  Voter ID      │ │   Fraud        │
        │      OTP       │ │ Verification   │ │   Detection    │
        └────────────────┘ └────────────────┘ └───────┬────────┘
                                                       │
                                                       ▼
                                              ┌─────────────────┐
                                              │ Isolation Forest│
                                              │ + Rule Engine   │
                                              └─────────────────┘

                                    │
                                    ▼
                         ┌──────────────────────┐
                         │    Voting Engine     │
                         └──────────┬───────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
                    ▼                               ▼
          ┌────────────────────┐          ┌────────────────────┐
          │ EligibilityRecord  │          │       Vote         │
          │                    │          │                    │
          │ WHO VOTED          │          │ WHAT WAS VOTED     │
          └────────────────────┘          └─────────┬──────────┘
                                                    │
                                                    ▼
                                          ┌────────────────────┐
                                          │ AES-256-GCM        │
                                          │ Encrypted Ballot   │
                                          └────────────────────┘

                                    │
                                    ▼
                         ┌──────────────────────┐
                         │  Audit Log           │
                         │ SHA-256 Hash Chain   │
                         └──────────────────────┘

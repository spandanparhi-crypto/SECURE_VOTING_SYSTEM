# 🗳️ SecureVote
## AI-Powered Secure E-Voting System

<p align="center">
  <b>
    A privacy-first, security-focused electronic voting platform with
    AI-assisted fraud detection, encrypted anonymous ballots,
    MFA, RBAC, and tamper-evident auditing.
  </b>
</p>

<p align="center">

![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Web%20Framework-000000?style=for-the-badge&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Scikit Learn](https://img.shields.io/badge/Scikit--learn-ML-F7931E?style=for-the-badge&logo=scikit-learn&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)

</p>

<p align="center">

![Security](https://img.shields.io/badge/Security-AES--256--GCM-red?style=flat-square)
![MFA](https://img.shields.io/badge/Auth-MFA%2FOTP-green?style=flat-square)
![AI](https://img.shields.io/badge/AI-Fraud%20Detection-purple?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)

</p>

---

## 🚀 Project Overview

**SecureVote** is a full-stack demonstration of a modern secure electronic
voting platform designed around three critical principles:

> 🔐 **Security**  
> 🕵️ **Voter Privacy**  
> 📋 **Election Integrity**

The platform combines:

- Python
- Flask
- SQLite
- SQLAlchemy
- AES-256-GCM encryption
- Multi-Factor Authentication
- Role-Based Access Control
- Scikit-learn
- Isolation Forest
- SHA-256 hash-chained audit logging
- Bootstrap 5

The system is designed to demonstrate how authentication,
privacy, encryption, fraud detection, and auditability can work together.

---

# ⭐ Core Architecture

SecureVote separates **voter eligibility** from the **actual ballot**.

```text
                 SECURE VOTING FLOW

              ┌───────────────────┐
              │      Voter        │
              └─────────┬─────────┘
                        │
                        ▼
              ┌───────────────────┐
              │ Authentication    │
              │ Password + OTP    │
              └─────────┬─────────┘
                        │
                        ▼
              ┌───────────────────┐
              │ Voter Verification│
              └─────────┬─────────┘
                        │
                        ▼
              ┌───────────────────┐
              │ Election Eligibility│
              └─────────┬─────────┘
                        │
                        ▼
              ┌───────────────────┐
              │   Cast Ballot     │
              └─────────┬─────────┘
                        │
                        ▼
              ┌───────────────────┐
              │ AES-256-GCM       │
              │ Encryption        │
              └─────────┬─────────┘
                        │
                        ▼
              ┌───────────────────┐
              │ Anonymous Vote    │
              └─────────┬─────────┘
                        │
             ┌──────────┴──────────┐
             ▼                     ▼
      ┌───────────────┐     ┌───────────────┐
      │ Fraud Engine  │     │ Audit Trail   │
      │ AI + Rules    │     │ SHA-256 Chain │
      └───────────────┘     └───────────────┘

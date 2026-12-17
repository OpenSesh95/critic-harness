# Security — critic-harness

## 🎯 TL;DR

The design keeps the evaluator unable to touch the work it evaluates.

## 🛡️ Rules

- **Separation of roles.** The verifier receives read callables only — no write handle exists for it to misuse.
- **Schema refusal.** Judgment that does not match the schema exactly is rejected.
- **Tamper-evident reports.** Content-hashed and append-only; a changed report fails its own verification.
- **No secrets.** The package reads no credentials and makes no network calls.

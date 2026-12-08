# Contributing

Read [AGENTS.md](AGENTS.md), [requirements](REQUIREMENTS.md), and the relevant phase plan first. Work at the repository root and preserve unrelated changes.

For documentation changes, update the canonical requirement register before changing behavior described elsewhere. Use relative links, record assumptions, and run `python scripts/verify_docs.py`. New required documents belong in the manifest and index.

Future code changes should include the requirement IDs, user-visible effect, meaningful validation, and limitations in their review description. Never submit real recovery data as fixtures. Authentication, transfer, cryptography, and telemetry changes need negative-case tests and an appropriate reviewer.

Do not commit confidential/, credentials, local databases, build outputs, or customer evidence. Contribution licensing remains undecided; read [LICENSE_DECISION.md](LICENSE_DECISION.md) before accepting external contributions. No application implementation is authorized by this guide.

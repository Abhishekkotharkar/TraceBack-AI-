# Security policy

This repository is a pre-implementation design baseline. Do not use it as a deployed security product.

Do not put vulnerability details containing live tokens, IMEIs, phone numbers, coordinates, or personal documents into public issues. A monitored private security contact and incident roster must be assigned before external testing; until then, report privately to the project owner through an already trusted channel. No reporting mailbox or response SLA is invented here.

Security changes require a threat-model update, relevant negative authorization tests, and review of logs, retention, and rollback. Critical controls include ownership-epoch separation, session revocation, transfer integrity, location minimization, and anti-stalking protections.

Read [threat model](docs/security/THREAT_MODEL.md), [incident response](docs/security/INCIDENT_RESPONSE.md), and [security testing](docs/security/SECURITY_TESTING.md). Confidential invention documents are local-only; Git ignore is not encryption or access control.

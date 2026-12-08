# Admin dashboard

Separate support, abuse-review, security, and tenant-administration permissions. Require phishing-resistant MFA for privileged roles. A support search uses bounded exact fields and redacted results; no global location map or unrestricted export is planned.

Case detail shows the reason for access, relevant consent/status history, evidence level, and permitted next actions. Exceptional location access requires independent approval, narrow scope, expiration, and an audit record. It must not be bundled into ordinary support roles.

Administrative actions are versioned, justified, and reversible where appropriate. A dispute flag cannot silently transfer ownership or bypass the buyer's consent.

See [authorization matrix](../backend/API_AUTHORIZATION.md), [audit design](../security/SECURITY_ARCHITECTURE.md), and TB-015/TB-033 in [requirements](../../REQUIREMENTS.md).

# Security architecture

Protect account access, location confidentiality, ownership integrity, installation keys, evidence records, and operator accountability. Boundaries include untrusted clients, public ingress, domain services, durable storage, workers, external providers, retailers, and privileged operators.

## Phase 11 controls

- Seller transfer authorization requires a verified phone, confirmed TOTP factor, single-use fresh MFA proof, current ownership, and an active device key. TOTP counters reject replay.
- Buyer acceptance requires an authenticated account with a verified phone matching the seller-targeted phone hash. Transfer invitations are random, hashed at rest, single-use, and expire after 24 hours.
- Completion verifies a device-key signature bound to transfer ID, challenge, buyer ID, and source epoch. Database row locks and the current-owner uniqueness constraint serialize the ownership transition. Old installation keys and installations are revoked in the same transaction.
- Current-owner authorization and epoch filters guard every device read and mutation. Location export and history are restricted to the current epoch; previous-owner contact, document, and location data are not shown to the buyer.
- IMEI values are encrypted, masked in API output, and compared using a purpose-separated keyed HMAC. Full values and hashes are excluded from audit and retailer output. Checksum/equality do not establish legal title.
- Retailer registration remains pending until a privileged MFA-protected reviewer records a decision. Status checks require a current-owner-issued one-use ten-minute token bound to device and ownership epoch. No bulk enumeration route exists; checks are rate limited and audited.
- Evidence statements and review notes are encrypted. The reviewer endpoint requires an explicit attestation that the original document was inspected and records an encrypted reference. It is not proof of legal title; source-file storage and issuer verification are not implemented.
- Lost state, open disputes, buyer mismatch, stale ownership epoch, and invalid possession proof fail closed for transfer. No administrator or retailer route returns location or previous owner PII.

## Shared boundaries

Use layered controls: short-lived sessions, installation proof, resource/epoch authorization, encrypted storage, minimal data, redacted audit, and scoped administration. A gateway or valid token never substitutes for current ownership checks. Redis limits are distributed and must be reachable for protected write operations; failures do not bypass limits.

Audit sensitive mutations and privileged reads through a protected append path and export to restricted immutable storage before production. Database administrators remain a privileged threat; encryption at rest alone does not eliminate their access. MFA secret encryption shares the configured server-side data key; production key management and rotation need an external KMS and runbook.

BLE confidentiality and anti-stalking require independent protocol review. Telecom/cell-tower location, CEIR submission, public identity registries, legal title adjudication, external business verification, and official document issuing checks have no integration. See [threat model](THREAT_MODEL.md), [key management](KEY_MANAGEMENT.md), [ownership transfer](../recovery/OWNERSHIP_TRANSFER.md), [IMEI recovery](../recovery/IMEI_RECOVERY.md), and TB-032–TB-036 in [requirements](../../REQUIREMENTS.md).
Emergency sharing is an explicit owner action with selected, accepted contacts, a one-hour expiry, optional consent-checked location, encrypted snapshot, audit record and revocation path. Reads are bound to contact account, active grant, current ownership epoch and expiry. The API does not expose recipient access to support/admin roles and does not invoke dispatch.

Mobile app PINs use platform-protected storage and standard PBKDF2 on-device; biometric checks are delegated to OS authentication and no biometric templates are collected. PIN/biometric success is only a local confirmation. Server step-up remains independently enforced by a short-lived TOTP verification or recent account session. Neither layer prevents OS shutdown or factory reset.

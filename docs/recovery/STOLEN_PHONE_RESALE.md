# Used-phone checks and disputed resale

## Retailer onboarding and authorization

A signed-in user may apply at `POST /api/v1/retailer/accounts`; the account remains `pending`. An MFA-protected administrator records a manual verification/rejection decision. This is an internal review status only: no business registry, government database, or retailer identity provider is integrated. Only a `verified` account can perform a check.

The current device owner must separately create a one-use status token. Token lifetime is 10 minutes and it binds to the device, owner, and ownership epoch. The owner may show its QR to a retailer. The retailer submits that token and one IMEI. The token is consumed on the attempt, even when the IMEI does not match. Checks are rate limited and audited.

## Returned status

The retailer API only returns whether the input matched the owner-authorized device and whether the registry has a current lost status, open ownership dispute, or transfer pending. It never returns an owner name, phone, email, exact location, recovery history, or unmasked IMEI. Invalid authorization returns a generic unavailable response. A mismatch returns no matching IMEI. A match with no recorded report is explicitly **not** a clean-title result.

An authorized retailer may escalate a concern; the system creates a review referral with no owner contact data. A MFA-protected internal reviewer may review and resolve the dispute. The application does not decide whether a person committed theft, notify law enforcement, block or disable a phone, or establish legal title. IMEI equality and a checksum are never conclusive ownership evidence.

## Evidence review

Owners may submit an encrypted statement identifying the type of purchase/gift evidence. An internal reviewer can read it only through the MFA-protected review route, attest that they inspected the original document, and attach an encrypted reference to the organization's external review record. This increments the Passport evidence level to `document_reviewed`; it never sets `legal_title_verified`. The source document is not uploaded or retained by this application. External evidence storage, malware scanning and official issuer checks remain unintegrated.

```mermaid
flowchart TD
    A[Owner asks for a check] --> B[Fresh MFA, issue 10-minute token]
    B --> C[Retailer account manually verified]
    C --> D[One-use token plus IMEI]
    D --> E{Keyed private match?}
    E -->|No| F[No matching record]
    E -->|Yes| G{Lost, disputed, or transfer pending?}
    G -->|No| H[No report recorded; not clean-title proof]
    G -->|Yes| I[Review required; optional referral]
    I --> J[Human review and recorded resolution]
```

See [IMEI recovery](IMEI_RECOVERY.md), [Recovery Radar](RECOVERY_RADAR.md), and TB-016/TB-018/TB-045 in [requirements](../../REQUIREMENTS.md).

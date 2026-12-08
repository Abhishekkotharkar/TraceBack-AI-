# Device ownership transfer

Transfer applies to an existing cloud device record; it does not transfer the seller's account or location history.

```mermaid
sequenceDiagram
    participant S as Seller app
    participant B as Buyer app
    participant API as TraceBack API
    participant DB as PostgreSQL transaction
    S->>API: Create invitation (recent TOTP MFA, target E.164)
    API->>DB: Lock current ownership; reject lost/disputed device
    API-->>S: One-time 24-hour QR token
    B->>API: Accept token (verified phone must match target)
    API-->>B: Device possession challenge
    B->>S: Present challenge to device running enrolled app
    S->>API: Seller confirms with recent MFA and device-key signature
    API->>DB: Lock transfer + ownership; advance epoch, revoke old keys
    DB-->>API: Commit one winner and audit record
    API-->>S: Redacted transfer receipt
    API-->>B: New epoch; fresh installation enrollment required
```

## Implemented flow

1. Seller enrolls and confirms TOTP MFA. A TOTP counter is stored so a time-step code cannot be replayed. The seller must have a verified phone and a fresh MFA verification (five-minute window).
2. Seller creates a `sale`, `gift`, or `second_hand` invitation for a specific buyer phone. The server stores only keyed phone and invitation hashes; the random token is returned once for QR rendering and expires after 24 hours. Seller can cancel a pending invitation after fresh MFA.
3. Buyer authenticates, verifies a phone matching the target and accepts the token. Wrong-account, expired, replayed, or self-accepted invitations fail without disclosing details.
4. Seller confirms using fresh MFA and a signature from the current enrolled device P-256 key over the transfer ID, challenge, buyer ID, and current epoch. Invalid proof does not change ownership.
5. A database transaction locks the transfer and current ownership, rejects lost or disputed state, closes the old epoch, creates the next epoch, revokes old installations and keys, resets Passport evidence to `self_declared`, and marks the transfer complete. Concurrent completion attempts have one winner through row locks and the unique active-owner constraint.
6. Buyer receives a redacted receipt and must enroll a fresh installation key. The old owner loses access to device-scoped APIs. Location reads and exports select only the current epoch; the old owner cannot see later-owner location. Previous-owner names, contacts, exact transfer dates, and document claims are not returned to the buyer.

## Android client status

Android now exposes seller invitation creation, buyer token acceptance, seller cancellation, seller proof signing through the enrolled Android Keystore key, and redacted receipt display. The buyer manually shares the transfer ID, buyer account UUID, and possession challenge back to the seller. This client currently shares a deep link and accepts a pasted token; it does not render or scan a QR code. Both parties need a genuinely verified phone; sellers must have TOTP MFA; completing the transfer needs the enrolled seller device. The APK builds, but the multi-account API transaction and new-owner re-enrollment have not been run against a live database. Do not describe the client flow as end-to-end verified.

API paths are documented in [API endpoints](../backend/API_ENDPOINTS.md). This flow does not prove legal title: seller/buyer authentication and device possession support a recorded transfer, while identity and document evidence remain separately classified.

## Dispute and reset rules

An open ownership dispute, Lost Mode/lost registry status, invalid seller MFA, buyer mismatch, or missing device proof blocks completion. A verified reviewer can resolve a dispute with an encrypted reason and audit event; dispute resolution does not itself prove title. A reset or reinstall requires owner authentication and a new installation proof as described in [post-reset identity](POST_RESET_IDENTITY.md). No prior owner can track a buyer.

## Limits

Current implementation does not revoke unrelated account sessions, because they are not device-scoped grants; every device operation must enforce current ownership and epoch. Push delivery and live subscription invalidation are unavailable until implemented. BLE key rotation is gated research and is not claimed as complete. Review [security architecture](../security/SECURITY_ARCHITECTURE.md), [database design](../database/DATABASE_DESIGN.md), and TB-017 in [requirements](../../REQUIREMENTS.md).

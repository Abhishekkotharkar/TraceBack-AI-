# API authorization

| Principal | Permitted by default | Requires additional scope |
| --- | --- | --- |
| Owner | Own active-epoch evidence and account controls | Recent authentication for sensitive mutations |
| Installation | Submit own epoch reports and acknowledge own commands | Active key, consent, capability |
| Family helper | Nothing merely from family membership | Explicit device/action grant and expiry |
| Retailer | Own organization workflow | Seller token for minimal verification |
| Support | Redacted assigned cases | Independent expiring approval for precise location |
| Tenant administrator | Own legitimate enrollment records | Supported management capability and tenant scope |
| Worker | Narrow service action | Revalidated resource/epoch/state at execution |

Deny by default. Query predicates include subject/tenant/resource/epoch and applicable consent. Return a non-enumerating not-found response for unauthorized device IDs. A valid JWT is not sufficient.

For ownership transfer, the seller must be the current owner, the buyer phone must be verified and match the invitation, and completion requires device proof. Transfer, lost state, or an open dispute prevents a stale status token from being used. Retailers must have a manually verified account and a one-use owner-issued status token; checks never return owner PII or location. Admin evidence/dispute/retailer-review routes require the admin role plus recent MFA and audit sensitive reads and writes.

Revocation applies to REST, caches, jobs, map data, and WebSockets. Never trust a client-supplied owner ID. See [authorization design](../security/AUTHORIZATION.md) and TB-032 in [requirements](../../REQUIREMENTS.md).

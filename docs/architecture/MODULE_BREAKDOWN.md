# Module breakdown

| Module | Owns | Does not own |
| --- | --- | --- |
| Identity | OTP, factors, sessions, provider linking | Device ownership decisions |
| Device registry | Cloud records, installations, epochs, passports | Operating-system identity guarantees |
| Consent and grants | Purpose records, family/merchant scopes | Platform permission grants |
| Telemetry | Authenticated reports and freshness | Proof of physical possession |
| Commands | State versions, command lifecycle, acknowledgements | Guaranteed push delivery |
| Ownership | Transfer/dispute transaction | Legal adjudication |
| Finding | Gated BLE sightings and owner queries | Public identity lookup |
| Operations | Redacted audit, support approvals, abuse cases | Default location access |
| Integrations | Provider adapters and enrollment evidence | Uncontracted telecom access |

Use explicit domain service calls and transactions; avoid cross-module writes through ad hoc SQL. Packages share contracts and design tokens, not privileged secrets or business authorization logic.

See [backend architecture](../backend/BACKEND_ARCHITECTURE.md) and [database relationships](../database/RELATIONSHIPS.md).

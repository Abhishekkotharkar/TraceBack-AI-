# Application boundaries

| Application | Main user | Boundary |
| --- | --- | --- |
| Android | Device owner / participating finder | Consent, enrollment, local encrypted SQLite, permitted location and BLE |
| iOS | Device owner / participating finder | Native lifecycle and capability-aware recovery; no parity promise |
| User web | Owner or explicitly delegated family member | Device evidence, Lost Mode, session and sharing controls |
| Admin | Approved operator | Audited support and abuse workflows; no default location access |
| Retailer | Verified merchant | Expiring seller-authorized status checks and transfers; no tracking |
| Backend | Authenticated clients and workers | Ownership checks, durable state, provider adapters, audit |

Mobile number OTP is the primary account entry. Losing the SIM must not make a single device the only recovery path; recovery codes and separately enrolled factors are planned. Optional Google Sign-In is gated by secure linking and iOS store-login review.

See [module breakdown](docs/architecture/MODULE_BREAKDOWN.md), [screen inventory](docs/design/SCREEN_INVENTORY.md), and [requirements](REQUIREMENTS.md).

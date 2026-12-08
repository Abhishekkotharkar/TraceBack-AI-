# TraceBack AI 2.0 audit and implementation plan

**Status:** Audit complete; first Android navigation slice implemented. This plan does not mark the requested ecosystem complete. The canonical requirements remain in [REQUIREMENTS.md](../../REQUIREMENTS.md).

## Repository audit (2026-12-04)

| Area | Existing evidence | Classification |
|---|---|---|
| Android GPS and map | Compose, MapLibre/OpenFreeMap, fused foreground location, accuracy ring, local preview, signed location upload and history sources. A physical Android location preview was observed on CPH2691/Android 16 on 2026-12-03. | Implemented; foreground preview verified, cloud/background behavior only partly verified |
| Android UI/navigation | Finder home and device/settings screens exist; previous root destinations were Home, Devices and Settings. Protection and recovery modules existed as routes/tools, mainly reachable through Settings. | Implemented in part; new Protect/Recover hubs are organizational navigation, not new service capability |
| Android identity | Email/password registration and login; phone OTP flow and device enrollment require verified phone. Installation keys and passport sources exist. | Implemented in part; development email flow has connected API evidence; no development phone-verification simulator yet |
| Backend identity/security | FastAPI config defaults to production and requires secrets; development OTP code is disclosed only when environment is explicitly development. Password/session rotation, OTP, MFA, device enrollment and ownership-checked location APIs exist. | Implemented in part; provider abstraction and dev simulated phone verification remain missing |
| Backend recovery/protection | Lost-state, location history, rescue/contact and protection preference endpoints/models exist. Command execution, ring acknowledgement and several push/alert integrations are absent. | Implemented in part; unavailable features must remain visibly unavailable |
| Database | PostgreSQL/PostGIS SQLAlchemy models and Alembic migration history through 0007 are documented. | Implemented; current local services may vary; preserve all existing data |
| Web | Next.js routes, BFF helpers, and explicit synthetic-data labels exist. Many recovery/admin routes display sample UI and have no connected API behavior. | UI only for most requested web recovery dashboard |
| iOS | SwiftUI source and API adapters exist, but this Windows workspace cannot run Xcode. | Implemented but build/runtime unverified |
| BLE | Adapter/readiness and design docs exist; no enabled community relay. | Blocked pending protocol review, anti-stalking analysis and physical-device evidence |

Git status at audit: all repository files are untracked, including existing project sources. No cleanup, reset, database recreation or commit was performed. `.env` content was not read or included in output.

## Implementation order

1. **Navigation and truthful module states:** five Android destinations; detail screens state whether information is device-reported, account-derived, unknown, pending or unavailable.
2. **Development authentication:** introduce explicit provider/config boundaries; add development-only simulated phone verification for local development and enrollment; validate startup/release configuration so production cannot use simulation or bypass. Keep secrets in environment configuration and do not add a paid provider.
3. **Protection centre:** connect existing protection-health endpoints and Android permission/battery/network observations; calculate only from named, fresh checks; label unsupported background and BLE behavior.
4. **Recovery centre:** implement only backend-supported location/history/lost-state/rescue flows. Do not expose Ring as successful until an enrolled device acknowledges a bounded command. Mark gaps unavailable.
5. **Device and ownership flows:** audit add-device, passport, documents, rename/removal and re-registration paths; add missing API/migrations transactionally.
6. **Location engine:** resolve connectivity, battery-aware scheduling, queue/retry/reboot/permission revocation; verify physical scenarios without promising continuous updates.
7. **Web recovery dashboard:** replace synthetic owner routes with real BFF/API behavior incrementally, with strong authorization and no sample success.
8. **Environments and release:** separate development/staging/production templates, production build guards, deployment documentation, and release readiness review. Do not publish or deploy.

Each step updates requirements, phase traceability and test evidence before moving to dependent work. User asked for a full product upgrade, so this document records work remaining rather than redefining it as completed.

## First-slice evidence

Android now has Home, Devices, Protect, Recover and Settings destinations. Protect and Recover link to existing screens and explain that current capability depends on reported evidence and platform support. No fake score, telemetry or command success is added. Screen catalog JVM coverage is adjusted for the two destinations; run/build evidence is recorded in project status after execution.

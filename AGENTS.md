# TraceBack AI engineering instructions

This is the authoritative repository instruction file for Codex and other engineering agents. Read it before changing this repository. The companion [agent.md](agent.md) is only a pointer.

## Current boundary

The user explicitly authorized Phase 13 Security, Integration, Testing and Release. Work only on Phase 13 in this task; do not deploy to production or publish apps without separate explicit approval. Phase 13 authorization does not close earlier phase limitations. Bluetooth background companion detection remains gated by physical-device and anti-stalking evidence. Do not claim guaranteed battery reporting, emergency dispatch, prevention of hardware shutdown/factory reset, or continuous background execution.

## Working rules

- Inspect the workspace and Git status first. Reuse working code and preserve unrelated changes. Work at this root; do not create a nested project.
- [REQUIREMENTS.md](REQUIREMENTS.md) is the sole normative product requirement and acceptance-criteria register. Design documents explain it; they do not create competing requirements. Change the register first when behavior changes.
- [ARCHITECTURE_DECISIONS.md](docs/architecture/ARCHITECTURE_DECISIONS.md) records design choices and their status. Keep status, phase plans, and requirements traceability consistent.
- Use Kotlin/Compose, Swift/SwiftUI, Next.js/TypeScript, FastAPI, PostgreSQL/PostGIS, Redis, SQLite, MapLibre, BLE, Docker, and Nginx in their assigned layers.
- Every privileged operation needs server-side subject, resource, tenant, consent, and ownership-epoch checks. UI hiding is not authorization.
- Never promise normal-app tracking after reset or power-off, unrestricted IMEI access, or telecom tracking without an authorized integration. Do not track later buyers covertly. Enterprise recovery is limited to eligible legitimately enrolled devices.
- Record platform limitations and failed experiments honestly. BLE remains gated research until physical-device evidence and anti-stalking review exist. Native source without a platform build is not verified integration. Backend endpoint gaps must be shown as unavailable in native client UIs; do not simulate server success.
- Do not commit confidential/, secrets, production data, or real location trails. Do not copy private invention details into tracked docs or public reports.
- Prefer small, reviewable changes and meaningful checks. Record commands and actual outcomes; never present planned tests as passing.
- Use relative Markdown links within the repository. Preserve stable requirement IDs. Mark assumptions, proposals, and unresolved questions explicitly.
- Keep application behavior, protocol design, and legal drafts distinct from shipped or legally approved functionality. Do not describe development OTP delivery or simulated routes as production-ready.

## Verification and handoff

Run `python scripts/verify_docs.py` after documentation changes. Before future commits, inspect staged paths for sensitive content and verify confidential paths remain ignored. Update [STATUS.md](STATUS.md) and [CHANGELOG.md](CHANGELOG.md) with accurate scope and evidence. Do not commit or publish unless requested.

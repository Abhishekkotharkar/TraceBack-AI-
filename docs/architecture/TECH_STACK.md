# Technology stack

| Layer | Selected technology | Rationale / unresolved detail |
| --- | --- | --- |
| Android | Kotlin, Jetpack Compose | Native permissions/lifecycle; SDK versions selected in Phase 01 |
| iOS | Swift, SwiftUI | Native lifecycle and protected credentials; macOS build runner required |
| Web surfaces | Next.js, TypeScript | Three deployable role-specific apps with shared contracts |
| API / worker | Python, FastAPI | Typed domain boundaries; worker runtime selected in Phase 01 |
| Durable storage | PostgreSQL, PostGIS | Transactional ownership and geographic queries |
| Coordination | Redis | Rate limits/cache; never sole durable record |
| Mobile data | SQLite | Encrypted bounded offline queues |
| Maps | MapLibre | Rendering independent of tile-provider contract |
| Finding | BLE | Experimental phone participation, not telecom |
| Deployment | Docker, Nginx | Reproducible services and controlled ingress |

Exact versions, lockfiles, ORM/migration tooling, SQLite encryption library, and tile vendor remain decisions for Phase 01. Do not label unpinned dependencies production-ready. See [ADR log](ARCHITECTURE_DECISIONS.md).

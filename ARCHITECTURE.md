# Architecture overview

Use a modular FastAPI backend with one authoritative PostgreSQL/PostGIS store, Redis for ephemeral coordination, and durable PostgreSQL command/outbox records. Start with one deployable backend and a separately runnable worker; avoid premature service splitting.

Three Next.js applications separate owner, operator, and retailer experiences. Kotlin/Compose and Swift/SwiftUI clients own native permissions, protected credentials, SQLite queues, and capability reporting. MapLibre renders maps; tile hosting is a separate provider decision.

Nginx terminates public HTTP traffic and applies coarse controls. FastAPI remains responsible for authorization. Provider adapters isolate OTP, Google identity, APNs/FCM, map tiles, and future enterprise integrations.

Telemetry is partitioned by device and ownership epoch. Transfer revokes old authority before a buyer's new epoch becomes active. BLE is a gated protocol research track with owner-decryptable reports proposed; it is not an existing crowdsourced network.

See [system diagram](docs/architecture/SYSTEM_ARCHITECTURE.md), [data model](docs/database/DATABASE_DESIGN.md), [security architecture](docs/security/SECURITY_ARCHITECTURE.md), and [decision log](docs/architecture/ARCHITECTURE_DECISIONS.md).

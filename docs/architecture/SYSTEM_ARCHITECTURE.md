# System architecture

The proposed system is a modular monolith plus worker. Domain boundaries can later be extracted if measured scale or isolation requires it.

```mermaid
flowchart LR
  A[Android Kotlin Compose] --> G[Nginx HTTPS edge]
  I[iOS SwiftUI] --> G
  W[User Next.js] --> G
  M[Admin Next.js] --> G
  R[Retailer Next.js] --> G
  G --> F[FastAPI domain API]
  F --> P[(PostgreSQL PostGIS)]
  F --> C[(Redis ephemeral state)]
  P --> J[Durable outbox worker]
  J --> V[OTP APNs FCM adapters]
  A --> L[(Protected SQLite)]
  I --> S[(Protected SQLite)]
```

Public clients never connect directly to PostgreSQL or Redis. The web server is not a privileged authorization bypass. The backend rechecks current ownership/consent at request time; durable outbox jobs recheck it again at execution.

Online coordinates are server-readable within strict access controls. Proposed BLE ciphertext follows a distinct owner-decryption design and cannot be treated as plaintext PostGIS data. See [decisions](ARCHITECTURE_DECISIONS.md), [data flow](DATA_FLOW.md), and [requirements](../../REQUIREMENTS.md).

# User flows

The recovery path branches on observed capability and authorization, not assumptions about OS behavior.

```mermaid
flowchart TD
  A[Sign in with prepared recovery factor] --> B[Select authorized device]
  B --> C{Fresh evidence available?}
  C -->|Yes| D[Show time accuracy and source]
  C -->|No| E[Show stale or unavailable state]
  D --> F[Choose supported action]
  E --> F
  F --> G[Server checks owner epoch and consent]
  G --> H[Queue bounded command]
  H --> I{Device acknowledgement?}
  I -->|Yes| J[Show reported result]
  I -->|No| K[Show pending then expired]
```

Enrollment handles permission denial without abandoning passport creation. Transfer requires both parties and a transaction boundary; disputed transfer never silently falls back to metadata matching. See [auth flows](../web/AUTH_FLOWS.md), [ownership transfer](../recovery/OWNERSHIP_TRANSFER.md), and [canonical criteria](../../REQUIREMENTS.md).

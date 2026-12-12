# Entity relationship diagram

The conceptual model separates account identity, ownership, installation credentials, and observed evidence.

```mermaid
erDiagram
  USER ||--o{ AUTH_IDENTITY : links
  USER ||--o{ SESSION : opens
  USER ||--o{ OWNERSHIP_EPOCH : owns
  DEVICE ||--o{ OWNERSHIP_EPOCH : has
  OWNERSHIP_EPOCH ||--o{ INSTALLATION : binds
  INSTALLATION ||--o{ LOCATION_REPORT : submits
  OWNERSHIP_EPOCH ||--o{ COMMAND : scopes
  OWNERSHIP_EPOCH ||--o{ GRANT : authorizes
  DEVICE ||--o{ TRANSFER : changes
  USER ||--o{ CONSENT : records
  TENANT ||--o{ ENROLLMENT : manages
  DEVICE ||--o{ ENROLLMENT : associates
  DEVICE ||--o{ PASSPORT_EVIDENCE : describes
  DEVICE ||--o{ OWNERSHIP_TRANSFER : changes
  DEVICE ||--o{ OWNERSHIP_DISPUTE : contests
  DEVICE ||--o{ OWNERSHIP_EVIDENCE : documents
  DEVICE ||--o{ RETAILER_VERIFICATION_TOKEN : authorizes
  USER ||--o{ OWNERSHIP_EVIDENCE : submits
  USER ||--o{ MFA_FACTOR : protects
  USER ||--o{ RETAILER_ACCOUNT : applies
  USER ||--o{ TRUSTED_CONTACT_GRANT : grants
  USER ||--o{ TRUSTED_CONTACT_GRANT : accepts
  TRUSTED_CONTACT_GRANT ||--o{ EMERGENCY_RESCUE_SHARE : permits
  DEVICE ||--o{ EMERGENCY_RESCUE_SHARE : snapshot_of
  USER ||--o{ PROTECTION_PREFERENCE : configures
  DEVICE ||--o{ PROTECTION_PREFERENCE : for
  USER ||--o{ SAFE_ZONE : configures
  DEVICE ||--o{ SAFE_ZONE : monitored_by
  SAFE_ZONE ||--o{ GEOFENCE_ALERT : records
  LOCATION_REPORT ||--o{ GEOFENCE_ALERT : causes
  GEOFENCE_ALERT ||--o| NOTIFICATION : queues
```

Audit, outbox, OTP challenges, verification tokens, abuse cases, deletion jobs, and BLE sightings are supporting entities described in [table schemas](TABLE_SCHEMAS.md). The diagram does not imply cascading deletion of all evidence or blanket access across relationships; [retention](DATA_RETENTION.md) and authorization govern those separately.

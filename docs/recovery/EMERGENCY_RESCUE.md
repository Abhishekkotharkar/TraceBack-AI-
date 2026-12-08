# Emergency Rescue assistance

Phase 12 implements an authenticated owner-initiated workflow. The owner invites an existing account, the recipient accepts a rescue-only grant, and the owner explicitly selects accepted contacts for a snapshot. Snapshots expire within one hour, can be revoked, and are inaccessible after ownership epoch change. The optional last-known location is included only if the owner explicitly requests it and location permission and purpose consent are active; it includes observation time and freshness. Recovery-case creation, Lost Mode request and device acknowledgement are distinct states.

The current service queues an in-app notification record only. Push delivery and emergency-service dispatch are not configured. The recipient API response omits the owner's phone/email. The rescue message and snapshot are encrypted in the application data store; deployments must protect and rotate the configured encryption key.

Access expires after one hour. An API process sweeps expired ciphertext rows every five minutes; if the service is down, deletion can be delayed while reads remain expired and denied. Production should run and monitor this sweep through the durable job worker.

No automatic emergency call is made from risk scores. Use direct local emergency-service guidance only through separately reviewed locale content. Do not imply that a mobile location API is a life-safety service.

Apple's review guidelines constrain emergency-service uses of location APIs; implementation and naming need store-policy review before release. Source: [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/).

Protect recipients and the subject with expiry, revocation, minimal information, and abuse handling. See [family consent](../compliance/CONSENT_MANAGEMENT.md), [false positives](../intelligence/FALSE_POSITIVES.md), and TB-020 in [requirements](../../REQUIREMENTS.md).

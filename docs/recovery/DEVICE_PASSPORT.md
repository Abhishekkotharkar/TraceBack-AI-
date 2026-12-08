# Device Passport

A Device Passport is an owner-scoped registry summary for a durable cloud device record. It is not a cryptographic certificate of legal title or an assurance that the physical handset is authentic, present, clean, or recoverable.

## Implemented development representation

The current API creates a passport row with evidence level `self_declared` when a device is enrolled. `GET /api/v1/devices/{device_id}/passport` is authorized against the caller's active ownership epoch and returns the internal device UUID, label, platform, epoch number, evidence level and an explicit `legal_title_verified: false` value. A different account receives a not-found response. This route is not a public lookup or retailer verification interface.

The profile can present a friendly device name rather than asking a person to memorize UUIDs. The `TRACEBACK_DEVICE_ID` is durable while its registry record exists; an `INSTALLATION_ID` changes when a new installation/key lifecycle is verified. A transfer must create a new ownership epoch and remove prior owner access before the new buyer receives an owner-scoped passport. Transfer implementation is outside this phase.

## Evidence levels

- **Self-declared:** information entered or reported by the user/client. Current development enrollment only supports this level.
- **Document-reviewed:** a designated reviewer assessed submitted proof under a documented process. Not implemented.
- **Integration-attested:** an authorized OEM, enterprise management or registry integration supplied evidence. Not implemented.

Evidence must state its issuer, timestamp, scope and review status. A manual IMEI, barcode, OCR result, hardware model or possession of an app account cannot alone establish legal ownership. Never expose full IMEI, private contact information, installation public-key material or location history through a passport.

## Recovery and lifecycle

A factory reset does not delete the cloud record, but it removes app-side ability to report location and may remove the local key. Restore requires account verification and a newly generated installation key plus explicit proof. A later purchaser is never silently tracked or attached to a previous owner's record. Conflicting claims create a review case; reviewers must not gain arbitrary location access as a side effect.

See [device identity](../security/DEVICE_IDENTITY.md), [matching](DEVICE_MATCHING.md), and [ownership transfer](OWNERSHIP_TRANSFER.md).

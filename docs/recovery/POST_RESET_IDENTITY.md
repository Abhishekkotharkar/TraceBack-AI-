# Post-reset identity

A normal consumer factory reset removes app execution and may destroy installation keys and local evidence. Cloud records can remain under the retention policy, but a new install cannot identify the same physical handset from model, hardware description, IMEI entry or a prior installation ID alone.

The owner signs in with an existing account factor and selects an existing cloud Device Passport. A fresh installation creates a new P-256 key in platform secure storage, registers a pending installation, signs the server enrollment challenge, and receives a new installation ID only after the server validates current ownership and proof. The cloud device record/ID persists; the former key is revoked when the new proof succeeds. If the user cannot prove ownership, recovery enters the existing account/dispute path rather than linking by hardware similarity.

A new buyer must enroll independently after an authorized ownership transfer. A former owner must never receive the buyer's future location, identity, contact information or enrollment state. Current device identity routes do not implement ownership transfer, so cross-account transfer is unavailable. See [consumer recovery](FACTORY_RESET_RECOVERY.md), [reset security](../security/RESET_RECOVERY_SECURITY.md), and [identity engine](../security/DEVICE_IDENTITY.md).

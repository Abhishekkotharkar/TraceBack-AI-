# Rotating identifiers

The protocol goal is short-lived discovery material without stable account/device identifiers on air. Rotation alone does not prevent correlation through timing, radio fingerprints, repeated proximity, or backend query patterns.

A reviewed design must specify key generation and derivation, epoch scheduling, clock skew, payload size, replay windows, authenticated encryption, lookup authorization, multi-device key recovery, and ownership transfer. Finder and server should not learn owner identity from the advertisement.

Transfer requires future discovery secrets unavailable to the previous owner; merely revoking API access is insufficient if the former owner can derive future keys. Key loss must have an honest unrecoverable-data path where necessary.

No concrete cryptographic protocol is approved. See [key management](../security/KEY_MANAGEMENT.md), [anti-stalking](../security/ANTI_STALKING.md), and TB-023/P12 in [requirements](../../REQUIREMENTS.md).

# IMEI registration and recovery

## Implemented behavior

The current owner may register multiple manually supplied IMEIs through `POST /api/v1/devices/{device_id}/identifiers/imei`. The API validates the 15-digit Luhn checksum, requires an authenticated verified-phone account and fresh MFA, encrypts the value at rest, stores a purpose-keyed HMAC for private equality matching, masks normal output, and rejects duplicates for the same device. `GET /api/v1/devices/{device_id}/identifiers/imei` and the evidence export are current-owner-only. Full IMEI values are never returned by these APIs.

The equality hash is scoped with a purpose prefix and the configured device-data key. It is not an identifier suitable for public lookup. Key rotation needs an explicit rehash procedure before deployment. Legacy encrypted IMEIs are lazily hashed during an owner-authorized retailer check; unreadable legacy values do not match.

## Matching and evidence

An exact keyed-hash match tells the service only that the supplied IMEI equals a value previously submitted for the device. A checksum establishes formatting only. Neither proves legal ownership, device authenticity, theft, or current location. Passport states and retailer checks preserve that distinction. Document review can elevate evidence to `document_reviewed` only after an MFA-protected human reviewer attests to inspecting the original and records an external review reference. The app stores an encrypted owner statement and encrypted review metadata; it does not store or scan document files, connect to an issuing authority, or set `legal_title_verified=true`.

## Recovery boundaries

Owners can include masked IMEI records in a bounded, authorized evidence export and follow [CEIR guidance](CEIR_RECOVERY.md). TraceBack does not submit a CEIR request, query telecom networks, obtain tower location, or automatically read IMEI from an ordinary Android/iOS application. Retailer checks require a separate, single-use owner authorization and reveal no owner identity or location. See [stolen-phone resale](STOLEN_PHONE_RESALE.md), [device identity](DEVICE_MATCHING.md), and TB-008/TB-045 in [requirements](../../REQUIREMENTS.md).

## Open verification limits

External encrypted document storage, document malware scanning, issuing-authority verification, and a formal legal evidence-review policy are not integrated. Until selected and reviewed, the human-review endpoint is a restricted internal attestation workflow, not a legal ownership determination.

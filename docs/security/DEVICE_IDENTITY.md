# Device identity engine

**State:** Backend enrollment and proof-of-possession flows are implemented for development. The Android Keystore adapter is integrated into the Phase 05 Android app and its debug build is being verified; iOS remains source-only.

## Identifier meanings

| Identifier | Issuer | Meaning | User-facing treatment |
| --- | --- | --- | --- |
| `USER_ID` | Backend | UUID for the account | Internal; users do not need to memorize it |
| `TRACEBACK_DEVICE_ID` | Backend | UUID for a durable device registry record | Shown as a label in the passport when useful |
| `INSTALLATION_ID` | Backend | UUID for one app installation/key lifecycle | Internal; replaced after key recovery or reinstall |
| `PUBLIC_DEVICE_KEY` | Installation | Base64-encoded 65-byte uncompressed P-256 point | Never used as a secret |
| `DEVICE_OWNERSHIP_ID` | Backend | UUID for an ownership epoch | Internal; authorization binds to the current epoch |

Identifiers are independent. Model, RAM, storage, battery, OS version and other hardware declarations are not unique identity proofs.

## Enrollment protocol

1. A verified mobile-number credential and account session are required. Email-only accounts cannot enroll devices until their mobile number is verified. In the current development API, phone OTP verification establishes that credential; production OTP delivery is not configured.
2. The client submits a platform, label, supported hardware fields and a public key. The API validates bounds and hashes the key to a fingerprint.
3. The backend creates a durable device UUID, one current owner epoch, a pending installation/key, a self-declared passport and a single-use challenge that expires after five minutes.
4. The client signs the challenge with its installation private key using ECDSA with SHA-256. The API verifies the ASN.1 DER signature against the P-256 public point, checks that the authenticated user owns the active epoch, consumes the challenge, and activates the new key and installation.
5. Failed, expired or replayed proof cannot activate the installation. Responses do not reveal whether another account owns a matching key.

The API stores hardware metadata as authenticated Fernet ciphertext using the independent `TRACEBACK_DEVICE_DATA_KEY`; the key must be backed up and rotated through a planned key migration. TLS and encrypted database volumes remain deployment requirements. The API does not collect a location during enrollment. Location permission and consent are separate.

An owner may submit a 15-digit IMEI through `POST /api/v1/devices/{device_id}/identifiers/imei`. The API checks length and the Luhn check digit, encrypts the submitted value, and returns only its final four digits. This is a checksum-only, user-declared identifier, not proof of ownership or a platform-granted IMEI read. Barcode/OCR capture and purchase-document review are not implemented in the current mobile projects.

## Reinstall and recovery

A previously registered public-key fingerprint cannot create another installation. Once a new key proves possession during owner-scoped restore, prior active installation keys are revoked. Reinstallation creates a new key and must use the authenticated owner-scoped restore endpoint to request a proof challenge for the existing device. An account recovery factor can restore account access; it does not by itself prove possession of a phone. The app must verify the new key before activation. Ownership conflicts should be referred to a review workflow; hardware similarity alone never rebinds an installation.

After factory reset, the cloud record and its cloud Device ID remain. A deleted app cannot send location or prove the deleted installation key. A fresh enrollment can only reconnect through an authorized identifier or verified recovery process; this prototype does not claim reset persistence, unrestricted IMEI access, power-off location, carrier tracking, or continued tracking of a later buyer.

## Platform adapters

- Android source: [`DeviceIdentityKeyStore.kt`](../../apps/android/app/src/main/java/ai/traceback/identity/DeviceIdentityKeyStore.kt) uses Android Keystore P-256 signing. Android Keystore examples document EC signing; device-level backing varies and must be checked at runtime ([Android Keystore documentation](https://developer.android.com/privacy-and-security/keystore)). A successful debug build does not yet establish physical-device compatibility or hardware backing.
- iOS source: [`DeviceIdentityKeychain.swift`](../../apps/ios/Identity/DeviceIdentityKeychain.swift) stores a non-synchronizing P-256 signing key in Keychain with `WhenUnlockedThisDeviceOnly`. This source does not claim Secure Enclave backing. No Xcode project or macOS build is present, so compilation, restore behavior and key protection are unverified.

## Current interfaces

- `POST /api/v1/devices`: authenticated pending enrollment.
- `POST /api/v1/installations/prove`: challenge signature proof.
- `POST /api/v1/devices/{device_id}/installations`: active owner scoped reinstall challenge.
- `GET /api/v1/devices/{device_id}/passport`: current owner only.
- `POST /api/v1/devices/{device_id}/disputes`: current owner dispute record.

See [passport](../recovery/DEVICE_PASSPORT.md), [matching rules](../recovery/DEVICE_MATCHING.md), and the [database schema](../database/TABLE_SCHEMAS.md).

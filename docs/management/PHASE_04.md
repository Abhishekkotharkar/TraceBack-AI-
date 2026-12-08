# Phase 04 - Device Identity Engine

**Status:** In progress; backend development slice implemented, native build and platform integration evidence pending.
**Scope:** Authenticated registration, durable cloud ID, installation ID, key proof, owner-scoped restore, encrypted hardware metadata and manual IMEI validation, passport ownership checks and dispute reporting. The earlier iOS recovery work is deferred and is not included in this phase.
**Authorization:** Explicitly requested for Phase 04 on 2026-11-30. Do not start Phase 05 automatically.
**Requirement coverage:** TB-004, TB-005, TB-006, TB-008, TB-009 and TB-045; normative acceptance criteria remain in [REQUIREMENTS.md](../../REQUIREMENTS.md).

## Tasks and deliverables

| Task | Work | Evidence/state |
| --- | --- | --- |
| P04-01 | Implement verified-session device enrollment and UUID identities | FastAPI endpoints and database tables present |
| P04-02 | Bind installations using expiring one-time P-256 ECDSA/SHA-256 proof | API replay, duplicate and rotation integration coverage |
| P04-03 | Implement owner-scoped restore and ownership conflict/dispute flow | Restore requires current owner; dispute endpoint records an owner claim |
| P04-04 | Encrypt permitted hardware declarations and keep passport evidence bounded | Fernet ciphertext at rest; self-declared passport only; manual IMEI endpoint validates checksum and returns masked value |
| P04-05 | Add Android Keystore and iOS Keychain adapters; verify lifecycle | Source adapters present; barcode/OCR capture and ownership-document review are not implemented; platform build unavailable in this workspace |

## Phase exit checklist

- User never needs to memorize identifiers; all IDs are UUIDs and friendly labels are supported.
- Enrollment requires a verified mobile number, account session and successful private-key challenge before protection becomes active.
- Replayed/expired proof, duplicate key registration and non-owner passport/restore/dispute access are rejected.
- Hardware metadata is bounded and encrypted before persistence; hardware values do not determine device identity.
- Manual IMEI entry is owner-authorized, checksum-validated, encrypted and masked in API responses. It is not treated as ownership proof.
- Key rotation creates a new installation only after current owner verification and new-key proof.
- Factory-reset documentation states the cloud record persists but the deleted application cannot report location.
- No claim of unrestricted IMEI access, reset-proof consumer tracking, power-off tracking, tower access, or covert later-buyer tracking is made.

## Exit gate

Backend identity tests pass, and Android/iOS adapters compile and complete lifecycle checks on supported devices. IMEI barcode/OCR capture and the document-review workflow must also be implemented or explicitly deferred by the product owner. These native/review portions remain open, so this gate has not passed.

## Verification evidence

Backend checks run in Docker with PostgreSQL/PostGIS and Redis. At the Phase 04 review the repository had no Android Gradle application. Phase 05 subsequently integrated the Android Keystore adapter; its debug build and JVM tests pass, while emulator/device validation is still pending. iOS remains source-only because no Xcode project/macOS toolchain is present. Phase 04 remains open pending supported-platform evidence. See [Phase 05](PHASE_05.md).

See [master plan](MASTER_PLAN.md), [task backlog](TASK_BACKLOG.md), [device identity](../security/DEVICE_IDENTITY.md), and [passport](../recovery/DEVICE_PASSPORT.md).

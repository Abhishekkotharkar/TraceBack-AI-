# Encryption boundaries

Use current approved TLS configurations for network traffic and managed encryption at rest for database volumes, evidence storage, and backups. Protect local sensitive SQLite data with a vetted encryption solution selected during implementation.

Online location is decryptable by authorized backend services to support scoped PostGIS queries. Therefore the online pipeline is not end-to-end encrypted. This limitation belongs in privacy disclosures and operator controls.

The proposed BLE pipeline aims for owner-decryptable sightings, but protocol choice, metadata leakage, key backup, multi-device access, and transfer revocation are unresolved research questions. Do not claim E2EE before review and testing.

Prefer well-maintained cryptographic libraries and authenticated encryption; never invent primitives. See [key management](KEY_MANAGEMENT.md), [rotating identifiers](../recovery/ROTATING_IDENTIFIERS.md), and TB-036 in [requirements](../../REQUIREMENTS.md).

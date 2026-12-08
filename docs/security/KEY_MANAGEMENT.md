# Key management

| Key class | Proposed protection / lifecycle |
| --- | --- |
| Installation signing | Platform Keystore/Keychain; rotate through authenticated re-enrollment |
| Local SQLite encryption | Random key protected by platform secure storage; purge on withdrawal/logout where applicable |
| Server signing | Managed KMS/HSM-backed service; key IDs and staged verification rotation |
| Sensitive-field encryption | Envelope encryption with scoped access and audited decrypts |
| OTP verifier | `otp_pepper`; keyed verifier separate from plaintext OTP |
| IMEI/transfer-phone HMAC | `device_data_key` with distinct purpose prefixes; HMAC values never returned |
| MFA/evidence/IMEI encryption | Fernet ciphertext derived from `device_data_key` in current implementation |
| BLE owner keys | Research design; recovery and transfer secrecy need independent review |
| Backup keys | Separate operations access; tested restoration |

Inventory key purpose, owner, algorithm/library, creation, rotation, revocation, and recovery procedure. Never derive device secrets from IMEI or a phone number.

Current development implementation reuses `device_data_key` for Fernet field encryption and purpose-separated identifier HMAC. This is an interim configuration, not a production key hierarchy. Before production, move encryption and HMAC keys into separate managed KMS/HSM-backed keys, add key IDs and staged rehash/re-encryption, rotate MFA seeds under audited recovery, and test backup restore. Key rotation cannot silently invalidate retailer matching or evidence decrypts.

Key compromise must trigger scoped revocation and incident handling. Rotation tests include mixed-version clients and restored backups. See [encryption](ENCRYPTION.md) and [incident response](INCIDENT_RESPONSE.md).

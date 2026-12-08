# Integration architecture

| Adapter | Contract boundary | Failure behavior |
| --- | --- | --- |
| OTP provider | Challenge reference, delivery state, authenticated callbacks | Generic retryable response; no bypass OTP |
| Google identity | Validated issuer/audience/subject/nonce | Reject invalid assertions; no email-only merge |
| APNs / FCM | Opaque command wake hint | Command stays pending until device acknowledgement or expiry |
| Map tiles | Licensed tile/style resources | Textual evidence remains usable without tiles |
| CEIR | Official user-directed handoff initially | No automated filing or privileged status promise |
| Enterprise management | Verified tenant enrollment and capability | Fail closed when management status is unknown |
| Telecom | No adapter initially | Feature unavailable without an authorized contract |

External callbacks need authentication, replay defense, idempotency, and audit. Provider event success is not proof of device execution. Credentials are scoped per environment and loaded from a secret manager.

Object storage for purchase evidence is an unresolved addition; choose it only with retention, malware scanning, access-control, and deletion design. See [environment decisions](../devops/ENVIRONMENT_CONFIG.md).
# Managed-device protection extension boundary

`backend/app/protection_extensions.py` defines a provider adapter interface for eligible organization-owned devices. Eligibility requires a verified enrollment, tenant, supported management mode and positive ownership epoch. The registry is empty by default; Android Enterprise, Zero-Touch, Android Management API, Knox and Apple Automated Device Enrollment are mode identifiers only. No credentials, vendor API calls, system-level controls or production enrollment are active. Every future adapter must revalidate device, tenant, enrollment and ownership epoch per request. Capability claims such as reset prevention must come from an authorized provider response and must not be inferred from the TraceBack client.

# Factory reset recovery

## Mode A: consumer record-assisted recovery

The cloud Device Passport and verified ownership epochs may remain after reset according to retention. Prior owner-authorized location observations, Lost Mode state and recovery case history are evidence with timestamps and freshness; they do not give the deleted app new location access. The owner can authenticate on another device, review the passport and ownership history, create a lost/stolen/reset recovery case, export bounded evidence, use manual IMEI records (masked; checksum is not ownership verification), and follow official CEIR reporting instructions. CEIR is an external government service; TraceBack does not submit a report or receive telecom tracking data.

Same-account re-registration creates a new installation identity/key, then requires owner verification and server challenge proof. A conflicting or new account cannot claim the old cloud device by matching hardware specs or IMEI. A conflict opens a review path. The prior owner never receives a new buyer's location. Retailer safety checks remain unavailable until an authorized retailer API and two-party transfer protocol exist. Notifications are limited to existing service records; push delivery is not guaranteed.

## Mode B: enterprise reset recovery

Reset-time management restore requires prior eligible managed enrollment and an organization-authorized management provider. Android Management API/Android Enterprise, Zero-Touch, DPC, Samsung Knox and Apple Automated Device Enrollment/Return to Service each require provider account setup, tenant authorization, supported device/provisioning mode, credentials and provider-specific release procedures. The workspace has none of these credentials or eligible organization-managed test devices; every real integration is blocked and no provider API calls are made.

A normal consumer application cannot survive reset, report from a deleted installation, identify a new buyer's device, unlock a device or regain management authority. Never implement hidden persistence or bypass OS security. See [enterprise enrollment](ENTERPRISE_ENROLLMENT.md), [post-reset identity](POST_RESET_IDENTITY.md), [reset security](../security/RESET_RECOVERY_SECURITY.md), and [tests](../testing/FACTORY_RESET_TESTS.md).

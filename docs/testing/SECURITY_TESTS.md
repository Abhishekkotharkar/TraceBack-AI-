# Security acceptance plan

Prioritize broken object authorization, account recovery abuse, old-owner access, insider access, and BLE misuse. Construct two owners, two tenants, a merchant, a helper, an operator, and revoked installations.

Attempt ID substitution, role escalation, expired approvals, token reuse, signed-body tampering, nonce replay, CSRF, malicious uploads, and mass enumeration. Test transfer while commands, reports, and sockets are in flight.

Validate redaction by scanning synthetic sensitive canaries in logs and traces. Restore an old backup and prove deletion replay and command expiry before service activation.

Before public release, independent review covers authentication, transfer, cryptography, mobile behavior, and abuse handling. See [security testing](../security/SECURITY_TESTING.md), [threat model](../security/THREAT_MODEL.md), and [acceptance matrix](ACCEPTANCE_CRITERIA.md).

Phase 11 transfer/retailer cases additionally assert wrong buyer phone, stale or reused token, absent/replayed MFA, tampered device proof, former-owner access after epoch rollover, retailer status without authorization, IMEI mismatch, and hidden owner/location fields. API integration source is in `backend/tests/test_ownership_lifecycle_integration.py`; run only against disposable synthetic data. Concurrency stress and property-based race testing remain open.
Phase 12 API authorization coverage in `backend/tests/test_phase12_rescue_integration.py` must verify outsider denial, invitee-only acceptance, grant expiry/revocation, owner-epoch invalidation, location consent, step-up authentication and minimal snapshot output. Android tests must inspect PIN retry throttling and device-auth cancellation; iOS tests must inspect Keychain PIN checks and LocalAuthentication denial. No test may infer hardware shutdown or reset protection from the app lock.

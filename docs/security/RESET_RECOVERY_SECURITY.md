# Reset recovery security

## Consumer boundary

Cloud Device Passport, verified ownership epochs, consented pre-reset observations and case evidence can remain available under account authorization and retention. They are historical records, not present device contact. App removal, factory reset or power-off prevents an ordinary consumer app from submitting new observations. No hidden persistence, root exploit, private IMEI API, activation-lock bypass or system security restriction is allowed.

Re-registration requires account verification, current ownership, a new installation key and server challenge proof. Installation and owner epoch are checked on reports. Model, specs, IMEI checksum or retailer claims are not identity proof. Ownership conflicts fail closed to a dispute; never auto-link a different account after reset. Evidence exports are current-owner scoped, audit logged, stale labeled, bounded, and expose IMEI only masked.

## Enterprise boundary

Enterprise reset recovery is possible only for organization-owned devices enrolled before reset through an eligible management program, with verified tenant authority and authorized provider credentials. Setup-time reassociation, policies, reporting and release are management-provider functions. A consumer app cannot restore management after reset by itself. Tenant release must revoke old policy and location authority; transfer to an employee or buyer requires provider-supported release and separate owner enrollment.

All provider adapters remain blocked until the organization, authorization, Apple/Google/Samsung account, test tenant, managed hardware, enrollment profile and provider contract/API scope are established. Do not hard-code provider credentials or claim support based on documentation alone. See [enterprise enrollment](../recovery/ENTERPRISE_ENROLLMENT.md) and [Phase 10](../management/PHASE_10.md).

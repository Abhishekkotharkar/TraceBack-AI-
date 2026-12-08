# Enterprise enrollment and reset restore

## Required controls

A managed restore is conditional on organization ownership, verified tenant authority, supported enrollment mode, enrollment before reset, and provider approval. The management provider?not an ordinary app?reapplies device policy during supported setup. The organization reassociates its persistent inventory identity and installs a new app installation key; prior keys are revoked. Reporting resumes only after policy, app, consent and OS capabilities permit it. Device release removes tenant policy and access before transfer.

## Provider integration status

| Provider path | Supported interface concept | Status in this workspace |
| --- | --- | --- |
| Android Enterprise / Android Management API | Enterprise cloud policy and enrollment tokens | Blocked: no organization tenant, credentials or managed test device |
| Zero-Touch Enrollment | Authorized reseller/customer configuration during setup | Blocked: no eligible reseller/customer account or assigned device |
| Device Policy Controller | DPC provisioning and managed profile/device-owner APIs | Blocked: no DPC application, provisioning lab or eligible device |
| Samsung Knox | Knox Mobile Enrollment / Knox APIs under authorized account | Blocked: no Knox tenant, API key or eligible Samsung test device |
| Apple Automated Device Enrollment / Return to Service | MDM-assigned supervised device and Apple Business/School Manager | Blocked: no MDM server, ADE tenant or supervised test iPhone |

No real enrollment or reset recovery is implemented. Before an adapter is enabled, obtain organization authorization, provider-specific credentials via secret storage, test-tenant approval, device eligibility, supported OS/provider documentation, release/transfer procedures, tenant isolation tests and security review. Do not store provider secrets in source or in the mobile app.

Consumer devices without prior eligible management cannot automatically reassociate after reset. See [reset recovery](FACTORY_RESET_RECOVERY.md), [post-reset identity](POST_RESET_IDENTITY.md), and [platform feasibility](../architecture/PLATFORM_FEASIBILITY.md).

# Phase 10 - Factory reset recovery engine

**Status:** In progress; consumer record-assisted recovery APIs and documentation are implemented. Enterprise provider integrations are blocked, not complete.
**Authorized scope:** Consumer reset recovery and eligible enterprise enrollment research/interfaces only. Do not begin Phase 11.
**Requirement coverage:** TB-029-TB-030; canonical acceptance criteria remain in [REQUIREMENTS.md](../../REQUIREMENTS.md).

## Tasks

| Task | Work | Reviewable output |
| --- | --- | --- |
| P10-01 | Preserve and expose permanent cloud Passport and ownership history | Current-owner-only cloud record; no previous-owner identity leakage |
| P10-02 | Create lost/reset/ownership-conflict cases | Encrypted narrative, lost status, audit record and explicit no-agency-submission result |
| P10-03 | Export reset recovery evidence and IMEI assistance | Bounded owner export, masked IMEI, pre-reset timestamps, CEIR guidance only |
| P10-04 | Verify same-owner re-registration and conflict behavior | Fresh installation key, owner challenge proof, no hardware/IMEI auto-match |
| P10-05 | Define enterprise provider adapter contracts and eligibility gates | Android Enterprise, Zero-Touch, AMAPI, DPC, Knox and Apple ADE marked blocked until authorized credentials/devices exist |

## Consumer mode implemented

The backend retains the cloud Device Passport and ownership epochs independently of app installation. Owner-only ownership history returns epoch timestamps without prior owner IDs. Existing reinstall endpoints require current-owner authorization, a fresh key and challenge proof. New APIs create/list owner recovery cases, mark reported lost/stolen devices as lost, and export bounded current-owner evidence with saved current-epoch locations, masked IMEI, Passport evidence level and limitations. Recovery summaries are encrypted; audit rows do not contain the narrative or coordinates. CEIR and carrier reporting remains user-directed guidance, not a service submission.

## Enterprise mode

No real Android Enterprise, Zero-Touch, Android Management API, DPC, Knox, MDM or Apple ADE integration is configured. No authorized provider credentials, tenant accounts, managed test devices, DPC or MDM server are available. All integrations are blocked. Provider APIs must not be called or described as working until authorized enrollment, device eligibility and release/transfer validation are available. Documentation defines the required pre-reset enrollment, tenant proof, setup restore, installation key renewal, policy restore, permitted reporting and release flow.

## Limits and testing

Consumer reset/power-off tracking, automatic post-reset hardware recognition, previous-owner access to a new buyer, OS security bypass and hidden persistence are impossible/unsupported. Pre-reset locations are historical and may be stale. Retailer status checks, legal ownership verification, government/CEIR submission and recovery notification delivery are not implemented as external integrations.

Focused automated reset-flow API tests and physical reset tests remain outstanding; this workspace cannot execute destructive reset scenarios or provider-managed provisioning. See [factory reset recovery](../recovery/FACTORY_RESET_RECOVERY.md), [post-reset identity](../recovery/POST_RESET_IDENTITY.md), [enterprise enrollment](../recovery/ENTERPRISE_ENROLLMENT.md), [reset security](../security/RESET_RECOVERY_SECURITY.md), and [factory reset tests](../testing/FACTORY_RESET_TESTS.md).

## Exit gate

Close Phase 10 only after consumer reset/reinstall/ownership-conflict API tests pass, same-owner restore and new-account denial are demonstrated against a database, and each provider integration is either validated on an authorized eligible managed device or explicitly scoped out by the product owner. Enterprise implementation remains blocked until authorized credentials, tenant configuration and test devices are supplied. No consumer app may claim post-reset location tracking.

## Verification evidence

`python -m compileall -q backend/app` passed. `pytest backend/tests/test_location_recovery.py backend/tests/test_reset_recovery.py -q` passed 4 tests (one existing Pydantic deprecation warning). The final `python scripts/verify_docs.py` rerun passed (182 validated Markdown files, 827 relative links, 46 requirements; no errors). Database-backed API tests were attempted but failed before exercising routes because the configured Redis hostname `redis` did not resolve from the host test process. Destructive reset/reinstall tests and provider-managed reprovisioning tests were not run. No migration was added because recovery-case, passport, ownership, IMEI and location entities already exist. No Android/Apple provider integration or physical reset result is claimed.

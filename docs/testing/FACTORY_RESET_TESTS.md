# Factory reset and reprovisioning tests

## Consumer scenarios

| Scenario | Expected behavior | Execution status |
| --- | --- | --- |
| App uninstall/reinstall | Cloud Passport can be loaded after account verification; installation key is new or explicitly restored through proof | Automated tests not added; physical test pending |
| Normal factory reset | No location reports from deleted app; retained records remain time-stamped and historical | Device test pending |
| Same-owner account restore | Owner must authenticate; restore creates new installation challenge/key and validates proof | Existing identity API test covers reinstall rotation; reset itself pending |
| New account registration | Cannot claim same cloud device from model/specs/IMEI; no old-owner/new-owner data disclosure | Integration test pending |
| Ownership conflict | Fail closed, provide dispute route, do not expose other owner identity | Existing dispute API exists; reset conflict test pending |
| Lost report | Owner-only case creation records report and lost state; no agency/CEIR notification claim | Route implemented; API integration test could not run because configured Redis hostname `redis` did not resolve from host |
| Evidence export | Current owner only; bounded records, masked IMEI, no future buyer data, audit event | Route implemented; API integration test could not run because configured Redis hostname `redis` did not resolve from host |

## Enterprise scenarios

| Scenario | Expected behavior | Status |
| --- | --- | --- |
| Managed device reprovisioning | Only supported pre-enrolled organization device restores management at setup; renew app key | Blocked until authorized tenant/device credentials |
| Enterprise release/transfer | Provider confirms release; old tenant/reporting authority revoked before next owner enrollment | Blocked until provider integration and test tenant |

Do not replace unavailable devices/provider credentials with simulated successful tests. Record device model, OS, enrollment mode, provider, test tenant, ownership authorization, reset sequence and reviewer. The current Windows environment has no Apple ADE/MDM setup and no authorized Android Zero-Touch/Knox/Android Management tenant.


## Executed checks (2026-12-01)

`python -m compileall -q backend/app` passed. `pytest backend/tests/test_location_recovery.py backend/tests/test_reset_recovery.py -q` passed 4 tests (one existing Pydantic deprecation warning). `python scripts/verify_docs.py` passed. The existing API integration suite was attempted with a process-only development data key; two API tests failed before route assertions because Redis at the configured hostname `redis:6379` was unreachable from the host process. No local `.env` value was changed.

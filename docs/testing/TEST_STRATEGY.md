# Test strategy

Use a layered evidence plan: unit tests for deterministic rules, integration tests for database/worker invariants, API tests for contracts and authorization, native physical-device tests for lifecycle/radios, and end-to-end acceptance for user flows.

Highest-risk cases are ownership transfer races, OTP replay/recycling, stale grants, old installations, and deletion restoration. Use real PostgreSQL/PostGIS for transactional assertions; mocks cannot establish locking behavior. Use synthetic identities and coordinates.

Every result records requirement IDs, build/commit, environment, fixture, outcome, and evidence location. Distinguish not run, passed, failed, and blocked. Phase 00 has only documentation checks; product tests are planned.

See [acceptance matrix](ACCEPTANCE_CRITERIA.md), [security tests](SECURITY_TESTS.md), [BLE tests](BLE_TESTS.md), and [definition of done](../management/DEFINITION_OF_DONE.md).

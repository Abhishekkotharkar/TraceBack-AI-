# Unit test plan

Target deterministic domain behavior: OTP attempt/expiry decisions, refresh reuse handling, capability gating, command transitions, freshness classification, permission-state reduction, grant expiry, transfer preconditions, and local intelligence debounce.

Use an injected clock and controlled randomness interface. Test boundary times, missing data, duplicates, malformed input, and denied states. Avoid tests that merely repeat a library call or copy implementation logic.

Do not treat a unit mock of authorization as proof of database isolation. Pair rules with integration/API cases where persistence or concurrency matters.

Planned evidence covers TB-001, TB-003, TB-007, TB-010–TB-013, TB-017, TB-019, and TB-020/TB-026–TB-028/TB-047 from [requirements](../../REQUIREMENTS.md). See [integration tests](INTEGRATION_TESTS.md) and [acceptance matrix](ACCEPTANCE_CRITERIA.md).

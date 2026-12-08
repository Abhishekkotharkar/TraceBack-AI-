# Security testing

Build an adversarial test matrix around authentication, epoch isolation, delegation, retailer tokens, privileged reads, installation replay, and deletion restoration. Each control needs a denied case as well as an allowed case.

Use synthetic accounts and coordinates. Test concurrency in OTP consumption and transfer acceptance against real PostgreSQL transactions. Exercise token reuse, Redis loss, old commands after transfer, and live subscriptions after revocation.

Dependency scanning, secret scanning, static analysis, API fuzzing, and dynamic testing complement manual review. An independent protocol review is mandatory before BLE pilot enablement; penetration testing and abuse tabletop exercises precede release.

Record scope, build, findings, severity, remediation, retest, and unresolved risks. No tests have run yet except documentation validation. See [security test plan](../testing/SECURITY_TESTS.md) and [acceptance coverage](../testing/ACCEPTANCE_CRITERIA.md).

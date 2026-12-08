# CI/CD plan

Phase 01 establishes documentation/link checks, formatting/type checks, secret scanning, and component build pipelines once code exists. Later phases add unit, integration, API, mobile, and acceptance evidence tied to requirement IDs.

Use separate jobs and least-privilege credentials. Pull-request jobs do not receive production secrets. iOS signing runs on an approved macOS runner; release credentials are isolated from ordinary test jobs.

Release artifacts include dependency locks, SBOM, notices, build provenance, checksums/signatures where supported, and a capability manifest. Block release on unresolved critical security or privacy findings and failed required acceptance evidence.

Deployment needs an explicit release process, not merely a green build. See [definition of done](../management/DEFINITION_OF_DONE.md), [security testing](../security/SECURITY_TESTING.md), and [deployment](DEPLOYMENT.md).

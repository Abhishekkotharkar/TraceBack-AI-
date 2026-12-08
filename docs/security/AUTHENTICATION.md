# Authentication design

Use phone OTP for initial number verification while separating number control from existing ownership. A lost phone often means a lost factor, so offer recovery codes and an independently enrolled factor during preparation.

Store OTP and recovery-code verifiers safely, consume atomically, and avoid account enumeration. Recovery-code issuance is rate-limited and requires fresh MFA or account authentication within five minutes; the code is returned only once. Refresh credential rotation detects reuse. Sensitive actions require recent proof; privileged roles use phishing-resistant MFA.

Optional email and Google identity need verified linking from an authenticated session. A matching email or model/IMEI does not justify merging accounts. Number changes and recycling follow TB-043.

Exact policy values live in [requirements](../../REQUIREMENTS.md). See [auth flows](../web/AUTH_FLOWS.md), [API authentication](../backend/API_AUTHENTICATION.md), and [security tests](SECURITY_TESTING.md). No production identity provider is selected.

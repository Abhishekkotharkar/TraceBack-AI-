# Telecom compliance boundary

**Engineering review refreshed: 2026-12-02. Not legal advice.** TraceBack's current service has no operator-authorized location, SIM tracing, or privileged CEIR API access. Mobile-number verification has no production messaging provider; provider selection must include applicable sender registration, template, consent, and anti-abuse requirements. Do not assume that possession of an IMEI or a lost-device report grants a right to locate a handset or access telecom records.

Any future telecom integration needs Indian counsel to assess the current [Telecommunications Act, 2023](https://www.indiacode.nic.in/bitstream/123456789/20101/1/a2023-44.pdf), applicable rules and authorizations, an identified authorized partner, permitted purpose, geographic scope, data-sharing terms, security review, audit, and termination behavior. The Act text is not a conclusion that TraceBack is or is not a telecom service. Do not build an adapter against undocumented privileged endpoints.

Official [Sanchar Saathi / CEIR](https://ceir.sancharsaathi.gov.in/Home/index.jsp) provides official citizen services for blocking/reporting lost or stolen handsets. TraceBack's role is limited to user-directed assistance and guidance. There is no CEIR API integration, operator location, tower-data access, or legal-title adjudication. A stored request reference does not mean TraceBack can validate a police case or obtain tower data.

See [cellular boundary](../recovery/CELLULAR_RECOVERY.md), [CEIR assistance](../recovery/CEIR_RECOVERY.md), and TB-021/TB-031 in [requirements](../../REQUIREMENTS.md). Legal applicability is unresolved until the operating model and providers are selected.

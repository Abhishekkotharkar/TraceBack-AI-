# Open questions and blockers

Phase 00 document creation is not blocked. The questions below affect later implementation or release.

| ID | Decision needed | Responsible role | Required before |
| --- | --- | --- | --- |
| Q01 | Explicit instruction to start Phase 01 | Project owner | Any application implementation |
| Q02 | Team, budget, launch geography and operating entity | Project owner | Delivery commitments / legal drafts |
| Q03 | Exact toolchains, OS support and lab equipment | Engineering/mobile | Phase 01–04 builds and claims |
| Q04 | OTP provider, sender setup and abuse budget | Identity/operations | Live OTP |
| Q05 | Hosting region, secret manager and evidence storage | Platform/privacy | Staging with sensitive data |
| Q06 | Map tile provider, license and privacy behavior | Web/privacy | Map integration |
| Q07 | Recovery-factor UX and support dispute policy | Product/security | Phase 02 external testing |
| Q08 | Policy for merchant verification and ownership evidence review | Product/legal | Phase 11 rollout |
| Q09 | Google Sign-In scope and iOS equivalent-login review | Identity/iOS | Provider enablement |
| Q10 | BLE protocol, anti-stalking reviewer and measured thresholds | Security/mobile | Phase 09 |
| Q11 | Enterprise partner, authority and eligible device modes | Enterprise/legal | Phase 10 rollout |
| Q12 | Privacy/grievance contact, incident roster and legal review | Operations/legal | External pilot / release as applicable |
| Q13 | License, contributor terms and patent publication strategy | Project owner/legal | Public distribution/contributions |
| Q14 | Retention/availability defaults and capacity validation | Product/security/operations | Production |
| Q15 | Emergency-assistance naming and allowed store scope | Product/iOS/legal | Phase 07 enablement |

Assumptions used to keep planning concrete: adult-first, India-oriented assistance, no operator contract, no BLE network access, and native clients with provisional lab floors. These are recorded decisions for review, not claims that providers or approvals exist.

See [decision log](../architecture/ARCHITECTURE_DECISIONS.md) and [phase plans](MASTER_PLAN.md).

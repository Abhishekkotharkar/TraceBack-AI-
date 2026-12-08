# Risk register

Risk ratings are qualitative planning judgments, not calculated probabilities.

| Risk | Impact / likelihood | Mitigation | Owner role / gate |
| --- | --- | --- | --- |
| Stalking or former-owner access | Critical / plausible | Explicit consent, epoch revocation, no silent rebind | Security / every feature |
| SIM recycling or account takeover | Critical / plausible | Prepared recovery factors, no number-only device inheritance | Identity / Phase 02 |
| BLE background infeasibility | High / likely variability | Physical matrix and no-go option | Mobile research / Phase 08 |
| Poor participant density | High / unknown | Restricted pilot and honest coverage | Product / Phase 09 |
| Store rejection | High / plausible | Early policy review and accurate capability claims | Mobile / Phases 03–04, 12 |
| False resale accusation | High / plausible | Evidence levels, unknown status, dispute review | Ownership / Phase 11 |
| Insider location access | Critical / plausible | Independent approval, expiry, audit | Security / Phase 06 |
| Data restoration resurrects deleted access | Critical / plausible | Tombstone replay and restore drill | Operations / Phase 12 |
| Legal/provider uncertainty | High / unresolved | Assign reviewers and select lawful processing model | Product/legal / Phase 12 |
| Budget and staffing mismatch | High / unknown | Scope staged slices; avoid unsupported dates | Project owner / Phase 01 |
| Cryptographic design defects | Critical / unknown | Vetted libraries and independent protocol review | Security / Phase 08–09 |
| Enterprise capability overclaim | High / plausible | Enrollment-specific evidence and release checks | Enterprise / Phase 10 |

See [threat model](../security/THREAT_MODEL.md), [blockers](BLOCKERS.md), and [master plan](MASTER_PLAN.md). Residual risk acceptance requires a named accountable owner; none is silently accepted here.

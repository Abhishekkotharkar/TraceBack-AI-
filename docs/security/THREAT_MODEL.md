# Threat model

| Threat / actor | Boundary crossed | Controls | Residual risk / validation |
| --- | --- | --- | --- |
| Stolen SIM / recycled number | Account recovery | Prior factor, restricted recovery, session review | Social engineering; AT-043 |
| Malicious owner or former buyer | Tracking consent / epoch | Visible grants, transfer revocation, no silent rebind | Screenshots already obtained; AT-017 |
| Forged installation | Telemetry / commands | Key proof, nonce, epoch, expiry | Compromised OS can lie; AT-044 |
| Abusive finder | BLE observations | Ciphertext, replay controls, quotas, reporting | Correlation and Sybil attacks; Phase 08 review |
| Curious merchant | Ownership lookup | Seller token, minimal result, bounded queries | Collusion; AT-016 |
| Insider operator | Precise location | Independent approval, expiry, audit | Privileged infrastructure access; AT-015 |
| Provider outage | Availability | Durable outbox, expiry, safe failure | Delayed recovery; AT-037 |
| Malicious upload / request | API and evidence | Schema limits, safe parsing, malware controls | Parser vulnerabilities; security tests |
| Restored stale backup | Deleted data / old commands | Tombstone replay, expiry, epoch revalidation | Incomplete restore procedure; AT-035 |

Security lead maintains this table per feature change. Threat controls are planned, not verified. See [anti-stalking](ANTI_STALKING.md), [testing](SECURITY_TESTING.md), and [incident response](INCIDENT_RESPONSE.md).

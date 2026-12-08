# Phase 02 — Identity, enrollment and passport foundation

**Status:** Not started. Planned only.
**Accountable role:** Identity / backend lead; human assignee is not yet recorded.
**Entry dependencies:** Phase 01 foundation; selected OTP provider and account-recovery design.
**Requirement coverage:** TB-001–TB-006, TB-008, TB-009, TB-035, TB-043; acceptance definitions remain in [REQUIREMENTS.md](../../REQUIREMENTS.md).

## Tasks and deliverables

| Task | Work | Reviewable output |
| --- | --- | --- |
| P02-01 | Implement OTP challenges and abuse controls | Atomic verifier/attempt state with provider adapter and generic responses |
| P02-02 | Implement sessions, recovery factors and optional identity linking | Refresh reuse detection, recovery codes, secure number changes and Google linking tests |
| P02-03 | Implement device/installation/epoch enrollment | Challenge proof, protected key contract, new-installation rebinding |
| P02-04 | Implement basic private passport and consent records | Evidence-level display model and purpose-specific revocation |
| P02-05 | Implement deletion orchestration foundation | Session/ingestion revocation, durable jobs and tombstones |

## Exit gate

Replay, recycled-number and cross-owner tests pass; recovery works without the lost SIM using prepared proof; metadata alone cannot reclaim devices.

## Verification evidence

AT-001–AT-006, AT-008–AT-009, AT-035, AT-043; real database concurrency results. All evidence is currently not run/not produced. Record results, build, environment, reviewer, and remaining limitations before closing the phase.

Failure of a required gate keeps the affected scope unready; do not relabel it complete. Optional research can be explicitly excluded from release with accurate documentation.

See [master plan](MASTER_PLAN.md), [task backlog](TASK_BACKLOG.md), [dependencies](DEPENDENCIES.md), and [progress tracker](PROGRESS_TRACKER.md).

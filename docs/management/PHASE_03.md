# Phase 03 — Android online recovery

**Status:** Not started. Planned only.
**Accountable role:** Android lead; human assignee is not yet recorded.
**Entry dependencies:** Phase 02 identity/enrollment contracts; Android lab devices.
**Requirement coverage:** TB-007, TB-008, TB-010–TB-013, TB-038, TB-044; acceptance definitions remain in [REQUIREMENTS.md](../../REQUIREMENTS.md).

## Tasks and deliverables

| Task | Work | Reviewable output |
| --- | --- | --- |
| P03-01 | Implement Compose onboarding and purpose-specific permissions | Usable denial paths and current capability state |
| P03-02 | Implement protected local SQLite and upload queue | Bounded encrypted queue, idempotency and withdrawal purge |
| P03-03 | Implement location ingestion and Lost Mode reconciliation | Accuracy/time/source, current-epoch validation, versioned desired state |
| P03-04 | Implement bounded supported ring commands | Expiry, local cancel, duplicate handling, signed acknowledgement |
| P03-05 | Run Android lifecycle and accessibility matrix | Reference/vendor device evidence with unavailable states |

## Exit gate

Online flows and all denial/revocation cases pass on the declared Android matrix; background limits are visible and measured.

## Verification evidence

AT-007, AT-010–AT-013, AT-038, AT-044 plus physical-device logs/screens. All evidence is currently not run/not produced. Record results, build, environment, reviewer, and remaining limitations before closing the phase.

Failure of a required gate keeps the affected scope unready; do not relabel it complete. Optional research can be explicitly excluded from release with accurate documentation.

See [master plan](MASTER_PLAN.md), [task backlog](TASK_BACKLOG.md), [dependencies](DEPENDENCIES.md), and [progress tracker](PROGRESS_TRACKER.md).

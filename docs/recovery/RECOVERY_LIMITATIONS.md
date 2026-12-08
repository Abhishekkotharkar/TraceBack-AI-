# Recovery limitations

| Condition | Honest product behavior |
| --- | --- |
| Device off or battery depleted | Show retained evidence; no normal-app power-off guarantee |
| Factory reset or uninstall | Stop assuming old installation can report; require fresh enrollment |
| Permission denied or revoked | Disable affected collection and explain the missing capability |
| No internet | Queue permitted local evidence within limits; commands remain pending |
| BLE unavailable / no participants | Show no finding evidence, not an inferred position |
| Push delivered but no acknowledgement | Show pending/expired, not executed |
| New legitimate owner | End former owner's future tracking authority |
| IMEI/model match | Treat as review evidence, not ownership authentication |
| No operator contract | No telecom-tower location service |
| Unmanaged or ineligible device | No enterprise recovery claim |

Native platform recovery tools can have capabilities unavailable to ordinary apps. Product copy must describe TraceBack's measured behavior, not copy native-platform promises.

See [platform evidence](../architecture/PLATFORM_FEASIBILITY.md), [canonical constraints](../../REQUIREMENTS.md), and [acceptance coverage](../testing/ACCEPTANCE_CRITERIA.md).

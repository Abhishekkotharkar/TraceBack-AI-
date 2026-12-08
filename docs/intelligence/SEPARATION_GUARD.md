# Smart Separation Guard

Phase 12 stores an explicit owner preference for separation alerts. Safe-zone configuration remains on-device. The current API does not pair a companion or run BLE scans. BLE runtime stays disabled pending opt-in physical-device latency/missed-alert/battery measurements and independent anti-stalking review; saving this preference does not mean monitoring is active.

Use debounce, hysteresis, cooldown, and snooze to reduce oscillation. Treat radio loss as uncertain: a wall, suspended app, or disabled Bluetooth can resemble separation. Safe zones may suppress alerts locally if enabled.

Before any runtime enablement, measure missed separations, false alerts per usage hour, alert delay, and battery cost against a disabled baseline. Thresholds require experiment results before launch claims.

The feature must not silently monitor a partner or infer theft. See [safe zones](SAFE_ZONES.md), [false positives](FALSE_POSITIVES.md), and TB-027 in [requirements](../../REQUIREMENTS.md).

# Offline recovery measurable test criteria (RIE Phase 8)

**State:** Proposed research protocol only. No measurements have been run. Numeric targets below are exploratory gate proposals, not product commitments or normative requirements. Product/security/privacy owners must approve or amend them in `REQUIREMENTS.md` before any prototype execution that could affect a go/no-go decision.

## Trial setup and recorded evidence

- Test only authorized physical devices, synthetic accounts, synthetic key material and non-customer locations. Do not use a real person's movement history.
- Record model, Android/iOS version and build, app build/commit, BLE chipset if known, battery health/starting level, screen/process state, permissions, Bluetooth/location/network state, power-saving mode, advertising/scanning preferences, distance, orientation, environment and local radio congestion.
- Run each supported advertiser/helper pair separately: Android→Android, Android→iOS, iOS→Android, iOS→iOS. For each, record foreground, screen-locked/background, process termination/relaunch, reboot, Bluetooth-off, permission-revoked, low-power, no-helper, helper-offline and reconnect states. Label unsupported cells `NOT SUPPORTED/NOT RUN`, not pass.
- For every trial capture advertiser start/stop, observation timestamp, helper upload/queue timestamp, server receipt/accept/reject reason, duplicate status, packet payload capture, and any observed UI state. Never include secrets or real coordinates in retained evidence.

## Proposed measurable gates

| Measure | Proposed method | Exploratory target / no-go rule |
| --- | --- | --- |
| Foreground detection | At 1 m and 5 m in a controlled low-interference environment, 100 independent discovery attempts per supported platform-pair/role cell; repeat in at least two environments. Record detection latency distribution. | For cells claimed as foreground-capable, at least 95/100 detections within 60 seconds in both environments. Report p50, p95, missed count and RSSI distribution. Failure means keep that cell unavailable; do not average across devices/platforms. |
| Background detection | 100 attempts per documented OS lifecycle condition; include locked/background, app process absent, reboot and user force-stop separately. Use only documented OS APIs. | Exploratory target: at least 80/100 within 5 minutes for a background mode proposed for future support. A force-stop/reboot cell may be unsupported; document observed behavior and never promise it. |
| Event delivery | For detected reports, run 100 online uploads and 100 offline-queue/reconnect uploads per supported pair. | 100% accepted reports arrive only after internet returns; no queued report is presented as server-saved before receipt. Queue ordering must not let an older observation replace a newer report. |
| Replay, expiry, ownership and consent | Submit at least 1,000 negative events across duplicate IDs, expired token, wrong owner, wrong epoch, revoked target/helper/location consent, invalid signature and malformed payload. | Every invalid event is rejected; zero rejected events become visible in owner recovery. Any acceptance is an immediate no-go. |
| Identity and payload privacy | Capture BLE packets and inspect application logs, local queues, API traces and database rows with synthetic canaries. Include 100 attempts to probe/look up another device. | No permanent account/device/installation ID, phone, email, IMEI, name or precise coordinates in beacon payloads. No helper-visible owner identity. All cross-owner reads denied. Any leak or unauthorized read is a no-go. |
| Opt-out and queue purge | Toggle target and helper consent independently during foreground and background trials; inspect packets and queue storage. | In a running foreground session, advertiser/scanner stops within 5 seconds of opt-out. No new upload after server-acknowledged revocation. Unsent queue is logically invalidated immediately and physically purged on next app execution; any OS-delay limitation is documented. |
| Battery impact | Matched BLE-off and BLE-on 8-hour idle runs, separately for target and helper roles, at least 10 paired repetitions per device/model; fixed screen, network and system settings. Supplement OS battery estimates with external power measurement where possible. | Exploratory target: incremental drain no more than 3 percentage points on target and 2 points on helper over 8 hours, with per-run values and confidence interval. Any exceedance requires redesign or an approved revised threshold before further testing. |
| False location and signal interpretation | At least 100 controlled helper-location inputs including stale, coarse, spoofed, inaccurate and missing values; test RSSI across orientations, walls and distances. | Never label helper location as target GPS/live. Missing/invalid location yields no map pin. UI states `Nearby sighting`, observation time, source and uncertainty. No numeric distance/direction claim from RSSI. |
| Anti-stalking and false alerts | Independent reviewer defines a scripted set of at least 20 repeated-following cases and 50 benign co-travel/control cases; record detection, alert latency, false-alert count, disable path and safety copy. | Reviewer must set acceptable alert coverage/latency and false-positive ceiling before these runs. No production/pilot gate passes without reviewer sign-off and a documented response path; these thresholds are intentionally unresolved until threat review. |

The values above are initial proposals to make evidence reproducible; they are not evidence that the design meets them. Requirements TB-022/23/24 and acceptance cases AT-022/23/24 remain research/not run until the protocol and criteria are reviewed and physical testing is performed.

## Result reporting template

For each matrix cell, report `PASS`, `FAIL`, `NOT RUN`, or `NOT SUPPORTED`; trial count; successes/misses; p50/p95 latency; upload delay; false/duplicate/rejected event counts; battery start/end and matched delta; permission and lifecycle conditions; packet/log privacy review; failures/limitations; reviewer; and retained evidence location. Include device/OS/app build details but redact public identifiers and any non-synthetic location.

## References

- [Android BLE background communication](https://developer.android.com/develop/connectivity/bluetooth/ble/background)
- [Android Bluetooth permissions](https://developer.android.com/develop/connectivity/bluetooth/bt-permissions)
- [Android foreground-service start restrictions](https://developer.android.com/develop/background-work/services/fgs/restrictions-bg-start)
- [Apple Core Bluetooth background guidance](https://developer.apple.com/library/archive/documentation/NetworkingInternetWeb/Conceptual/CoreBluetooth_concepts/CoreBluetoothBackgroundProcessingForIOSApps/PerformingTasksWhileYourAppIsInTheBackground.html)
- [Apple unwanted-tracker alert guidance](https://support.apple.com/en-us/119874)

Related: [feasibility](OFFLINE_FEASIBILITY.md), [threat model](OFFLINE_THREAT_MODEL.md), [prototype plan](OFFLINE_PROTOTYPE_PLAN.md), and [BLE test plan](../testing/BLE_TESTS.md).

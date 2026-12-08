# Recovery Radar

## Current boundary

The Phase 11 retailer recovery interface is a registry-status check, not location radar. It has no public device search, map, BLE detection, distance estimate, direction estimate, telecom lookup, or owner identity disclosure. A retailer can check only after internal account verification and with a single-use, short-lived token issued by the current owner.

If a matching record is marked lost, has an open dispute, or has a pending transfer, the result says that human review is required. It does not assert theft or guilt. A retailer may submit a minimal referral. An internal reviewer gets an audited queue; no exact location or prior owner contact details are available in that workflow.

BLE-based nearby finding remains research-gated under [offline recovery](OFFLINE_RECOVERY.md) and TB-022/TB-025. Do not describe this registry portal as a live recovery radar or a clean-title service. See [retailer resale checks](STOLEN_PHONE_RESALE.md) and TB-016/TB-018 in [requirements](../../REQUIREMENTS.md).

# Component library

Reusable web components are implemented in apps/web/components: AppShell, PageHead, Panel, Simulated, Pill, Toggle, RecoveryMap and a shared icon registry. They render presentation state only; they do not authorize, persist, or transmit recovery actions.

Compose and SwiftUI should reproduce this behavior with native controls: device cards, evidence summaries, purpose-permission panels, recovery actions, consent grants, passport status, transfer review, retailer result, admin reason prompt, and map alternative. Components define loading, empty, stale, disabled, error and revoked states as appropriate.

The simulated-data badge stays visible near page titles or sample panels. Prototype maps state that no device connection exists. See [design system](DESIGN_SYSTEM.md), [screen inventory](SCREEN_INVENTORY.md), and TB-038 in [requirements](../../REQUIREMENTS.md).

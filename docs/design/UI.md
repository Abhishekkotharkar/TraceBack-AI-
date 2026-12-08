# User interface direction

## Android finder refinement - 2026-12-03

Home keeps the MapLibre map visible above a compact device sheet with a recenter control, current-phone location time/accuracy, and actual registered-device rows. Local capture starts automatically when foreground location permission is granted; Home has no capture start/stop button or switch. Pause is available in Settings and Android's visible foreground-service notification. Local observations remain in memory and are not uploaded. Home, Devices, Protect, Recover and Settings form bottom navigation. Recovery/protection actions stay in their destinations. Permission/GPS errors keep actionable settings links. Map attribution remains visible. See TB-038/TB-042 in the [requirements register](../../REQUIREMENTS.md).

The Devices screen shows only authenticated API results. It provides an explicit empty state with a register action, refresh/loading/error feedback, compact platform and registered labels, a selected-device marker and navigation to details. It omits online, battery and location claims unless verified telemetry is available. Device UUIDs and ownership epochs are kept out of the list UI; the Passport remains available from device details.

Light/dark semantic surfaces and text colors are defined in the native theme. The device card scrolls when its content exceeds the available height. Physical-phone verification covers the default dark-mode layout; large-text, screen-reader and light-mode acceptance remain pending.

## Earlier design baseline

TraceBack uses a calm premium security workspace: fine borders, soft surfaces, blue navigation, teal healthy states, amber uncertainty, restrained coral alerts, clear typography and generous spacing. Admin emphasizes scope and audit; retailer emphasizes minimal results and seller authorization.

The interactive web prototype includes public landing, owner dashboard, device list/add, simulated recovery/account routes and admin/retailer workspaces. Its location display is a CSS illustration; MapLibre is not integrated. No route calls an API. Sample values and interactions are labeled simulated.

Native screen designs are in [screen inventory](SCREEN_INVENTORY.md), [Android architecture](../mobile/ANDROID_ARCHITECTURE.md), and [iOS architecture](../mobile/IOS_ARCHITECTURE.md). Tokens and component behavior are in [design system](DESIGN_SYSTEM.md).

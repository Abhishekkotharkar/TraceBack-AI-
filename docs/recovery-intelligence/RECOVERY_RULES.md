# Recovery Intelligence Engine rules

These rules explain TB-048 and the accepted map decision ADR-019. [REQUIREMENTS.md](../../REQUIREMENTS.md) remains normative.

## Authorization and data

- The browser may show only reports returned for a device in the authenticated owner's current device list.
- FastAPI is the authorization authority. Middleware and hidden controls are not authorization.
- Every history read must pass the API's current owner, ownership-epoch, current consent and active installation-permission predicates. A cross-account or former-owner request must not reveal coordinates or device existence.
- No location is inferred from hardware specifications, IP address, map viewport, a local-only phone fix, or a test default.
- Never label the newest row `Live` without server freshness and an accurate description of the observation. Show observation time, receipt time, accuracy, and `Recent report`, `Last seen`, or `Not synced` as appropriate.
- No coordinate, address, device ID, installation ID, account ID, token, or recovery-case ID may be embedded in tile, analytics, or third-party URLs.

## Map-provider privacy and attribution

- MapLibre is a renderer; a tile/style provider is a separate service with separate terms and data handling.
- The map must explain that loading tiles sends tile requests which reveal the viewed area to the configured provider. The provider also receives ordinary network metadata such as the browser IP.
- The map does not send a TraceBack identifier or the location payload as a query parameter. Tile indices still reveal the map area; do not claim that coordinates are invisible to the provider.
- Require HTTPS style URLs and retain MapLibre's attribution control. The style/provider must specify valid data attribution. An empty attribution is not an acceptable production configuration.
- No provider API secret may be placed in a `NEXT_PUBLIC_*` variable. Public non-secret style URLs may be configured there.
- If map tiles are blocked or fail, keep the textual timestamp/accuracy summary and show an error. Never substitute sample coordinates.

## Test-data boundary

- Playwright fixtures may mock authenticated BFF responses and tile style JSON only inside the test runner.
- Screenshots, staging, and production must not use hard-coded device coordinates or account/device data.
- Use synthetic test accounts and disposable databases. Never test with a real lost-phone trail.

## Capability limits

- Map rendering does not collect a device location and cannot contact a missing phone.
- A point is the last server-accepted observation, not an uninterrupted or guaranteed live feed.
- A normal mobile application cannot report after uninstall, reset, power-off, permission denial, or unavailable network unless a separately authorized supported system integration exists.

Phase 2 checks consent on every API request. A withdrawal denies subsequent reads/uploads. The browser revalidates on refresh, reconnection, visibility resume and every two visible minutes; previously delivered data cannot be recalled while the browser is disconnected. Errors and denials clear its displayed point.

## Safe-zone rules (TB-051)

- Only the current owner configures zones for the active ownership epoch; safe zones are not shared with family, retailers or support.
- Enabling requires current location consent and an active proved installation/key with location permission. Withdrawal disables zones atomically; a later consent grant requires explicit re-enable.
- Evaluation occurs only when a new signed location report is accepted; it cannot wake an offline phone. Stale, future, inaccurate or out-of-order fixes cannot emit events.
- Accuracy-circle overlap with the boundary is ambiguous and produces no transition. The first definite fix is baseline only. Editing geometry/radius or re-enabling resets the baseline.
- Store no coordinates in transition history. Notifications are durable in-app rows only; push delivery is unavailable.
- Alert rows expire/cascade with source locations under owner retention. Current owners can disable/delete zones after withdrawing consent.

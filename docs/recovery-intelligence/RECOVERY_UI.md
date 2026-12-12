# Recovery Intelligence Engine map UI

## Placement

Phase 1 enhances the existing owner recovery location view in the current web portal. Device selector and map use the same selected device. The map is not added to the prototype dashboard's fabricated sample panel.

## Content hierarchy

1. Selected device label and platform.
2. Report state: `Recent server report`, `Last seen`, or `Not synced`.
3. Observation timestamp, server receipt timestamp and accuracy.
4. Map viewport with a device marker and an accuracy uncertainty circle only when the API returned a valid report.
5. Recent report timeline when the owner API returns more than one report.

## Map controls

- Zoom and rotation control with keyboard-accessible buttons.
- Center on the selected report.
- Fullscreen control.
- 2D/perspective toggle; perspective tilts the rendered map and does not imply elevation or terrain data.
- Light/dark style toggle using configurable style URLs.
- MapLibre provider attribution remains visible.

## Map loading and privacy

Before the first style/tile request, show a concise disclosure that the selected style provider can infer the viewed area from tile requests. Provide an explicit `Load map` action. Once loaded, preserve the disclosure in a compact note. Do not include TraceBack IDs or the location JSON in provider requests.

## States

| State | UI |
| --- | --- |
| Checking owner session | Compact skeleton; no coordinates. |
| No registered device | Explain device enrollment is unavailable until account/phone verification succeeds. |
| Device has no server report | `Not synced`; no map marker and no default center near the owner. |
| Recent server report | Marker, accuracy area, timestamp, accuracy, and server freshness state. |
| Stale report | `Last seen` and old observation time; retain uncertainty area, no live label. |
| API/session error | Actionable message and retry; clear report on all failures and account data on 401. |
| Consent/permission withdrawn | `Location access paused`; no map/coordinates; owner must restore consent on the authorized handset. |
| Browser offline | Explain reconnection; hide previously displayed coordinates until authorization is rechecked. |
| Tile/style failure | Keep textual server evidence, hide/clear map canvas, offer retry. |
| WebGL unsupported | Explain map is unavailable in this browser; keep timestamp and accuracy accessible. |

## Accessibility and responsive behavior

- Provide an accessible name and description for the map and text outside the canvas that duplicates all essential evidence.
- Give controls visible focus, descriptive names, and touch targets at least 44 CSS px where practical.
- Respect reduced motion; camera recentering uses a short ease only when requested.
- Mobile layout stacks details and map; fullscreen remains available when supported.
- Do not use color alone for freshness or device state.

Phase 2 adds registered-device selection, capture and server-received timestamps, source, last-reported battery/charging/network, manual refresh and automatic revalidation. Network is labeled as a reported snapshot; current connection stays unknown. No heartbeat or unseen OS permission state is invented.

## Phase 3: history and privacy controls

The existing owner recovery page adds timezone-local From/To filters, recorded fixes with observation and receipt timestamps/accuracy, start/end markers, a dashed connector, an accuracy visualization for the selected fix, cursor-based “Load older fixes,” and previous/play/pause/next playback. Playback selects actual fixes at recorded times; it does not animate between coordinates. State beside the map that the connector is not a verified route.

History retention is an account preference applied to all current owned devices: 1, 3, or 7 days (default 7; server maximum 7). Deleting history requires a clear irreversible-action confirmation and clears displayed coordinates after success. Consent revocation blocks map/history reads while still allowing the current owner to delete retained history. A denied read clears displayed points. Active database deletion does not mean every protected backup copy has physically expired.

## Phase 5: safe-zone management

The signed-in owner portal adds safe-zone create/edit/disable/delete for the selected current device, a MapLibre click-to-select center, typed coordinate alternative, 100–50,000 m radius slider, and separate entry/exit in-app notification preferences. Disclose before tile loading that the map provider receives the viewed area and ordinary network metadata. If consent/installation permission is absent, show the backend paused state; never call the zone actively monitored. Alert rows show transition, observation time, reported accuracy and whether an in-app notification was queued, without coordinates. QA-only sessions do not call production safe-zone BFF routes. Native Android/iOS safe-zone UI is not integrated.

## Phase 7: recovery assistant

The owner recovery view includes a selected-device assistant. It asks natural-language recovery questions and returns an evidence-backed response with separate **Verified facts**, **Uncertainty**, and **Suggested next steps** groups. It can explain saved status, the latest server report, its observation and receipt times, reported accuracy, retained history, owner case states, unknown connectivity, troubleshooting, and official reporting steps. It never calls a point live, guesses a route or battery/online state, identifies a person, searches CCTV or executes a command.

The assistant is available without Ollama. A per-request checkbox asks whether the owner wants the configured local Ollama intent classifier; the backend must also have local Ollama explicitly enabled. UI copy explains that the classifier receives only the question, not device data. On unavailable/unconfigured Ollama, deterministic rules respond and the UI shows the fallback note.

The owner may separately select **Generate & download JSON** to create an incident summary. When authorized, this may include the saved coordinates and timestamps. The browser downloads it for the owner; nothing is submitted to police, CEIR, a carrier or another service. Do not show that action as executed until the explicit report request succeeds. The assistant does not authorize remote commands. See [TB-053](../../REQUIREMENTS.md).

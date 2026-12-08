# Navigation

Android navigation uses Home, Devices, Protect, Recover and Settings. Home contains the current-phone map, recenter control, and actual device rows. Devices loads the authenticated account's device list on entry and supports explicit refresh, registration, selected-device detail, and honest loading/empty/error states. Protect and Recover group existing modules; their cards link to existing destinations and do not assert unavailable service state. Settings holds account and configuration tools. Device details remain contextual. This supersedes earlier Android tab proposals; iOS navigation is unchanged. Permission denial leaves passport and security screens usable subject to authentication.

The user web prototype uses a responsive rail for Dashboard, My devices, Recovery cases, Live location, Device Passport, Lost Mode, Offline recovery, Privacy, Security and Settings. Landing, Features and How it works lead to registration.

Admin and retailer previews use separate roots at /admin and /retailer. These routes do not enforce access control; production requires independent authentication and server scopes. Deep links must recheck resource access. See [screen inventory](SCREEN_INVENTORY.md) and [authorization](../backend/API_AUTHORIZATION.md).
# Phase 12 recovery paths

The account/security area links Protection Health and backup recovery-code setup. Recovery links to Emergency Rescue, Trusted Contacts, Lost Mode, Battery Guardian, Separation Guard and Travel Guard. Sensitive share/Lost Mode actions require local PIN plus OS authentication and server-side recent-authentication/MFA when configured. Cancel and permission-denied states remain available; no screen implies emergency dispatch or guaranteed device execution.

# Screen inventory

**Design status:** Android native screens exist for the implemented TraceBack routes and use the configured API for account-owned device lists. iOS, web and portal completeness varies by repository status; prototype/admin/retailer screens are not assumed to be live or authorized. This catalog describes intended presentation, not proof that every capability is implemented.

## Android and iOS screens

| # | Screen | Main content / interaction | Capability note |
| --- | --- | --- | --- |
| 1 | Splash | Mark, progress and accessible app name | No collection before consent |
| 2 | Onboarding | Preparation/recovery overview; skip/continue | Honest platform scope |
| 3 | Mobile login | Country code, number and privacy note | OTP service absent |
| 4 | OTP verification | Six-digit entry, paste/autofill and resend | No OTP generated |
| 5 | Registration | Name, terms and recovery-factor setup | Adult-first |
| 6 | Google Sign-In | Optional provider and linking explanation | No provider integration |
| 7 | Permission onboarding | Purpose cards for location, notifications and Bluetooth | Consent separate from OS permission |
| 8 | Hardware registration | Label/model; optional owner-entered identifier | No automatic IMEI claim |
| 9 | Device Passport | Record, evidence level and ownership status | Not legal title |
| 10 | Home dashboard | Readiness, devices, cases and activity | Simulated values labeled |
| 11 | My Devices | Authenticated device list, refresh, add action, selected state and detail navigation | Only API-returned devices; no fabricated battery, connectivity, location or online state |
| 12 | Add New Device | Guided registration and privacy notes | Fresh installation proof |
| 13 | Device Details | Capabilities, evidence and actions | Platform dependent |
| 14 | Live Location | Map/list toggle, timestamp, accuracy and source | No live prototype feed |
| 15 | Location History | Time-bounded list/map and stale state | Retention applies |
| 16 | Offline Recovery | BLE explainer and limitations | Research; inactive |
| 17 | Lost Mode | Desired state, acknowledgement and cancel | Does not imply OS lock |
| 18 | Factory Reset Recovery | Account steps and fresh enrollment | Post-reset consumer tracking unsupported |
| 19 | IMEI Registration | Manual entry, source and masking | Optional only |
| 20 | Emergency Rescue | Choose contacts and review expiring snapshot | No dispatch |
| 21 | Trusted Contacts | Recipient, scope, expiry and revoke | Explicit adult grants |
| 22 | Separation Guard | Pairing, threshold and false-alert education | Research, opt-in |
| 23 | Battery Guardian | Local threshold, cooldown and attempt status | Best effort |
| 24 | Ownership Transfer | Seller/buyer confirmation and revocation preview | Buyer enrolls independently |
| 25 | Buy Used Phone | Seller token, minimal result and evidence level | Unknown is not clean title |
| 26 | Notifications | Action state, source and dismiss | Delivery is not execution |
| 27 | Privacy Settings | Purpose controls and data access | Revocation visible |
| 28 | Security Settings | Sessions, factors, recovery and sign-out | Recent auth for sensitive changes |
| 29 | Profile | Contact, locale and verification state | Verification explicit |
| 30 | Help and Support | Guidance, official links and abuse reporting | No guarantee |

## Web, admin and retailer

**User website:** Landing page, Features, How it works, registration/login, Recovery dashboard, My Devices, Device Passport, Location map, Lost Mode, Recovery case, Ownership transfer, Emergency Rescue, Account settings.

**Admin:** Overview, Users, Devices, Recovery cases, Ownership disputes, Retailer verification, Security logs, API monitoring, Settings.

**Retailer:** Registration, Retailer verification, Device safety check, Ownership transfer assistance, Recovery case referrals.

## Common states and navigation

Every data screen specifies loading, empty, unavailable, stale, unauthorized/revoked and recoverable error states. Mobile uses Devices, Recovery and Account tabs with contextual detail. Web owner navigation groups recovery and account; admin and retailer have distinct shells. Dark mode and English/Hindi/Marathi layout readiness apply across all screens.

See [navigation](NAVIGATION.md), [wireframes](WIREFRAMES.md), and [acceptance](../testing/ACCEPTANCE_CRITERIA.md).
# Phase 12 additions

Mobile navigation exposes Travel Guard and Protection Health alongside existing Battery Guardian, Separation Guard, Trusted Contacts, Emergency Rescue, Lost Mode and Security settings. Screens state which preferences are saved versus actively enforced, preserve timestamped/no-data states, and offer keyboard/screen-reader-accessible confirmation controls. Missing push, BLE runtime, safe-zone geofencing, or background reporting is labeled unavailable.

# TraceBack AI Android: current feature guide

This guide describes the Android 0.6.0 source in this repository. A screen being present does not mean every service is connected. Server-dependent steps require the configured backend to be reachable; only server responses count as accepted or acknowledged.

## First use

1. Open TraceBack and choose **Continue**.
2. Register with your name, phone number, email and password, or sign in with the existing email/password account. Passwords need at least 12 characters.
3. Email/password registration stores the phone as **unverified** and does not send an SMS. Device enrollment requires phone ownership verification.
4. For an existing email/password account, open **Settings → Verify phone for this account** to link and verify the number on that same account. This requires recent sign-in and fresh MFA when configured. It does not switch accounts or create a second account. A number verified on another account cannot be linked.
5. A verification code is available only when a real SMS provider or a private backend explicitly configured with `TRACEBACK_ENVIRONMENT=development` is available. Development codes must never be used in production. Google Sign-In is unavailable because Android OIDC linking is not configured.
6. The permissions and device setup screens explain which data Android can provide. The app does not automatically read IMEI.

## Main navigation

| Destination | What it does | Current status and limits |
| --- | --- | --- |
| **Home** | Shows the map, recent position on this phone, accuracy and recenter action. Opens the device list from the sheet. | If location permission is granted, a visible local foreground session starts when Home opens. Local fixes remain in memory on this phone and are not uploaded. Android may delay or stop updates. Pause automatic updates in Settings; the Android service notification also has Stop. |
| **Devices** | Refreshes the authenticated account's registered-device list. Select a row for details and its Device Passport. The Passport loads the selected device on entry and can be manually refreshed. | Only API results are shown. Empty/error states are real. **Register a phone** enrolls the physical phone running the app; it does not remotely add another handset. Another handset must run TraceBack and sign in to the same account. Backend phone-verification requirements apply. |
| **Protect** | Opens protection health, permission setup, Battery Guardian, Separation Guard, Travel Guard and app security. | Protection Health reads current Android permission, system-location, notification, battery-optimization and service state. Battery Guardian can schedule a best-effort local reminder. Travel and separation settings are preferences; BLE companion detection and safe-zone geofencing remain disabled. App PIN plus Android biometric/device authentication gates selected sensitive actions; it does not lock Android or prevent shutdown/reset. |
| **Recover** | Opens the recovery map, location history, Lost Mode, BLE explanation, reset guidance, Emergency Rescue and Trusted Contacts. | Cloud recovery needs an enrolled installation, current owner authorization, consent, permissions and a reachable backend. Local Home fixes are separate. Lost Mode records a requested state; device acknowledgement is not guaranteed. Emergency Rescue shares a bounded snapshot with accepted contacts; it does not contact emergency services. |
| **Settings** | Pauses or resumes automatic location updates and links to device, recovery, account, privacy and security screens. Each link shows its key requirements or availability limits before opening. Turning updates on takes you to Home to resume and handle any required permission request. Cloud reporting still requires its separate opt-in in Recover. | The on-device service state is shown separately from the saved switch. Turning the switch off stops either local or cloud capture and disables automatic resume; already authorized queued reports remain eligible to sync. Permission revocation and Android battery controls can still stop service. |

## Common tasks

### See this phone on the map

Allow foreground location and notifications when Android asks. Open Home; there is no Start button. The map recenters when a new fix arrives. Tap the map's current-location control to request a fresh fix. Home identifies this as on-device data. It is not the same as a server location report and does not appear on another phone.

### Send an authorized location report to the server

Open **Recover → Locate a device**. Select a registered device, record location consent, and allow the required background access and notifications before starting cloud reporting. **Request one location** queues a signed report and attempts upload; the screen distinguishes queued from server accepted. An opted-in cloud foreground session may resume if Android reclaims the process, after the app revalidates permission and owner authorization. Stop, sign-out and consent withdrawal disable resume; force-stop and reboot are not recovered automatically. If the account has no verified device enrollment or the endpoint is unreachable, cloud reporting is unavailable. Do not treat a map tile or local dot as proof of a server report.

### Check saved location history

Open **Settings → Location history** (or the history entry in Recover). Refresh to load saved server reports for the selected device. Each report shows observation time and accuracy; an empty list means the API returned no saved reports. The offline queue is reported separately. Home's local-only observations are not uploaded into this history.

### Register the current phone

Open **Devices → Register a phone**, check the hardware summary, choose a friendly label and submit. This creates a new enrollment for this installation unless this same installation is already registered, in which case the app reuses the known enrollment. A phone verification error means the account has not proved ownership of its number. The Android email-registration flow cannot link/verify that number yet; do not repeatedly retry or create another account to bypass it.

To restore this phone under an existing device record, open **Devices**, select the record, then choose **Enroll this phone for the selected device**. The server must confirm that this account is the verified current owner. Reinstall/reset does not automatically identify the hardware.

### View the Device Passport or enter an IMEI

Select a registered device, open its details, then choose **View Device Passport**. Passport evidence is self-declared and is not proof of legal title. IMEI entry is manual and may require a selected, verified device. A valid checksum is not ownership verification. Do not send an IMEI to public chat or untrusted support.

### Use Lost Mode and recovery contacts

Lost Mode requires a selected owner device, app PIN and Android device authentication; MFA is requested if enabled. The server records the desired state, but a remote phone may not acknowledge it. Trusted Contacts uses account UUID invitations, accepted grants, expiry and revocation. Emergency Rescue requires accepted contact-grant IDs and confirmation; it queues a time-limited information snapshot only. Check the resulting state; do not assume a push was delivered or an action executed.

### Transfer a device to a buyer

Both parties need signed-in accounts with verified phone numbers. The seller must enable authenticator MFA, select the device on its active enrolled phone, enter the buyer's verified phone and create an invitation. Use **Share invitation link** to send the one-time 24-hour token only to the intended buyer. The buyer enters that link in the transfer screen and accepts from the account whose verified phone matches. The buyer shares the returned transfer ID, their own TraceBack user ID, and possession challenge with the seller. The seller enters those values on the enrolled device, verifies MFA, then confirms with app PIN and Android device authentication. The app signs the canonical proof with the Android Keystore key; the server transaction advances ownership and revokes the prior installation. The buyer refreshes **Devices**, selects the transferred record and enrolls a fresh installation.

This Android screen shares a link and accepts a token manually; QR scanning/rendering is not included. The flow was built but not tested against a live API/database. If phone verification, MFA, or the device possession key is unavailable, transfer is blocked. The receipt does not prove legal title.

### Set up authenticator MFA and recovery

Open **Settings → App lock and account security**. Set an app PIN first. Choose **Set up authenticator MFA**, confirm with Android device authentication, then add the one-time secret to a TOTP authenticator and enter its six-digit code before the five-minute setup expires. The server requires recent account authentication to begin enrollment; if the session is older than five minutes, sign in again and restart. You can request a single-use recovery code after app PIN/device confirmation and any required MFA step-up. Store that code privately; it is displayed once and cleared when you leave Security. Do not share the authenticator secret or recovery code.

### Change Android app permissions

Open **Settings → Privacy settings → Open Android permission settings**. Android opens TraceBack's system app-details page; select **Permissions** there. Returning to TraceBack does not imply a permission was granted. Check **Settings → App lock and account security** or the location screen to see the current permission/service state. Device authentication prompts are launched only from an active Android activity; if that activity is unavailable, the app reports an error instead of force-casting the context.

## Feature availability

| Feature | Current Android behavior |
| --- | --- |
| Phone/email registration | Email/password account creation is connected when the API is reachable. Phone remains unverified in that flow. |
| Development OTP | Available only with an explicitly configured development backend. Not production delivery. |
| Google Sign-In | Unavailable; provider/linking integration is missing. |
| Device list and Passport | Connected to account-owned API endpoints; Passport loads on entry and supports manual refresh. Needs a valid session, selected owned device, and reachable backend. |
| IMEI | Manual registration/checksum path only; no automatic IMEI access or legal ownership claim. |
| Home local location | Permission-aware, visible, best-effort foreground capture; memory-only, no backend upload. |
| Cloud location and history | Conditional on verified enrollment, consent, owner authorization, permissions, network and server acceptance. |
| Location alerts/geofences | Not implemented as active alert delivery. |
| Lost Mode | Owner request can be stored; phone acknowledgement/action is not guaranteed. |
| Remote ring/FCM push | Not connected in this Android client. |
| BLE community finding | Disabled research capability; no working detection/relay is claimed. |
| Battery Guardian | Optional local WorkManager reminder on this Android phone, with a selectable threshold and at most one alert per low-battery episode. Android may delay or skip checks; no final location report is guaranteed. A separate threshold may be saved for the selected cloud device. |
| Separation Guard/Travel Guard | Preferences can be saved; continuous detection and alerting are not active. |
| Emergency Rescue/Trusted Contacts | Backend-backed, time-limited sharing when configured; no emergency-service dispatch. |
| Ownership transfer | Android seller/buyer forms, MFA step-up, Android Keystore possession signature, cancellation and redacted receipt are implemented. Verified phones, MFA, current ownership, active seller installation, backend connectivity, and buyer re-enrollment are required. Manual invitation/proof sharing only; no QR scanner. Physical API transaction is not yet verified. |
| Used-phone check | Unknown status; no consumer-safe verification endpoint is connected. The app cannot declare a device free of ownership disputes or theft reports. |
| Factory reset recovery | Historical account/device records and official workflow guidance only. No tracking after app deletion/reset/power-off. |
| Sign out | Stops active location collection, purges this app's queued locations, attempts server session revocation, then clears local session. If the server is unreachable, revocation cannot be confirmed. |
| Authenticator MFA / recovery code | TOTP enrollment, confirmation, and one-time recovery-code issuance use backend endpoints with fresh-auth and replay checks. Account security status is read independently of device enrollment when the backend exposes `/api/v1/auth/security-status`; older servers fall back to device health or show the status as unavailable. The Oracle host returned HTTP 404 for this new route during this audit, so its backend must be updated before account-level status is available there. |

## Current verification evidence

- Android local JVM tests are run with `gradlew.bat -p apps/android --no-daemon testDebugUnitTest`.
- A Settings route inventory test verifies every Settings destination resolves to a registered navigation route. On 2026-12-06, the installed debug build opened Settings and the Security, Notifications, and used-phone destinations on CPH2691 / Android 17. This smoke test verifies navigation only; it does not make unavailable backend services available or prove every action works end to end.
- Backend tests that require PostgreSQL, Redis or a running API cannot pass until those services are available. Never point test flows at the Oracle staging account to create synthetic accounts or location records.
- A local API integration test expects `http://127.0.0.1:8000`; it must only run against an isolated development database.
- BLE reliability, cloud location upload, phone-verification linking, device registration against the owner's deployment, production OTP delivery and physical end-to-end recovery remain unverified or blocked.

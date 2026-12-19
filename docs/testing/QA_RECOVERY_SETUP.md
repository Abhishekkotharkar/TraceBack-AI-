# Local QA enrollment and recovery test

The backend test `test_local_qa_verified_account_can_enroll_but_unverified_account_cannot` creates a disposable QA owner through the normal registration route, then inserts a verified phone credential directly in the database. This models an already approved QA account without weakening registration or exposing a verification endpoint. `require_isolated_qa_database` requires both `TRACEBACK_ENVIRONMENT=development` and database name `traceback_test`; staging, production and any differently named database are rejected. The runner uses a fresh PostgreSQL/PostGIS and Redis stack with tmpfs and destroys it after the run.

### Local phone and web account lifetime

The interactive loopback stack also keeps PostgreSQL data in tmpfs. Recreating its database container removes its QA accounts, enrolled devices, consent records and location reports, even if the QA secret file remains. The phone can retain an encrypted token for the removed account; the current QA build detects the server's invalid refresh response, clears that stale session and returns to sign-in. To repeat a phone/web check, create or use an account in the currently running local QA database, sign in to both clients with that same account, verify the phone, enroll it and explicitly record location consent. Do not use a live account password as a substitute for local account creation. Location reflection remains unverified until the synthetic report is accepted and then read from the same owner session in the web portal.

Run from the repository root with Docker Desktop:

```powershell
python scripts/test_backend.py
```

The test proves the QA account can create an enrollment record and ordinary unverified registration receives HTTP 403. The full backend suite passed 48 tests; existing tests separately exercise key proof, consent-gated location upload, location read ownership and cross-account denial. This does not test an Android handset or a second signed-in session in the web UI.

## Physical two-phone verification

1. Start the local API and database using the repository development Compose configuration. Never point the QA fixture at Oracle staging or production.
2. Build/install the debug APK on the owner phone and sign in with an approved local test account. Verify phone ownership through the development OTP flow, then register the phone. Complete the installation key proof.
3. Grant location permission in Android. In Recover, record location consent for the selected device. Request a one-shot location or enable the authorized cloud session. Confirm the API accepts a report and the queue returns to zero; the map should show the server report timestamp and accuracy.
4. Sign in as the same owner on the second phone or authenticated web recovery session. Select the registered device and refresh. Confirm it shows “Last synced” or “Last seen” with the report observation time and accuracy. A point visible only on the owner phone must appear as “Not synced” and must not appear as remote location.
5. Sign in as a separate account and request the same device/location endpoint. Expect a non-enumerating denial (404); verify no coordinates appear in that account's UI.
6. Revoke location consent on the owner phone, queue an offline report, reconnect and confirm revoked queued data is not uploaded.

For USB debugging, use the installed Android SDK path if `adb` is not on PATH:

```powershell
& "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" devices -l
& "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" reverse tcp:8001 tcp:8001
```

The local debug app may use a different configured API port; match the port in its development API base URL. Do not install the debug HTTP build as a production app. No physical-device or second-session result is claimed until the steps above are actually run.

The Recover “Find my phone” button is a one-shot capture/upload on the currently running phone. It cannot wake an offline missing handset. Lost Mode remains a server-side request without device acknowledgement transport; Ring is unavailable. Bluetooth finding remains opt-in research and disabled.

## Single local recovery portal

**Portal update (2026-12-11):** owners and administrators now use the same TraceBack sign-in screen. The server-verified account role routes administrators to the protected same-origin `/admin` page; sensitive account counts still require fresh MFA. There is no QA badge or second QA website. Production middleware returns 404 for `/qa-location` and `/api/qa/*`; local QA access still requires `TRACEBACK_QA_API_URL` to be exactly loopback HTTP port 8102. The web recovery view is map-first with a compact selected-device panel; it displays only server-authorized reports, their observed time, accuracy and Last seen/Not synced state. Android Home labels its map as this phone’s on-device position and separates that from registered account devices. No production deployment or physical UI check is recorded by this change.

The existing website provides one entry point at `/`: owner sign-in, local QA account registration, help-a-friend owner sign-in, and found-phone guidance. `/location` is the single owner recovery page; `/qa-location` is a legacy alias that redirects only in development and returns 404 in production. The owner page shows server-saved reports only, uses the API freshness flag for `Recent report`/`Last seen`, and says `Not synced` if the server has no report. It never shows phone-local or sample coordinates. MapLibre loads external tiles only after the user accepts the provider disclosure; tile indices reveal the viewed area, without sending account or device IDs.

Email/password sign-in and registration use the ordinary FastAPI endpoints through isolated `/api/qa/*` server routes. Those routes are enabled only in Next development mode and only when the API target is loopback port 8102. QA access/refresh cookies are HttpOnly and distinct from the regular OTP web session. Local registration creates an unverified account; device enrollment remains blocked until the account meets the existing server phone-verification rule. Guest mode means the phone owner signs in on a borrowed browser; the refresh session expires after 30 minutes. An anonymous helper cannot list devices or read locations. The `I found a phone` page gives safe handoff guidance only; public QR/contact relay is not implemented in the backend.

Run the website from a second PowerShell window while the isolated QA API is running:

```powershell
cd apps/web
$env:TRACEBACK_QA_API_URL = "http://localhost:8102/"
npm run dev -- --hostname 127.0.0.1 --port 3001
```

Open `http://127.0.0.1:3001/` for the portal, use **Find my phone**, and sign in with the same QA owner email/password used in the QA app. Registration and phone OTP options are also available; OTP delivery depends on the configured provider. The QA web session is separate from ordinary app sessions. Select the enrolled phone at `/location`, then refresh after the phone uploads a consented report. A successful page load or account sign-in does not prove phone enrollment or location sync; verify that a real authorized report appears.


## RIE Phase 2 manual browser check

Automated evidence: the disposable suite now passes 49 tests, including verified fixture enrollment, key proof, signed synthetic upload and an independent second owner login. Browser/BFF tests use synthetic fixtures. This is not physical handset evidence.

With the existing isolated QA API running on loopback port 8102 and the QA handset pointing to that same API, run the website on loopback:

```powershell
cd apps/web
$env:TRACEBACK_API_URL = "http://127.0.0.1:8102/"
$env:TRACEBACK_QA_API_URL = "http://127.0.0.1:8102/"
npm run dev -- --hostname 127.0.0.1 --port 3001
```

1. Use the existing approved QA owner on the handset; complete enrollment and consent using its ordinary flow. Do not clear the handset or switch its account without permission.
2. Open `http://127.0.0.1:3001/location` in a separate laptop browser session. The local QA email/password flow uses QA cookies; the existing Phone OTP flow uses normal cookies and `/api/locations`. Use the same account in either case, not a newly registered unrelated account. Production requires a configured real OTP provider.
3. Select the enrolled phone, upload a consented report and press Refresh. Compare actual capture/receipt timestamps and accuracy on both sessions. Only server-saved reports may appear; battery and network show their own observation time.
4. Disconnect the handset's actual API connection. If USB reverse is active, Wi-Fi/mobile-data disablement alone is insufficient: remove its port reverse with `adb reverse --remove tcp:8102` (substitute the actual configured QA port). Wait past the API freshness threshold and refresh: the old report must say Last seen, with current connection unknown. Restore the same reverse mapping afterwards.
5. Withdraw server location consent on the enrolled handset. Refresh the browser: expect access paused with no map or coordinates. Reconnect and confirm uploads are rejected. An offline OS permission toggle cannot be known by the server until reported.
6. In a separate browser/API session as a different QA account, verify the device is absent and direct location requests return 404 with no location fields. Never use device ID, IMEI or phone number alone as authority.

The browser checks every two visible minutes, on manual refresh and on returning/reconnecting. No instant push-based revocation or uninterrupted live tracking is claimed. Physical results remain NOT RUN for this RIE change.

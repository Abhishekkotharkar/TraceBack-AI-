# Local QA enrollment and recovery test

The backend test `test_local_qa_verified_account_can_enroll_but_unverified_account_cannot` creates a disposable QA owner through the normal registration route, then inserts a verified phone credential directly in the database. This models an already approved QA account without weakening registration or exposing a verification endpoint. `require_isolated_qa_database` requires both `TRACEBACK_ENVIRONMENT=development` and database name `traceback_test`; staging, production and any differently named database are rejected. The runner uses a fresh PostgreSQL/PostGIS and Redis stack with tmpfs and destroys it after the run.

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

The existing website provides one entry point at `/`: owner sign-in, local QA account registration, help-a-friend guest sign-in, and found-phone guidance. `/location` is the single owner recovery page; the old `/qa-location` URL redirects there. The owner page shows server-saved reports only, uses the API freshness flag for `Recent report`/`Last seen`, and says `Not synced` if the server has no report. It never shows phone-local or sample coordinates. Opening its OpenStreetMap link sends the selected coordinates to OpenStreetMap.

Email/password sign-in and registration use the ordinary FastAPI endpoints through isolated `/api/qa/*` server routes. Those routes are enabled only in Next development mode and only when the API target is loopback port 8102. QA access/refresh cookies are HttpOnly and distinct from the regular OTP web session. Local registration creates an unverified account; device enrollment remains blocked until the account meets the existing server phone-verification rule. Guest mode means the phone owner signs in on a borrowed browser; the refresh session expires after 30 minutes. An anonymous helper cannot list devices or read locations. The `I found a phone` page gives safe handoff guidance only; public QR/contact relay is not implemented in the backend.

Run the website from a second PowerShell window while the isolated QA API is running:

```powershell
cd apps/web
$env:TRACEBACK_QA_API_URL = "http://localhost:8102/"
npm run dev -- --hostname 127.0.0.1 --port 3001
```

Open `http://127.0.0.1:3001/` for the portal, use **Find my phone**, and sign in with the same QA owner email/password used in the QA app. Registration and phone OTP options are also available; OTP delivery depends on the configured provider. The QA web session is separate from ordinary app sessions. Select the enrolled phone at `/location`, then refresh after the phone uploads a consented report. A successful page load or account sign-in does not prove phone enrollment or location sync; verify that a real authorized report appears.

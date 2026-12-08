# iOS test plan and execution record

Swift XCTest unit and XCUITest source accompany the Phase 06 app. No iOS unit or UI suite, simulator run, signed-device run, or Xcode build has executed on this Windows workspace. Static source and documentation checks are not a substitute for Apple-platform compilation or runtime evidence.

## Reproducible macOS procedure

Follow the exact XcodeGen, Xcode build and `xcodebuild test` commands in [iOS setup](../../apps/ios/README.md#build-and-test). Select an installed simulator by UDID rather than assuming a particular model/runtime. Use target `TraceBackTests` for unit tests and `TraceBackUITests` for UI tests under the shared `TraceBack` scheme. Retain `.xcresult` output and record Xcode version, macOS version, runtime, source revision, device/settings, command and outcome.

## Unit and UI acceptance

| Area | Evidence needed |
| --- | --- |
| API contract | Encode OTP/recovery/enrollment/proof bodies correctly; reject malformed responses and server errors; refresh expiry cannot create an authenticated UI |
| Session lifecycle | Logout clears local tokens and observation state; server logout failure is accurately reported; account switch cannot retain another owner's data |
| Identity | Missing key fails closed; challenge signatures verify; separate installation keys differ; key deletion cannot be hidden by regeneration |
| Permission/location policy | Denied/restricted state is usable; approximate precision is labeled; invalid accuracy/coordinates/times are rejected; no capture without eligibility |
| UI entry and recovery | Onboarding reaches phone OTP; validation/error copy is accessible; account recovery uses a prior recovery factor and never just hardware metadata |
| Unavailable recovery actions | Lost Mode, contacts, transfers, cases and provider login never claim success when a backend route/configuration is absent |

## Device-only validation

Exercise allow-once, approximate/precise, authorization changes in Settings, notifications denied, low-power mode, background/suspension/force-quit, network changes, reinstall and backup restore. A fresh install must not silently reuse old owner authority. Confirm no location update continues after consent withdrawal or logout. Signed-device APNs tests must distinguish authorization, Apple token registration, server token enrollment, provider acceptance and actual delivery; the last three currently lack server implementation.

BLE capability display is not offline-finding evidence. No scan/advertise or background finding claim is accepted without separate physical-device protocol/anti-stalking work. Check VoiceOver, Dynamic Type and real rendered contrast on all critical flows. See [compatibility](../mobile/DEVICE_COMPATIBILITY.md) and [acceptance matrix](ACCEPTANCE_CRITERIA.md).

## Source inventory on 2026-12-01

The app includes 8 XCTest unit cases and 3 XCUITest cases. Unit source covers input/API configuration, passport evidence, session refresh, Keychain replacement and installation signatures, and location validation. UI source covers onboarding, invalid phone input and recovery-code validation. All remain unexecuted until the macOS procedure above runs. The XcodeGen YAML, plist/entitlement syntax and target source paths were checked on Windows; this does not validate Swift compilation.

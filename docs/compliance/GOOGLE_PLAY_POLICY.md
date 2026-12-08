# Google Play policy review

**Engineering review refreshed: 2026-12-02. Not Google approval or legal advice.**

Background location must serve a justified core function and is subject to disclosure and review. Plan a clear in-app explanation, permission declaration evidence, accurate store listing, and a demonstration of the actual feature. Approval is not guaranteed.

Source checked 2026-11-30: [Google Play background location guidance](https://support.google.com/googleplay/android-developer/answer/9799150).

Google Play's current [account deletion requirement](https://support.google.com/googleplay/android-developer/answer/13327111?hl=en) requires an in-app deletion path and an external web resource for requests when an app allows account creation; developers must also answer the Data safety deletion questions. TraceBack does not yet have verified account deletion and is therefore not ready for submission. Before each release, verify current target-SDK requirements, foreground-service declarations, Data safety form, actual SDK data collection, and any applicable identity/billing policies. Exact target versions are deliberately not frozen in this document.

Reviewers must see the real permission-denied and background states. Do not misuse accessibility, device administration, or hidden services to evade platform constraints.

See [Android architecture](../mobile/ANDROID_ARCHITECTURE.md), [permission model](../mobile/DEVICE_PERMISSIONS.md), and TB-041 in [requirements](../../REQUIREMENTS.md).

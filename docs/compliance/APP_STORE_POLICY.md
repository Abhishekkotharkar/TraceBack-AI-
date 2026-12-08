# App Store policy review

**Engineering review refreshed: 2026-12-02. Not Apple approval or legal advice.**

Use background modes only for their legitimate purpose, explain location use, and make privacy behavior match the app. Review account deletion and equivalent-login obligations before enabling optional Google Sign-In. Do not assume notification delivery permits arbitrary background ringing.

The Emergency Rescue concept needs particular naming and scope review so it is not represented as an emergency-service location system. Source checked 2026-11-30: [Apple App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/).

Apple's [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/) require account deletion initiation in-app for apps that support account creation and accurate, accessible privacy disclosures. The [App Privacy details](https://developer.apple.com/app-store/app-privacy-details/) must match actual collection and sharing. TraceBack's account deletion workflow is not implemented and this blocks submission. Before submission, verify entitlements, privacy declarations/manifests, SDK behavior, reviewer access, and current policy. Maintain a capability matrix with physical-device evidence. Do not claim access to Apple's finding network merely because Core Bluetooth is available.

See [iOS architecture](../mobile/IOS_ARCHITECTURE.md), [Emergency Rescue](../recovery/EMERGENCY_RESCUE.md), and TB-041 in [requirements](../../REQUIREMENTS.md).

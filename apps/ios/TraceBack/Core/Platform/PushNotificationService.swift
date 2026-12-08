import Combine
import Foundation
import UIKit
import UserNotifications

/// APNs registration is an OS capability; it is not proof of backend delivery.
/// No raw device token is displayed, logged or sent to an unimplemented endpoint.
@MainActor
final class PushNotificationService: ObservableObject {
    static let shared = PushNotificationService()

    @Published private(set) var authorizationText = "Not requested"
    @Published private(set) var registrationText = "Push delivery is not configured."
    @Published private(set) var tokenAvailable = false
    @Published private(set) var errorMessage: String?
    private var deviceToken: Data?
    private let center = UNUserNotificationCenter.current()

    private init() {}

    private var pushEnabled: Bool {
        let value = Bundle.main.object(forInfoDictionaryKey: "TraceBackPushEnabled")
        if let flag = value as? Bool { return flag }
        if let text = value as? String { return (text as NSString).boolValue }
        return false
    }

    func refreshAuthorization() async {
        let settings = await center.notificationSettings()
        switch settings.authorizationStatus {
        case .notDetermined: authorizationText = "Not requested"
        case .denied: authorizationText = "Denied; device records remain available"
        case .authorized: authorizationText = "Notifications allowed"
        case .provisional: authorizationText = "Quiet notifications allowed"
        case .ephemeral: authorizationText = "Temporary notifications allowed"
        @unknown default: authorizationText = "Unknown authorization"
        }
    }

    func requestPermissionAndRegister() async {
        errorMessage = nil
        do {
            let allowed = try await center.requestAuthorization(options: [.alert, .badge, .sound])
            await refreshAuthorization()
            guard allowed else {
                registrationText = "Notifications are off. You can enable them in Settings."
                return
            }
            guard pushEnabled else {
                registrationText = "Permission granted. APNs signing and server delivery are not configured for this build."
                return
            }
            registrationText = "Requesting an APNs token; server delivery remains unavailable."
            UIApplication.shared.registerForRemoteNotifications()
        } catch {
            errorMessage = "Notification permission could not be requested. Try again in Settings."
            registrationText = "Notification registration did not complete."
        }
    }

    func clearToken() {
        UIApplication.shared.unregisterForRemoteNotifications()
        deviceToken = nil
        tokenAvailable = false
        registrationText = "Remote notification registration cleared on this device."
    }

    func didRegister(deviceToken: Data) {
        guard pushEnabled else { return }
        self.deviceToken = deviceToken
        tokenAvailable = !deviceToken.isEmpty
        registrationText = tokenAvailable
            ? "APNs token received. The backend has no push-token registration or delivery endpoint."
            : "APNs returned no usable device token."
    }

    func didFailRegistration() {
        deviceToken = nil
        tokenAvailable = false
        registrationText = "APNs registration failed. Check signing, connectivity and device capability."
    }
}

/// SwiftUI installs this delegate with @UIApplicationDelegateAdaptor.
/// Push payloads never authorize commands, location access or account changes.
@MainActor
final class TraceBackAppDelegate: NSObject, UIApplicationDelegate {
    func application(_ application: UIApplication,
                     didRegisterForRemoteNotificationsWithDeviceToken deviceToken: Data) {
        PushNotificationService.shared.didRegister(deviceToken: deviceToken)
    }

    func application(_ application: UIApplication,
                     didFailToRegisterForRemoteNotificationsWithError error: Error) {
        PushNotificationService.shared.didFailRegistration()
    }

    func application(_ application: UIApplication,
                     didReceiveRemoteNotification userInfo: [AnyHashable: Any],
                     fetchCompletionHandler completionHandler: @escaping (UIBackgroundFetchResult) -> Void) {
        // There is no authenticated server reconciliation endpoint yet. Never act on
        // unverified payload instructions, or start sensors from a silent push.
        completionHandler(.noData)
    }
}

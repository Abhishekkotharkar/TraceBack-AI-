import SwiftUI
import UIKit

struct PermissionsView: View {
    @ObservedObject var store: AppStore
    @ObservedObject var location: LocationService
    @ObservedObject var bluetooth: BluetoothService
    @ObservedObject var notifications: PushNotificationService
    @Environment(\.openURL) private var openURL

    var body: some View {
        TraceBackPage(title: "Your permissions", subtitle: "Choose what to allow. Device registration and your passport remain usable without location.") {
            TraceBackPanel {
                Label("Location while using the app", systemImage: "location").font(.headline)
                Text("Take a location observation only when you request one. Location purpose consent is separate from the iOS permission.")
                TraceBackValueRow(title: "iOS permission", value: location.authorizationText)
                Button("Choose location permission") { location.requestPermission() }.frame(minHeight: 44)
            }
            TraceBackPanel {
                Label("Notifications", systemImage: "bell").font(.headline)
                Text("Allow visible notifications. Recovery alerts still require a connected notification service, which is unavailable in this build.")
                TraceBackValueRow(title: "iOS permission", value: notifications.authorizationText)
                Button("Choose notification permission") { Task { await notifications.requestPermissionAndRegister() } }.frame(minHeight: 44)
            }
            TraceBackPanel {
                Label("Bluetooth readiness", systemImage: "antenna.radiowaves.left.and.right").font(.headline)
                Text("Check Bluetooth permission and availability. Nearby recovery is not active: this app does not scan for or broadcast recovery identifiers.")
                TraceBackValueRow(title: "Permission", value: bluetooth.authorizationText)
                TraceBackValueRow(title: "Radio state", value: bluetooth.stateText)
                Button("Check Bluetooth availability") { bluetooth.requestAccessAndInspect() }.frame(minHeight: 44)
            }
            Button("Open iPhone Settings") {
                if let url = URL(string: UIApplication.openSettingsURLString) { openURL(url) }
            }.frame(minHeight: 44)
            TraceBackNavigationRow(route: .privacy)
            if let error = location.errorMessage { TraceBackStatus(title: "Location update", detail: error, attention: true) }
            StoreMessage(store: store)
        }
        .onAppear { location.refreshAuthorization() }
    }
}

struct PrivacyView: View {
    @ObservedObject var store: AppStore
    @ObservedObject var location: LocationService
    var body: some View {
        TraceBackPage(title: "Privacy settings", subtitle: "Your consent controls collection separately from iOS permissions.") {
            TraceBackPanel {
                Label("Location purpose", systemImage: "hand.raised").font(.headline)
                Text("Permit a foreground location observation for the iPhone registered to this installation. The current build keeps it in memory and does not upload location or create a history.")
                TraceBackValueRow(title: "Product consent", value: store.locationConsent ? "Recorded for this installation" : "Not granted in this session")
                TraceBackValueRow(title: "iOS permission", value: location.authorizationText)
                TraceBackPrimaryButton(title: "Record location consent", busy: store.busy, disabled: store.locationConsent) {
                    Task { await store.setLocationConsent(true) }
                }
                Button("Withdraw consent and clear observation", role: .destructive) {
                    Task { await store.setLocationConsent(false) }
                }.frame(minHeight: 44).disabled(store.busy)
            }
            TraceBackStatus(title: "Your data stays scoped", detail: "Your account can request only its authorized device records. This app does not read IMEI, use hidden tracking, or restrict a later owner's phone.", symbol: "lock.shield")
            TraceBackNavigationRow(route: .permissions)
            StoreMessage(store: store)
        }
    }
}

struct LocationDashboardView: View {
    @ObservedObject var store: AppStore
    @ObservedObject var location: LocationService
    var body: some View {
        TraceBackPage(title: "Location dashboard", subtitle: "A location observation from this iPhone, only when you request it.") {
            TraceBackStatus(title: "Local observation only", detail: "Remote location and map history are unavailable. An observation here is not evidence that a lost phone is currently reporting. iOS may deny or delay a request.", symbol: "location", attention: true)
            TraceBackPanel {
                TraceBackValueRow(title: "Selected device", value: store.selectedDevice?.label ?? "No device selected")
                TraceBackValueRow(title: "Permission", value: location.authorizationText)
                TraceBackValueRow(title: "Precision", value: location.accuracyText)
                TraceBackValueRow(title: "Location consent", value: store.locationConsent ? "Recorded" : "Required")
                TraceBackPrimaryButton(title: "Request this iPhone's location", busy: location.isRequesting) { store.captureLocation() }
                TraceBackNavigationRow(route: .privacy)
                TraceBackNavigationRow(route: .permissions)
            }
            if let observation = location.latest { LocationEvidenceCard(observation: observation) }
            if let error = location.errorMessage { TraceBackStatus(title: "Location unavailable", detail: error, attention: true) }
            Button("Clear local observation", role: .destructive) { location.stopAndClear() }.frame(minHeight: 44)
            TraceBackNavigationRow(route: .locationHistory)
            StoreMessage(store: store)
        }
    }
}

struct LocationEvidenceCard: View {
    let observation: LocationObservation
    var body: some View {
        TraceBackPanel {
            Label("Local location evidence", systemImage: "location.circle").font(.headline)
            TraceBackValueRow(title: "Latitude", value: String(format: "%.5f", observation.latitude))
            TraceBackValueRow(title: "Longitude", value: String(format: "%.5f", observation.longitude))
            TraceBackValueRow(title: "Horizontal accuracy", value: String(format: "%.0f metres", observation.accuracyMeters))
            TraceBackValueRow(title: "Observed", value: observation.observedAt.formatted(date: .abbreviated, time: .standard))
            TraceBackValueRow(title: "Precision", value: observation.isApproximate ? "Approximate" : "Precise permission; measured accuracy shown above")
            TraceBackValueRow(title: "Source", value: "Core Location on this iPhone")
            TraceBackValueRow(title: "Server receipt", value: "Not uploaded")
        }
        .privacySensitive()
        .accessibilityIdentifier("location.evidence")
    }
}

struct LocationHistoryView: View {
    @ObservedObject var location: LocationService
    var body: some View {
        TraceBackPage(title: "Location history", subtitle: "Understand what has been retained and shared.") {
            TraceBackStatus(title: "History unavailable", detail: "This build has no remote location history service. It does not store a location trail. Only the most recent foreground observation is kept temporarily in memory and is cleared when the app backgrounds.", symbol: "clock.arrow.circlepath", attention: true)
            if let observation = location.latest { LocationEvidenceCard(observation: observation) }
            TraceBackNavigationRow(route: .location)
        }
    }
}

struct NotificationsView: View {
    @ObservedObject var notifications: PushNotificationService
    var body: some View {
        TraceBackPage(title: "Notifications", subtitle: "Permission and delivery readiness, without assuming an action happened.") {
            TraceBackPanel {
                TraceBackValueRow(title: "iOS permission", value: notifications.authorizationText)
                TraceBackValueRow(title: "Push registration", value: notifications.registrationText)
                TraceBackPrimaryButton(title: "Allow notifications") { Task { await notifications.requestPermissionAndRegister() } }
            }
            TraceBackStatus(title: "Recovery notifications unavailable", detail: "The recovery notification service is not connected. Device registration with Apple does not mean an alert was sent or a remote action was executed.", symbol: "bell", attention: true)
            if let error = notifications.errorMessage { TraceBackStatus(title: "Notification update", detail: error, attention: true) }
        }
        .task { await notifications.refreshAuthorization() }
    }
}

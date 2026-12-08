import SwiftUI

struct TraceBackRootView: View {
    @ObservedObject var store: AppStore

    var body: some View {
        Group {
            if store.session == nil {
                AuthenticationFlow(store: store)
            } else {
                OwnerTabs(store: store)
            }
        }
        .tint(TraceBackColors.blue)
        .task {
            await store.notifications.refreshAuthorization()
        }
    }
}

private struct AuthenticationFlow: View {
    @ObservedObject var store: AppStore
    @State private var path: [IOSRoute] = []

    var body: some View {
        NavigationStack(path: $path) {
            TraceBackPage(title: "Your phone. Your peace of mind.", subtitle: "Prepare for recovery with control over every permission.") {
                Image(systemName: "checkmark.shield.fill")
                    .font(.system(size: 64, weight: .light))
                    .foregroundStyle(TraceBackColors.blue)
                    .accessibilityHidden(true)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 20)
                TraceBackPanel {
                    Label("Keep a Device Passport", systemImage: "checkmark.shield")
                    Label("Choose what to share", systemImage: "hand.raised")
                    Label("See honest recovery status", systemImage: "location")
                    Text("Recovery depends on permission, connectivity and iOS availability. A deleted app cannot report location after a factory reset.")
                        .font(.subheadline).foregroundStyle(TraceBackColors.muted)
                }
                TraceBackPrimaryButton(title: "Get started", identifier: "onboarding.continue") { path.append(.login) }
                NavigationLink("Explore recovery limits", value: IOSRoute.resetRecovery)
                    .frame(minHeight: 44)
                StoreMessage(store: store)
            }
            .toolbar { ToolbarItem(placement: .principal) { Text("TraceBack AI").font(.headline) } }
            .navigationDestination(for: IOSRoute.self) { route in
                if route == .login {
                    PhoneLoginView(store: store) { path.append(.otp) }
                } else {
                    IOSDestination(route: route, store: store)
                }
            }
        }
    }
}

private struct OwnerTabs: View {
    @ObservedObject var store: AppStore
    var body: some View {
        TabView {
            NavigationStack {
                DevicesView(store: store)
                    .navigationDestination(for: IOSRoute.self) { IOSDestination(route: $0, store: store) }
            }
            .tabItem { Label("Devices", systemImage: "iphone") }
            NavigationStack {
                RecoveryDashboard(store: store)
                    .navigationDestination(for: IOSRoute.self) { IOSDestination(route: $0, store: store) }
            }
            .tabItem { Label("Recovery", systemImage: "location") }
            NavigationStack {
                AccountView(store: store)
                    .navigationDestination(for: IOSRoute.self) { IOSDestination(route: $0, store: store) }
            }
            .tabItem { Label("Account", systemImage: "person.crop.circle") }
        }
    }
}

struct IOSDestination: View {
    let route: IOSRoute
    @ObservedObject var store: AppStore
    @ViewBuilder var body: some View {
        switch route {
        case .login:
            PhoneLoginDestination(store: store)
        case .otp:
            OTPView(store: store)
        case .registration:
            RegistrationView(store: store)
        case .providers:
            ProviderOptionsView()
        case .accountRecovery:
            AccountRecoveryView(store: store)
        case .permissions:
            PermissionsView(store: store, location: store.location, bluetooth: store.bluetooth, notifications: store.notifications)
        case .addDevice:
            DeviceEnrollmentView(store: store)
        case .deviceDetails:
            DeviceDetailsView(store: store)
        case .passport:
            PassportView(store: store)
        case .location:
            LocationDashboardView(store: store, location: store.location)
        case .locationHistory:
            LocationHistoryView(location: store.location)
        case .notifications:
            NotificationsView(notifications: store.notifications)
        case .privacy:
            PrivacyView(store: store, location: store.location)
        case .security:
            SecurityView(store: store)
        case .backupCode:
            BackupRecoveryCodeView(store: store)
        case .emergency, .contacts, .lostMode, .batteryGuardian, .separationGuard, .travelGuard, .protectionHealth:
            Phase12FeatureView(route: route, store: store)
        default:
            RecoveryCapabilityView(route: route, store: store)
        }
    }
}

private struct PhoneLoginDestination: View {
    @ObservedObject var store: AppStore
    @State private var showOTP = false
    var body: some View {
        PhoneLoginView(store: store) { showOTP = true }
            .navigationDestination(isPresented: $showOTP) { OTPView(store: store) }
    }
}

private struct RecoveryDashboard: View {
    @ObservedObject var store: AppStore
    var body: some View {
        TraceBackPage(title: "Recovery", subtitle: "Understand the next step and the information available to you.") {
            TraceBackStatus(title: "Recovery services are limited", detail: "Device registration and your passport are available. Remote Lost Mode, recovery cases, contact sharing and ownership transfer are not yet connected in this build.", attention: true)
            TraceBackPanel {
                ForEach([IOSRoute.location, .locationHistory, .lostMode, .cases, .emergency, .contacts, .batteryGuardian, .separationGuard, .travelGuard, .protectionHealth, .offlineRecovery, .resetRecovery], id: \.self) {
                    TraceBackNavigationRow(route: $0)
                }
            }
            StoreMessage(store: store)
        }
        .navigationTitle("TraceBack AI")
    }
}

private struct AccountView: View {
    @ObservedObject var store: AppStore
    var body: some View {
        TraceBackPage(title: "Your account", subtitle: "Security, recovery and permissions in one place.") {
            TraceBackStatus(title: "Signed in", detail: "Your session is stored in this iPhone's Keychain. You do not need to memorize account or device IDs.", symbol: "person.crop.circle.badge.checkmark")
            TraceBackPanel {
                ForEach([IOSRoute.registration, .permissions, .notifications, .contacts, .privacy, .security, .help], id: \.self) {
                    TraceBackNavigationRow(route: $0)
                }
            }
            StoreMessage(store: store)
        }
        .navigationTitle("TraceBack AI")
    }
}

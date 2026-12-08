import SwiftUI
import LocalAuthentication
import UIKit

struct Phase12FeatureView: View {
    let route: IOSRoute
    @ObservedObject var store: AppStore
    @State private var localBatteryPercent: Int?

    var body: some View {
        TraceBackPage(title: route.title, subtitle: subtitle) {
            switch route {
            case .contacts:
                contactContent
            case .emergency:
                emergencyContent
            case .lostMode:
                TraceBackPanel {
                    Text("Lost Mode records an owner request. It cannot lock iOS or guarantee that an offline device will receive it.")
                    if store.protectionHealth?.mfaEnabled == true { SecureField("Current six-digit MFA code", text: $store.mfaCode).keyboardType(.numberPad).textContentType(.oneTimeCode).privacySensitive().textFieldStyle(.roundedBorder) }
                    Button("Confirm and request Lost Mode") { confirmSensitive("Request Lost Mode") { await store.requestLostMode() } }
                        .frame(minHeight: 48).disabled(store.busy)
                }
            case .batteryGuardian:
                batteryContent
            case .separationGuard:
                TraceBackPanel {
                    Toggle("Enable separation alert preference", isOn: $store.separationGuardEnabled)
                    Button("Save preference") { Task { await store.updateGuardPreferences() } }.frame(minHeight: 44)
                    Text("BLE background discovery remains disabled until supported-device measurements and anti-stalking review pass.")
                    Text("Safe-zone geometry remains on this iPhone. Local geofence setup is not available in this build.")
                }
            case .travelGuard:
                TraceBackPanel {
                    Toggle("Travel Guard", isOn: $store.travelGuardEnabled)
                    Button("Save travel preference") { Task { await store.updateGuardPreferences() } }.frame(minHeight: 44)
                    Text("This is a user-controlled preference. Automatic travel detection and uninterrupted background alerts are not active.")
                }
            case .protectionHealth:
                healthContent
            default:
                EmptyView()
            }
            StoreMessage(store: store)
        }
        .task { await store.loadPhase12() }
        .onAppear { refreshBattery() }
        .onDisappear { if route == .batteryGuardian { UIDevice.current.isBatteryMonitoringEnabled = false } }
    }

    private var contactContent: some View {
        Group {
            TraceBackPanel {
                TextField("TraceBack user UUID", text: $store.contactUserID).textInputAutocapitalization(.never).autocorrectionDisabled().textFieldStyle(.roundedBorder)
                if store.protectionHealth?.mfaEnabled == true { SecureField("Current six-digit MFA code", text: $store.mfaCode).keyboardType(.numberPad).textContentType(.oneTimeCode).privacySensitive().textFieldStyle(.roundedBorder) }
                SecureField("App PIN confirmation", text: $store.appPIN).keyboardType(.numberPad).textContentType(.oneTimeCode).privacySensitive().textFieldStyle(.roundedBorder)
                Button("Invite rescue contact") { confirmSensitive("Invite trusted rescue contact") { await store.inviteContact() } }.frame(minHeight: 44).disabled(store.busy)
                Text("The recipient must sign in and accept. The address book is not accessed.").font(.footnote)
            }
            ForEach(store.trustedContacts) { contact in
                TraceBackPanel {
                    TraceBackValueRow(title: "Grant ID", value: contact.contactID)
                    TraceBackValueRow(title: "Status", value: contact.status)
                    TraceBackValueRow(title: "Scope", value: contact.scope)
                    TraceBackValueRow(title: "Expires", value: contact.expiresAt ?? "Unknown")
                    SecureField("App PIN to manage grant", text: $store.appPIN).keyboardType(.numberPad).textContentType(.oneTimeCode).privacySensitive().textFieldStyle(.roundedBorder)
                    Button("Revoke contact and its shares", role: .destructive) { confirmSensitive("Revoke trusted contact") { await store.revokeContact(contactID:contact.contactID) } }.frame(minHeight: 44)
                }
            }
            TraceBackPanel {
                TextField("Invitation ID to accept", text: $store.contactInvitationID).textInputAutocapitalization(.never).autocorrectionDisabled().textFieldStyle(.roundedBorder)
                Button("Accept rescue invitation") { Task { await store.acceptContactInvitation() } }.frame(minHeight: 44).disabled(store.busy)
                ForEach(store.contactInvitations) { invite in
                    Text("Invitation \(invite.contactID) · inviter account \(invite.inviterUserID)").font(.footnote)
                }
            }
        }
    }

    private var emergencyContent: some View {
        Group {
            TraceBackStatus(title: "Owner-initiated sharing", detail: "Snapshots expire in one hour and can be revoked. TraceBack does not dispatch emergency services.", symbol: "cross.case")
            TraceBackPanel {
                TextField("Accepted contact grant IDs, comma separated", text: $store.rescueContactIDs, axis: .vertical).textInputAutocapitalization(.never).autocorrectionDisabled().textFieldStyle(.roundedBorder)
                Toggle("Include last permitted location", isOn: $store.includeRescueLocation)
                Toggle("Request Lost Mode", isOn: $store.activateRescueLostMode)
                if store.protectionHealth?.mfaEnabled == true { SecureField("Current six-digit MFA code", text: $store.mfaCode).keyboardType(.numberPad).textContentType(.oneTimeCode).privacySensitive().textFieldStyle(.roundedBorder) }
                SecureField("App PIN confirmation", text: $store.appPIN).keyboardType(.numberPad).textContentType(.oneTimeCode).privacySensitive().textFieldStyle(.roundedBorder)
                Button("Confirm with PIN and iPhone authentication") { confirmSensitive("Share emergency recovery snapshot") { await store.createEmergencyRescue() } }
                    .frame(minHeight: 48).disabled(store.busy)
                ForEach(store.lastRescueIDs,id:\.self) { id in
                    Button("Revoke share \(id)",role:.destructive) { confirmSensitive("Revoke rescue snapshot") { await store.revokeEmergencyRescue(rescueID:id) } }.frame(minHeight:44)
                }
                Text("Location sharing requires active location permission and separate consent. The response includes historical observation time; it is not live tracking.").font(.footnote)
            }
            Text("If you need immediate help, contact local emergency services directly. No dispatch or push integration is configured.").font(.footnote)
        }
    }

    private var batteryContent: some View {
        TraceBackPanel {
            TraceBackValueRow(title: "This iPhone battery", value: localBatteryPercent.map { "\($0)%" } ?? "Unavailable")
            TraceBackValueRow(title: "Charging", value: chargingState)
            Text("Low-battery alert threshold: \(store.batteryAlertThreshold)%")
            Slider(value: Binding(get: { Double(store.batteryAlertThreshold) }, set: { store.batteryAlertThreshold = Int($0) }), in: 5...50, step: 5)
            Button("Save battery preference") { Task { await store.updateGuardPreferences() } }.frame(minHeight: 44)
            Text("iOS may suspend the app before a threshold event. The last permitted server observation is retained; a final location transmission is never guaranteed.")
        }
    }

    private var healthContent: some View {
        Group {
            if let health = store.protectionHealth {
                TraceBackPanel {
                    TraceBackValueRow(title: "Location consent", value: health.locationConsentActive ? "Active" : "Not active")
                    TraceBackValueRow(title: "iOS permission", value: health.osPermissionStatus)
                    TraceBackValueRow(title: "Battery restriction", value: health.batteryRestrictionStatus)
                    TraceBackValueRow(title: "Tracking availability", value: health.trackingAvailability)
                    TraceBackValueRow(title: "MFA", value: health.mfaEnabled ? "Enabled" : "Not configured")
                    TraceBackValueRow(title: "Unused recovery codes", value: String(health.unusedRecoveryCodes))
                    TraceBackValueRow(title: "Backup recovery", value: health.backupRecoveryReady ? "Ready" : "Not confirmed")
                    TraceBackValueRow(title: "Last successful sync", value: health.lastSuccessfulSync ?? "Unknown")
                    TraceBackValueRow(title: "Prevents shutdown/reset", value: health.hardwareShutdownOrResetPrevention ? "No" : "No")
                }
            } else {
                TraceBackStatus(title: "Protection health unavailable", detail: "Select a device and check connectivity. Client permission and battery state may remain unknown.", attention: true)
            }
            TraceBackNavigationRow(route: .backupCode)
            TraceBackNavigationRow(route: .security)
        }
    }

    private var chargingState: String {
        switch UIDevice.current.batteryState {
        case .charging: "Charging"
        case .full: "Full"
        case .unplugged: "Not charging"
        case .unknown: "Unknown"
        @unknown default: "Unknown"
        }
    }

    private func refreshBattery() {
        guard route == .batteryGuardian else { return }
        UIDevice.current.isBatteryMonitoringEnabled = true
        let level=UIDevice.current.batteryLevel
        localBatteryPercent = level >= 0 ? Int((level * 100).rounded()) : nil
    }

    private var subtitle: LocalizedStringKey {
        switch route {
        case .contacts: "Give chosen accounts limited, revocable rescue access."
        case .emergency: "Share only a selected snapshot for a limited time."
        case .lostMode: "A request is not a device acknowledgement or system lock."
        case .batteryGuardian: "A saved location is not a guaranteed final report."
        case .separationGuard: "Bluetooth alerts depend on platform support and safety review."
        case .travelGuard: "Turn on extra recovery readiness when you choose."
        default: "Review current permissions and recovery readiness."
        }
    }

    private func confirmSensitive(_ reason: String, action: @escaping () async -> Void) {
        guard store.verifyAppPIN() else { return }
        let context = LAContext(); var error: NSError?
        guard context.canEvaluatePolicy(.deviceOwnerAuthentication, error: &error) else {
            store.message = error?.localizedDescription ?? "Set up iPhone authentication before continuing."; return
        }
        context.evaluatePolicy(.deviceOwnerAuthentication, localizedReason: reason) { success, failure in
            DispatchQueue.main.async {
                if success { Task { await action() } }
                else { store.message = failure?.localizedDescription ?? "Authentication was cancelled." }
            }
        }
    }
}

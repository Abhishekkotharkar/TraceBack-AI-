import SwiftUI

struct RecoveryCapabilityView: View {
    let route: IOSRoute
    @ObservedObject var store: AppStore

    var body: some View {
        TraceBackPage(title: route.title, subtitle: subtitle) {
            switch route {
            case .lostMode:
                TraceBackStatus(title: "Lost Mode unavailable", detail: "Remote Lost Mode cannot be requested in this build. No request has been queued, sent, or acknowledged by your device.", symbol: "flag", attention: true)
                TraceBackPanel {
                    Text("When connected, Lost Mode must show the requested state separately from the device acknowledgement. An offline phone can remain pending.")
                    Text("TraceBack cannot lock iOS, override system permissions, or guarantee a remote ring.")
                }
                TraceBackNavigationRow(route: .passport)
                TraceBackNavigationRow(route: .cases)
            case .emergency:
                TraceBackStatus(title: "Rescue sharing unavailable", detail: "No emergency snapshot has been shared. Expiring contact grants and delivery confirmation are not connected in this build.", symbol: "cross.case", attention: true)
                TraceBackPanel {
                    Text("If you need urgent help, use your iPhone's Emergency SOS or contact local emergency services directly. TraceBack does not dispatch emergency assistance.")
                    Text("Future sharing requires explicit consent, selected recipients, an expiry, and a way to revoke access.")
                }
                TraceBackNavigationRow(route: .contacts)
            case .contacts:
                TraceBackStatus(title: "Trusted contacts unavailable", detail: "No contacts have been invited or granted access. Contact sharing is not connected to the recovery service in this build.", symbol: "person.2", attention: true)
                TraceBackPanel {
                    Text("A trusted contact should receive only the device information you authorize, for a stated time. You must be able to revoke that access.")
                    Text("Your address book is not read or uploaded by this build.")
                }
            case .transfer:
                TraceBackStatus(title: "Ownership transfer unavailable", detail: "No ownership change can be completed here. A device label, model, screenshot or IMEI alone cannot establish ownership.", symbol: "arrow.left.arrow.right", attention: true)
                TraceBackPanel {
                    Label("Seller confirms the selected device", systemImage: "1.circle")
                    Label("Buyer independently accepts and enrolls", systemImage: "2.circle")
                    Label("Old access and installation keys are revoked", systemImage: "3.circle")
                    Text("The registry must confirm all steps before a transfer is displayed as complete. A previous owner must never receive future buyer locations.")
                        .font(.subheadline).foregroundStyle(TraceBackColors.muted)
                }
                TraceBackNavigationRow(route: .passport)
            case .cases:
                TraceBackStatus(title: "Recovery cases unavailable", detail: "No case has been opened. Case creation, evidence attachments, progress and referral handling are not connected in this build.", symbol: "folder", attention: true)
                TraceBackPanel {
                    Text("Keep your purchase proof and device details in a safe place. The Device Passport can help you review your account's record; it does not certify legal title.")
                    TraceBackNavigationRow(route: .passport)
                }
            case .offlineRecovery:
                TraceBackStatus(title: "Nearby recovery inactive", detail: "Core Bluetooth permission and radio readiness can be inspected, but this build does not scan for or advertise recovery beacons. No nearby phone is being tracked.", symbol: "antenna.radiowaves.left.and.right", attention: true)
                TraceBackPanel {
                    Text("Offline recovery needs a reviewed rotating-identifier protocol, participating devices and anti-stalking protections. Bluetooth availability alone does not make recovery possible.")
                    TraceBackNavigationRow(route: .permissions)
                }
            case .resetRecovery:
                TraceBackStatus(title: "The cloud record can remain", detail: "A factory reset removes the app and its ability to report location. A powered-off phone cannot be tracked by this ordinary application.", symbol: "arrow.counterclockwise")
                TraceBackPanel {
                    Text("After reinstalling, sign in and verify ownership before restoring a device record. A new installation identity is required; model and hardware specifications cannot identify the same physical phone.")
                    Text("Managed enterprise recovery needs eligible devices and legitimate prior enrollment. This consumer build does not impose system restrictions.")
                }
                TraceBackNavigationRow(route: .accountRecovery)
            case .help:
                TraceBackPanel {
                    Label("Review your account", systemImage: "person.crop.circle").font(.headline)
                    Text("Refresh My Devices after signing in. If an action is denied, confirm the selected record belongs to the account currently signed in.")
                    Label("Keep control of location", systemImage: "hand.raised").font(.headline)
                    Text("You can deny location permission and continue using registration and your passport. Withdraw purpose consent in Privacy settings to clear the local observation.")
                    Label("Protect recovery codes", systemImage: "key.horizontal").font(.headline)
                    Text("Never send OTPs, account passwords or backup codes to someone claiming to have found your phone. No support messaging service is connected in this build.")
                }
                TraceBackNavigationRow(route: .resetRecovery)
                TraceBackNavigationRow(route: .security)
            default:
                TraceBackStatus(title: "Feature unavailable", detail: "This action is not connected in the current build.", attention: true)
            }
            StoreMessage(store: store)
        }
    }

    private var subtitle: LocalizedStringKey {
        switch route {
        case .lostMode: "See a requested action and its acknowledgement separately."
        case .emergency: "Share only with consent, context and a clear expiry."
        case .contacts: "Give people you trust limited, revocable access."
        case .transfer: "Protect both the seller and the next owner."
        case .cases: "Keep evidence and recovery progress together."
        case .offlineRecovery: "Understand participation and the limits of Bluetooth finding."
        case .resetRecovery: "What can remain, and what needs to be set up again."
        case .help: "Practical guidance for the features available in this build."
        default: "Review availability before taking action."
        }
    }
}

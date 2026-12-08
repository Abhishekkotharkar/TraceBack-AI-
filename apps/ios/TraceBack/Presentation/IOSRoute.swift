import SwiftUI

enum IOSRoute: String, CaseIterable, Hashable {
    case login, otp, registration, providers, accountRecovery, permissions
    case addDevice, deviceDetails, passport, location, locationHistory
    case offlineRecovery, lostMode, resetRecovery, emergency, contacts, transfer
    case notifications, cases, privacy, security, backupCode, help
    case batteryGuardian, separationGuard, travelGuard, protectionHealth

    var title: LocalizedStringKey {
        switch self {
        case .login: "Welcome back"
        case .otp: "Verify your number"
        case .registration: "Set up your account"
        case .providers: "Other sign-in options"
        case .accountRecovery: "Recover your account"
        case .permissions: "Your permissions"
        case .addDevice: "Register this iPhone"
        case .deviceDetails: "Device details"
        case .passport: "Device Passport"
        case .location: "Location dashboard"
        case .locationHistory: "Location history"
        case .offlineRecovery: "Offline recovery"
        case .lostMode: "Lost Mode"
        case .resetRecovery: "After a factory reset"
        case .emergency: "Emergency Rescue"
        case .contacts: "Trusted contacts"
        case .transfer: "Ownership transfer"
        case .notifications: "Notifications"
        case .cases: "Recovery cases"
        case .privacy: "Privacy settings"
        case .security: "Security settings"
        case .backupCode: "Recovery code"
        case .help: "Help and support"
        case .batteryGuardian: "Battery Guardian"
        case .separationGuard: "Separation Guard"
        case .travelGuard: "Travel Guard"
        case .protectionHealth: "Protection health"
        }
    }

    var symbol: String {
        switch self {
        case .login, .otp, .registration, .providers: "person.crop.circle"
        case .accountRecovery, .backupCode: "key.horizontal"
        case .permissions, .privacy: "hand.raised"
        case .addDevice: "plus.circle"
        case .deviceDetails: "iphone"
        case .passport: "checkmark.shield"
        case .location: "location"
        case .locationHistory: "clock.arrow.circlepath"
        case .offlineRecovery: "antenna.radiowaves.left.and.right"
        case .lostMode: "flag"
        case .resetRecovery: "arrow.counterclockwise"
        case .emergency: "cross.case"
        case .contacts: "person.2"
        case .transfer: "arrow.left.arrow.right"
        case .notifications: "bell"
        case .cases: "folder"
        case .security: "lock.shield"
        case .help: "questionmark.circle"
        case .batteryGuardian: "battery.75percent"
        case .separationGuard: "dot.radiowaves.left.and.right"
        case .travelGuard: "airplane"
        case .protectionHealth: "checkmark.shield"
        }
    }
}

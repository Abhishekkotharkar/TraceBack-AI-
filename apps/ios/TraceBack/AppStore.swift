import Foundation
import Combine
import UIKit

@MainActor
final class AppStore: ObservableObject {
    @Published var phone = ""
    @Published var code = ""
    @Published var deviceLabel = "My iPhone"
    @Published var recoveryCode = ""
    @Published var backupRecoveryCode: String?
    @Published var trustedContacts: [TrustedContactItem] = []
    @Published var contactInvitations: [ContactInvitation] = []
    @Published var lastRescueIDs: [String] = []
    @Published var protectionHealth: ProtectionHealthResponse?
    @Published var contactUserID = ""
    @Published var contactInvitationID = ""
    @Published var rescueContactIDs = ""
    @Published var appPIN = ""
    @Published var mfaCode = ""
    @Published var includeRescueLocation = false
    @Published var activateRescueLostMode = false
    @Published var travelGuardEnabled = false
    @Published var separationGuardEnabled = false
    @Published var batteryAlertThreshold = 15
    @Published var busy = false
    @Published var message: String?
    @Published var session: AuthSession?
    @Published var challenge: OTPChallenge?
    @Published var devices: [DeviceSummary] = []
    @Published var selectedDevice: DeviceSummary? {
        didSet {
            if selectedDevice?.id != oldValue?.id || selectedDevice?.ownershipEpoch != oldValue?.ownershipEpoch {
                passport = nil; protectionHealth = nil; locationConsent = false; location.stopAndClear()
            }
        }
    }
    @Published var passport: DevicePassport?
    @Published var locationConsent = false
    let location = LocationService()
    let bluetooth = BluetoothService()
    let notifications = PushNotificationService.shared
    private var api: APIClient?
    private var vault: KeychainStore?
    private var binding: InstallationBinding?
    var appPINConfigured: Bool { guard let vault else { return false };return LocalAppPIN.isConfigured(in: vault) }

    init() {
        do {
            let testing = ProcessInfo.processInfo.arguments.contains("--uitesting")
            let scope = try (testing ? UUID().uuidString : Self.installationScope())
            let vault = KeychainStore(service: "ai.traceback.session.\(scope)")
            self.vault = vault
            session = try (testing ? nil : vault.load(AuthSession.self, forKey: "session"))
            binding = try (testing ? nil : vault.load(InstallationBinding.self, forKey: "binding"))
            let raw = Bundle.main.object(forInfoDictionaryKey: "TraceBackAPIBaseURL") as? String ?? ""
            #if DEBUG
            let config = try APIConfiguration(rawURL: raw, allowLocalHTTP: true)
            #else
            let config = try APIConfiguration(rawURL: raw)
            #endif
            api = APIClient(configuration: config, vault: vault, session: session, persist: !testing)
        } catch { message = error.localizedDescription; session = nil }
    }

    /// A fresh app container gets a fresh namespace even if Keychain survives uninstall.
    private static func installationScope() throws -> String {
        let directory = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask, appropriateFor: nil, create: true)
        var file = directory.appendingPathComponent("installation-scope")
        if FileManager.default.fileExists(atPath: file.path) {
            let value = try String(contentsOf: file, encoding: .utf8)
            guard UUID(uuidString: value) != nil else { throw ClientError.configuration }
            return value
        }
        let value = UUID().uuidString
        try Data(value.utf8).write(to: file, options: [.atomic, .completeFileProtection])
        var attributes = URLResourceValues(); attributes.isExcludedFromBackup = true
        try file.setResourceValues(attributes)
        return value
    }

    func sendOTP() async { await perform { api in
        self.challenge = nil
        self.phone = self.phone.trimmingCharacters(in: .whitespacesAndNewlines)
        guard InputValidation.phone(self.phone) else { throw ClientError.invalidInput("Enter a mobile number in international format, for example +919876543210.") }
        self.challenge = try await api.sendOTP(phone: self.phone)
        self.message = "Verification code requested."
    } }
    func verifyOTP() async { await perform { api in
        guard let challenge = self.challenge, InputValidation.otp(self.code) else { throw ClientError.invalidInput("Request a code and enter all six digits.") }
        let value = try await api.verifyOTP(challengeID: challenge.challengeID, code: self.code)
        try await self.accept(value, api: api)
    } }
    func recoverAccount() async { await perform { api in
        guard InputValidation.phone(self.phone), (12...64).contains(self.recoveryCode.count) else { throw ClientError.invalidInput("Enter your international phone number and saved recovery code.") }
        let value = try await api.recover(phone: self.phone, code: self.recoveryCode)
        try await self.accept(value, api: api)
    } }
    private func accept(_ value: AuthSession, api: APIClient) async throws {
        try await api.installSession(value)
        session = value; code = ""; recoveryCode = ""; challenge = nil
        devices = []; selectedDevice = nil; locationConsent = false; location.stopAndClear()
        message = "Signed in. Refresh My Devices to load your records."
    }
    func refreshDevices() async { await perform { api in
        let rows = try await api.devices()
        self.devices = rows
        self.selectedDevice = rows.first { $0.id == self.selectedDevice?.id } ?? rows.first
    } }
    func loadPassport(deviceID: String) async { await perform { api in
        self.passport = nil
        let value = try await api.passport(deviceID: deviceID)
        if self.selectedDevice?.id == deviceID { self.passport = value }
    } }
    func registerDevice() async { await enroll(restoring: nil) }
    func restoreDevice(deviceID: String) async { await enroll(restoring: deviceID) }
    private func enroll(restoring deviceID: String?) async { await perform { api in
        let label = self.deviceLabel.trimmingCharacters(in: .whitespacesAndNewlines)
        guard InputValidation.deviceLabel(label), let owner = self.session?.userID, let vault = self.vault else { throw ClientError.invalidInput("Sign in and enter a device label of 1 to 80 characters.") }
        if deviceID == nil, self.binding?.ownerID == owner { throw ClientError.invalidInput("This installation already has a device record. Select it to restore or rotate its key.") }
        let alias = DeviceIdentityKeychain.makeAlias()
        let keys = DeviceIdentityKeychain(alias: alias)
        let publicKey = try keys.createInstallationKey()
        do {
            let pending = try await api.enroll(label: label, publicKey: publicKey,
                hardware: ["manufacturer": "Apple", "brand": "Apple", "model": UIDevice.current.model, "os_version": UIDevice.current.systemVersion], restoring: deviceID)
            try await api.prove(pending, signature: keys.sign(challenge: pending.challenge))
            let newBinding = InstallationBinding(ownerID: owner, deviceID: pending.deviceID, installationID: pending.installationID, keyAlias: alias)
            try vault.save(newBinding, forKey: "binding")
            let previous = self.binding
            self.binding = newBinding
            if let previous { try? DeviceIdentityKeychain(alias: previous.keyAlias).deleteInstallationKey() }
            self.selectedDevice = DeviceSummary(id: pending.deviceID, label: label, platform: "ios", ownershipEpoch: 1)
            self.locationConsent = false
            self.message = "Installation verified. Refresh My Devices to load current ownership details."
        } catch {
            try? keys.deleteInstallationKey()
            throw error
        }
    } }
    func setLocationConsent(_ granted: Bool) async {
        if !granted { locationConsent = false; location.stopAndClear() }
        await perform { api in
            guard let binding = self.binding, binding.ownerID == self.session?.userID, binding.deviceID == self.selectedDevice?.id else { throw ClientError.invalidInput("Select the device registered to this installation first.") }
            try await api.consent(installationID: binding.installationID, granted: granted)
            self.locationConsent = granted
            self.message = granted ? "Location consent recorded. iOS permission is also required." : "Location consent withdrawn."
        }
    }
    func captureLocation() {
        guard binding?.ownerID == session?.userID, binding != nil, binding?.deviceID == selectedDevice?.id, locationConsent else {
            message = "Register this installation and record location consent before requesting its location."; return
        }
        location.requestCurrentLocation(consentGranted: true)
    }
    func pauseForBackground() { location.stopAndClear(); backupRecoveryCode = nil }
    func generateRecoveryCode() async { await perform { api in self.backupRecoveryCode = try await api.recoveryCode().recoveryCode } }
    func configureAppPIN() {
        do { guard let vault else { throw ClientError.configuration };try LocalAppPIN.store(appPIN, in: vault);appPIN = "";message = "App PIN saved in device-only Keychain storage." }
        catch { message = error.localizedDescription }
    }
    func verifyAppPIN() -> Bool {
        guard let vault else { return false }
        let valid=LocalAppPIN.verify(appPIN, in: vault);appPIN="";if !valid { message="App PIN is not set, is temporarily locked after failures, or did not match." };return valid
    }
    func loadPhase12() async { await perform { api in
        self.trustedContacts = try await api.trustedContacts()
        self.contactInvitations = try await api.contactInvitations()
        if let deviceID = self.selectedDevice?.id { self.protectionHealth = try await api.protectionHealth(deviceID: deviceID) }
    } }
    func inviteContact() async { await perform { api in
        try await self.verifyMFAIfConfigured(api)
        guard UUID(uuidString: self.contactUserID) != nil else { throw ClientError.invalidInput("Enter a valid TraceBack user UUID.") }
        _ = try await api.inviteContact(userID: self.contactUserID);self.contactUserID="";self.message="Invitation sent; the contact must sign in and accept it.";self.trustedContacts=try await api.trustedContacts()
    } }
    func acceptContactInvitation() async { await perform { api in
        guard UUID(uuidString: self.contactInvitationID) != nil else { throw ClientError.invalidInput("Enter a valid invitation ID.") }
        _ = try await api.acceptContact(contactID: self.contactInvitationID);self.contactInvitationID="";self.message="Rescue-only contact invitation accepted.";self.trustedContacts=try await api.trustedContacts()
    } }
    func revokeContact(contactID: String) async { await perform { api in
        try await self.verifyMFAIfConfigured(api);_ = try await api.revokeContact(contactID:contactID);self.message="Contact grant and related snapshots revoked.";self.trustedContacts=try await api.trustedContacts()
    } }
    func createEmergencyRescue() async { await perform { api in
        try await self.verifyMFAIfConfigured(api)
        guard let deviceID=self.selectedDevice?.id else { throw ClientError.invalidInput("Select an owned device first.") }
        let ids=self.rescueContactIDs.split(separator:",").map { $0.trimmingCharacters(in:.whitespaces) }
        guard !ids.isEmpty, ids.allSatisfy({ UUID(uuidString:$0) != nil }) else { throw ClientError.invalidInput("Enter accepted contact grant IDs separated by commas.") }
        let response=try await api.createEmergencyRescue(deviceID:deviceID,contactIDs:ids,includeLocation:self.includeRescueLocation,activateLostMode:self.activateRescueLostMode)
        self.lastRescueIDs=response.rescueIDs;self.message="Rescue snapshot queued for \(response.rescueIDs.count) contact(s). No emergency service was contacted."
    } }
    func revokeEmergencyRescue(rescueID: String) async { await perform { api in
        _ = try await api.revokeEmergencyRescue(rescueID:rescueID);self.lastRescueIDs.removeAll { $0==rescueID };self.message="Rescue snapshot revoked."
    } }
    func updateGuardPreferences() async { await perform { api in
        guard let deviceID=self.selectedDevice?.id else { throw ClientError.invalidInput("Select an owned device first.") }
        _=try await api.updateProtectionPreferences(deviceID:deviceID,travel:self.travelGuardEnabled,separation:self.separationGuardEnabled,threshold:self.batteryAlertThreshold)
        self.message="Guard preferences saved. BLE discovery remains disabled until platform safety validation."
    } }
    func requestLostMode() async { await perform { api in
        try await self.verifyMFAIfConfigured(api)
        guard let deviceID=self.selectedDevice?.id else { throw ClientError.invalidInput("Select an owned device first.") }
        _=try await api.lostMode(deviceID:deviceID,enabled:true);self.message="Lost Mode request saved. Device acknowledgement is not available until it reconnects."
    } }
    private func verifyMFAIfConfigured(_ api: APIClient) async throws {
        guard protectionHealth?.mfaEnabled == true else { return }
        defer { mfaCode="" }
        guard mfaCode.count == 6, mfaCode.allSatisfy({ $0 >= "0" && $0 <= "9" }) else { throw ClientError.invalidInput("Enter the current six-digit authenticator code.") }
        try await api.verifyMFA(code: mfaCode)
    }
    func signOut() async { await perform { api in try await api.logout(); try await self.clear(api: api); self.message = "Signed out; this server session was revoked." } }
    func logoutAll() async { await perform { api in try await api.logout(all: true); try await self.clear(api: api); self.message = "All server sessions were revoked." } }
    func clearLocalSession() async { await perform { api in try await self.clear(api: api); self.message = "Local session cleared. Server revocation was not confirmed." } }
    private func clear(api: APIClient) async throws {
        session = nil; devices = []; selectedDevice = nil; passport = nil; challenge = nil
        code = ""; recoveryCode = ""; backupRecoveryCode = nil; locationConsent = false
        trustedContacts=[];contactInvitations=[];protectionHealth=nil;lastRescueIDs=[];contactUserID="";contactInvitationID="";rescueContactIDs="";mfaCode="";appPIN=""
        location.stopAndClear(); notifications.clearToken()
        try await api.clearSession()
    }
    private func perform(_ action: (APIClient) async throws -> Void) async {
        guard !busy else { return }
        guard let api else { message = ClientError.configuration.localizedDescription; return }
        busy = true; message = nil
        defer { busy = false }
        do { try await action(api); session = await api.currentSession() }
        catch {
            let activeSession = await api.currentSession()
            if (error as? ClientError) == .unauthorized || (session != nil && activeSession == nil) {
                try? await clear(api: api)
            }
            message = error.localizedDescription
        }
    }
}

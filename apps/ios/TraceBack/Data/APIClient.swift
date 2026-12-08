import Foundation

struct APIConfiguration {
    let baseURL: URL
    init(rawURL: String, allowLocalHTTP: Bool = false) throws {
        guard let url = URL(string: rawURL), let host = url.host, !host.isEmpty,
              url.user == nil, url.password == nil, url.query == nil, url.fragment == nil,
              url.scheme == "https" || (allowLocalHTTP && url.scheme == "http" && ["localhost", "127.0.0.1", "::1"].contains(host))
        else { throw ClientError.configuration }
        baseURL = url
    }
}

struct TrustedContactItem: Decodable, Identifiable {
    let contactID: String
    let status: String
    let scope: String
    let expiresAt: String?
    var id: String { contactID }
    enum CodingKeys: String, CodingKey { case contactID = "contact_id", status, scope, expiresAt = "expires_at" }
}
struct ContactInvitation: Decodable, Identifiable {
    let contactID: String
    let inviterUserID: String
    let scope: String
    let expiresAt: String?
    var id: String { contactID }
    enum CodingKeys: String, CodingKey { case contactID = "contact_id", inviterUserID = "inviter_user_id", scope, expiresAt = "expires_at" }
}
struct RescueCreateResponse: Decodable {
    let rescueIDs: [String]
    let caseID: String?
    let dispatchContacted: Bool
    let delivery: String
    enum CodingKeys: String, CodingKey { case rescueIDs = "rescue_ids", caseID = "case_id", dispatchContacted = "dispatch_contacted", delivery }
}
struct ProtectionHealthResponse: Decodable {
    let locationConsentActive: Bool
    let osPermissionStatus: String
    let batteryRestrictionStatus: String
    let trackingAvailability: String
    let mfaEnabled: Bool
    let unusedRecoveryCodes: Int
    let backupRecoveryReady: Bool
    let lastSuccessfulSync: String?
    let hardwareShutdownOrResetPrevention: Bool
    enum CodingKeys: String, CodingKey { case locationConsentActive = "location_consent_active", osPermissionStatus = "os_permission_status", batteryRestrictionStatus = "battery_restriction_status", trackingAvailability = "tracking_availability", mfaEnabled = "mfa_enabled", unusedRecoveryCodes = "unused_recovery_codes", backupRecoveryReady = "backup_recovery_ready", lastSuccessfulSync = "last_successful_sync", hardwareShutdownOrResetPrevention = "hardware_shutdown_or_reset_prevention" }
}

private final class NoRedirectDelegate: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask,
                    willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) {
        // Do not forward credentials or mutation bodies to a redirected origin.
        completionHandler(nil)
    }
}

actor APIClient {
    private let configuration: APIConfiguration
    private let transport: URLSession
    private let vault: KeychainStore
    private let persist: Bool
    private var session: AuthSession?
    private var refreshTask: Task<AuthSession, Error>?
    private var generation = 0

    init(configuration: APIConfiguration, vault: KeychainStore, session: AuthSession? = nil,
         transport: URLSession? = nil, persist: Bool = true) {
        self.configuration = configuration; self.vault = vault; self.session = session; self.persist = persist
        if let transport { self.transport = transport } else {
            let config = URLSessionConfiguration.ephemeral
            config.httpCookieStorage = nil; config.httpShouldSetCookies = false
            config.urlCache = nil; config.requestCachePolicy = .reloadIgnoringLocalCacheData
            config.timeoutIntervalForRequest = 20; config.timeoutIntervalForResource = 30
            self.transport = URLSession(configuration: config, delegate: NoRedirectDelegate(), delegateQueue: nil)
        }
    }

    func currentSession() -> AuthSession? { session }
    func installSession(_ value: AuthSession) throws {
        if persist { try vault.save(value, forKey: "session") }
        generation += 1; refreshTask?.cancel(); refreshTask = nil; session = value
    }
    func clearSession() throws {
        generation += 1; refreshTask?.cancel(); refreshTask = nil; session = nil
        if persist { try vault.remove("session") }
    }

    func sendOTP(phone: String) async throws -> OTPChallenge {
        try await send("POST", "api/v1/auth/otp/challenges", body: ["phone": phone], authenticated: false)
    }
    func verifyOTP(challengeID: String, code: String) async throws -> AuthSession {
        try await send("POST", "api/v1/auth/otp/verify", body: ["challenge_id": challengeID, "code": code], authenticated: false)
    }
    func recover(phone: String, code: String) async throws -> AuthSession {
        try await send("POST", "api/v1/auth/recovery", body: ["phone": phone, "recovery_code": code], authenticated: false)
    }
    func recoveryCode() async throws -> RecoveryCodeResponse { try await send("POST", "api/v1/auth/recovery-codes") }
    func devices() async throws -> [DeviceSummary] { try await send("GET", "api/v1/devices") }
    func passport(deviceID: String) async throws -> DevicePassport {
        try validID(deviceID); return try await send("GET", "api/v1/devices/\(deviceID)/passport")
    }
    func enroll(label: String, publicKey: String, hardware: [String: String], restoring deviceID: String? = nil) async throws -> Enrollment {
        if let deviceID { try validID(deviceID) }
        let path = deviceID.map { "api/v1/devices/\($0)/installations" } ?? "api/v1/devices"
        let payload: [String: Any] = ["label": label, "platform": "ios", "public_key": publicKey, "hardware_info": hardware]
        return try await send("POST", path, body: payload)
    }
    func prove(_ enrollment: Enrollment, signature: String) async throws {
        let _: EmptyResponse = try await send("POST", "api/v1/installations/prove", body: ["challenge_id": enrollment.challengeID, "signature": signature])
    }
    func consent(installationID: String, granted: Bool) async throws {
        try validID(installationID)
        let _: EmptyResponse = try await send("POST", "api/v1/installations/\(installationID)/consents", body: ["purpose": "location", "granted": granted])
    }
    func trustedContacts() async throws -> [TrustedContactItem] { try await send("GET", "api/v1/trusted-contacts") }
    func contactInvitations() async throws -> [ContactInvitation] { try await send("GET", "api/v1/trusted-contacts/invitations") }
    func inviteContact(userID: String) async throws -> TrustedContactItem { try await send("POST", "api/v1/trusted-contacts", body: ["contact_user_id": userID, "expires_in_days": 30]) }
    func acceptContact(contactID: String) async throws -> EmptyResponse { try validID(contactID); return try await send("POST", "api/v1/trusted-contacts/\(contactID)/accept") }
    func revokeContact(contactID: String) async throws -> EmptyResponse { try validID(contactID);return try await send("DELETE", "api/v1/trusted-contacts/\(contactID)") }
    func createEmergencyRescue(deviceID: String, contactIDs: [String], includeLocation: Bool, activateLostMode: Bool) async throws -> RescueCreateResponse {
        try validID(deviceID)
        return try await send("POST", "api/v1/emergency-rescues", body: ["device_id": deviceID, "contact_ids": contactIDs, "include_last_location": includeLocation, "activate_lost_mode": activateLostMode, "create_recovery_case": true, "message": "Please contact me about device recovery."])
    }
    func revokeEmergencyRescue(rescueID: String) async throws -> EmptyResponse { try validID(rescueID);return try await send("DELETE", "api/v1/emergency-rescues/\(rescueID)") }
    func protectionHealth(deviceID: String) async throws -> ProtectionHealthResponse { try validID(deviceID); return try await send("GET", "api/v1/devices/\(deviceID)/protection-health") }
    func updateProtectionPreferences(deviceID: String, travel: Bool, separation: Bool, threshold: Int) async throws -> EmptyResponse {
        try validID(deviceID)
        return try await send("PUT", "api/v1/devices/\(deviceID)/protection-preferences", body: ["travel_guard_enabled": travel, "separation_enabled": separation, "battery_alert_threshold": threshold])
    }
    func lostMode(deviceID: String, enabled: Bool) async throws -> EmptyResponse {
        try validID(deviceID);return try await send("PUT", "api/v1/devices/\(deviceID)/lost-mode", body: ["enabled": enabled])
    }
    func verifyMFA(code: String) async throws -> EmptyResponse { try await send("POST", "api/v1/auth/mfa/totp/verify", body: ["code": code]) }
    func logout(all: Bool = false) async throws {
        let _: EmptyResponse = try await send("POST", all ? "api/v1/auth/logout-all" : "api/v1/auth/logout")
    }
    private func validID(_ id: String) throws {
        guard UUID(uuidString: id) != nil else { throw ClientError.invalidInput("Select a valid device record.") }
    }

    private func send<T: Decodable>(_ method: String, _ path: String,
                                    body: [String: Any]? = nil, authenticated: Bool = true) async throws -> T {
        let observedGeneration = generation
        let access = session?.accessToken
        if authenticated && access == nil { throw ClientError.unauthorized }
        let encoded = try body.map { try JSONSerialization.data(withJSONObject: $0) }
        var response = try await execute(method, path, data: encoded, token: authenticated ? access : nil)
        if authenticated && observedGeneration != generation { throw ClientError.unauthorized }
        if response.1 == 401 && authenticated {
            let token = try await refreshedSession(failedAccess: access).accessToken
            guard observedGeneration == generation else { throw ClientError.unauthorized }
            response = try await execute(method, path, data: encoded, token: token)
        }
        guard !authenticated || observedGeneration == generation else { throw ClientError.unauthorized }
        guard (200..<300).contains(response.1) else {
            if response.1 == 401 { throw ClientError.unauthorized }
            throw ClientError.http(response.1)
        }
        do { return try JSONDecoder().decode(T.self, from: response.0) }
        catch { throw ClientError.invalidResponse }
    }

    private func refreshedSession(failedAccess: String?) async throws -> AuthSession {
        guard let current = session else { throw ClientError.unauthorized }
        if current.accessToken != failedAccess { return current }
        if let refreshTask { return try await refreshTask.value }
        let observedGeneration = generation
        let task = Task<AuthSession, Error> {
            let body = try JSONSerialization.data(withJSONObject: ["refresh_token": current.refreshToken])
            let (data, code) = try await execute("POST", "api/v1/auth/refresh", data: body, token: nil)
            guard code == 200 else { throw code == 401 ? ClientError.unauthorized : ClientError.http(code) }
            return try JSONDecoder().decode(AuthSession.self, from: data)
        }
        refreshTask = task
        defer { refreshTask = nil }
        do {
            let result = try await task.value
            guard observedGeneration == generation else { throw ClientError.unauthorized }
            if persist { try vault.save(result, forKey: "session") }
            session = result
            return result
        } catch {
            // Any interrupted rotation can have consumed the old token on the server.
            if observedGeneration == generation { try? clearSession() }
            throw error
        }
    }

    private func execute(_ method: String, _ path: String, data: Data?, token: String?) async throws -> (Data, Int) {
        var request = URLRequest(url: configuration.baseURL.appendingPathComponent(path))
        request.httpMethod = method; request.httpBody = data
        request.setValue("application/json", forHTTPHeaderField: "Accept")
        request.setValue(UUID().uuidString, forHTTPHeaderField: "X-Request-ID")
        if data != nil { request.setValue("application/json", forHTTPHeaderField: "Content-Type") }
        if let token { request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization") }
        let (bytes, response) = try await transport.data(for: request)
        guard let http = response as? HTTPURLResponse else { throw ClientError.invalidResponse }
        return (bytes, http.statusCode)
    }
}

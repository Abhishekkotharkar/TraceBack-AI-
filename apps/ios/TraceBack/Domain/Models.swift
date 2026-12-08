import Foundation

struct AuthSession: Codable, Equatable {
    let userID: String
    let accessToken: String
    let refreshToken: String
    enum CodingKeys: String, CodingKey {
        case userID = "user_id", accessToken = "access_token", refreshToken = "refresh_token"
    }
}

struct OTPChallenge: Decodable {
    let challengeID: String
    let expiresIn: Int
    let devCode: String?
    enum CodingKeys: String, CodingKey {
        case challengeID = "challenge_id", expiresIn = "expires_in", devCode = "development_code"
    }
}

struct DeviceSummary: Codable, Identifiable, Equatable {
    let id: String
    let label: String
    let platform: String
    let ownershipEpoch: Int
    enum CodingKeys: String, CodingKey { case id, label, platform, ownershipEpoch = "ownership_epoch" }
}

struct PassportField: Identifiable {
    let title: String
    let value: String
    var id: String { title }
}

struct DevicePassport: Decodable {
    let deviceID: String
    let label: String
    let platform: String
    let ownershipEpoch: Int
    let evidenceLevel: String
    let legalTitleVerified: Bool
    enum CodingKeys: String, CodingKey {
        case deviceID = "device_id", label, platform, ownershipEpoch = "ownership_epoch"
        case evidenceLevel = "evidence_level", legalTitleVerified = "legal_title_verified"
    }
    var displayRows: [PassportField] {
        [PassportField(title: "Device", value: label), PassportField(title: "Cloud Device ID", value: deviceID),
         PassportField(title: "Platform", value: platform), PassportField(title: "Ownership version", value: String(ownershipEpoch)),
         PassportField(title: "Evidence", value: evidenceLevel.replacingOccurrences(of: "_", with: " ")),
         PassportField(title: "Legal title", value: legalTitleVerified ? "Verified by server" : "Not verified")]
    }
}

struct Enrollment: Codable {
    let deviceID: String
    let installationID: String
    let ownershipID: String
    let challengeID: String
    let challenge: String
    enum CodingKeys: String, CodingKey {
        case deviceID = "traceback_device_id", installationID = "installation_id"
        case ownershipID = "device_ownership_id", challengeID = "enrollment_challenge_id", challenge
    }
}

/// Persisted only after server proof succeeds. A hardware description is never an identity.
struct InstallationBinding: Codable {
    let ownerID: String
    let deviceID: String
    let installationID: String
    let keyAlias: String
}

struct RecoveryCodeResponse: Decodable { let recoveryCode: String
    enum CodingKeys: String, CodingKey { case recoveryCode = "recovery_code" }
}
struct EmptyResponse: Decodable {}

enum InputValidation {
    static func phone(_ value: String) -> Bool {
        value.range(of: #"^\+[1-9][0-9]{7,14}$"#, options: .regularExpression) != nil
    }
    static func otp(_ value: String) -> Bool {
        value.range(of: #"^[0-9]{6}$"#, options: .regularExpression) != nil
    }
    static func deviceLabel(_ value: String) -> Bool { !value.isEmpty && value.count <= 80 }
}

enum ClientError: LocalizedError, Equatable {
    case configuration, invalidInput(String), unauthorized, http(Int), invalidResponse
    var errorDescription: String? {
        switch self {
        case .configuration: return "The API address is not configured securely for this build."
        case .invalidInput(let explanation): return explanation
        case .unauthorized: return "Your session has expired. Sign in again to continue."
        case .http(403): return "This action is not authorized for the current account."
        case .http(404): return "This record is unavailable to this account."
        case .http(409): return "This action conflicts with the current device state. Refresh and try again."
        case .http(429): return "Too many attempts. Wait before trying again."
        case .http(400), .http(422): return "The request could not be accepted. Check the entered details."
        case .http: return "The service is unavailable. Please try again later."
        case .invalidResponse: return "The service returned an unexpected response."
        }
    }
}

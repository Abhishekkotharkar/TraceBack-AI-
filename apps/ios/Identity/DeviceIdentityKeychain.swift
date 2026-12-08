import Foundation
import CryptoKit
import Security

enum DeviceIdentityError: LocalizedError {
    case missingKey, invalidKey, duplicateKey, keychain(OSStatus)

    var errorDescription: String? {
        switch self {
        case .missingKey: return "This installation key is missing. Verify ownership to register a new installation."
        case .invalidKey: return "The installation key could not be read. Verify ownership before replacing it."
        case .duplicateKey: return "An installation key already exists for this alias."
        case .keychain: return "The installation key is unavailable. Unlock your iPhone and try again."
        }
    }
}

/// P-256 private material is stored in a non-synchronizing, device-only Keychain item.
/// This CryptoKit software key is not a claim of Secure Enclave/hardware backing.
/// Public-key lookup and signing NEVER create a key implicitly.
final class DeviceIdentityKeychain {
    private let service = "ai.traceback.installation-key.v1"
    private let alias: String

    init(alias: String) { self.alias = alias }
    static func makeAlias() -> String { UUID().uuidString.lowercased() }

    @discardableResult
    func createInstallationKey() throws -> String {
        guard !alias.isEmpty else { throw DeviceIdentityError.invalidKey }
        let key = P256.Signing.PrivateKey()
        var item = baseQuery
        item[kSecValueData as String] = key.rawRepresentation
        item[kSecAttrAccessible as String] = kSecAttrAccessibleWhenUnlockedThisDeviceOnly
        let status = SecItemAdd(item as CFDictionary, nil)
        if status == errSecDuplicateItem { throw DeviceIdentityError.duplicateKey }
        guard status == errSecSuccess else { throw DeviceIdentityError.keychain(status) }
        return key.publicKey.x963Representation.base64EncodedString()
    }

    func publicKeyBase64() throws -> String {
        try loadKey().publicKey.x963Representation.base64EncodedString()
    }

    func sign(challenge: String) throws -> String {
        let signature = try loadKey().signature(for: Data(challenge.utf8))
        return signature.derRepresentation.base64EncodedString()
    }

    func deleteInstallationKey() throws {
        let status = SecItemDelete(baseQuery as CFDictionary)
        guard status == errSecSuccess || status == errSecItemNotFound else { throw DeviceIdentityError.keychain(status) }
    }

    private var baseQuery: [String: Any] {
        [kSecClass as String: kSecClassGenericPassword,
         kSecAttrService as String: service,
         kSecAttrAccount as String: alias,
         kSecAttrSynchronizable as String: false]
    }

    private func loadKey() throws -> P256.Signing.PrivateKey {
        var query = baseQuery
        query[kSecReturnData as String] = true
        query[kSecMatchLimit as String] = kSecMatchLimitOne
        var result: CFTypeRef?
        let status = SecItemCopyMatching(query as CFDictionary, &result)
        if status == errSecItemNotFound { throw DeviceIdentityError.missingKey }
        guard status == errSecSuccess else { throw DeviceIdentityError.keychain(status) }
        guard let data = result as? Data,
              let key = try? P256.Signing.PrivateKey(rawRepresentation: data) else { throw DeviceIdentityError.invalidKey }
        return key
    }
}

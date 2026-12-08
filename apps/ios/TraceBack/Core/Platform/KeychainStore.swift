import Foundation
import Security

enum KeychainStoreError: LocalizedError {
    case status(OSStatus)
    case unreadableItem

    var errorDescription: String? {
        switch self {
        case .status: return "Secure storage is unavailable. Unlock your iPhone and try again."
        case .unreadableItem: return "The secure item could not be read. Sign in again."
        }
    }
}

/// Device-only credentials. No iCloud Keychain synchronization or backup migration.
/// Updating a value does not delete the previous item before the replacement is saved.
final class KeychainStore {
    private let service: String

    init(service: String = "ai.traceback.session.v1") { self.service = service }

    func save<T: Encodable>(_ value: T, forKey key: String) throws {
        let data = try JSONEncoder().encode(value)
        let query = itemQuery(key)
        let updates = [kSecValueData as String: data]
        let updateStatus = SecItemUpdate(query as CFDictionary, updates as CFDictionary)
        if updateStatus == errSecSuccess { return }
        guard updateStatus == errSecItemNotFound else { throw KeychainStoreError.status(updateStatus) }
        var item = query
        item[kSecValueData as String] = data
        item[kSecAttrAccessible as String] = kSecAttrAccessibleWhenUnlockedThisDeviceOnly
        let addStatus = SecItemAdd(item as CFDictionary, nil)
        if addStatus == errSecDuplicateItem {
            let retryStatus = SecItemUpdate(query as CFDictionary, updates as CFDictionary)
            guard retryStatus == errSecSuccess else { throw KeychainStoreError.status(retryStatus) }
        } else if addStatus != errSecSuccess {
            throw KeychainStoreError.status(addStatus)
        }
    }

    func load<T: Decodable>(_ type: T.Type, forKey key: String) throws -> T? {
        var query = itemQuery(key)
        query[kSecReturnData as String] = true
        query[kSecMatchLimit as String] = kSecMatchLimitOne
        var value: CFTypeRef?
        let status = SecItemCopyMatching(query as CFDictionary, &value)
        if status == errSecItemNotFound { return nil }
        guard status == errSecSuccess else { throw KeychainStoreError.status(status) }
        guard let data = value as? Data else { throw KeychainStoreError.unreadableItem }
        return try JSONDecoder().decode(type, from: data)
    }

    func remove(_ key: String) throws {
        let status = SecItemDelete(itemQuery(key) as CFDictionary)
        guard status == errSecSuccess || status == errSecItemNotFound else { throw KeychainStoreError.status(status) }
    }

    func removeAll() throws {
        let query: [String: Any] = [kSecClass as String: kSecClassGenericPassword,
                                    kSecAttrService as String: service,
                                    kSecAttrSynchronizable as String: false]
        let status = SecItemDelete(query as CFDictionary)
        guard status == errSecSuccess || status == errSecItemNotFound else { throw KeychainStoreError.status(status) }
    }

    private func itemQuery(_ key: String) -> [String: Any] {
        [kSecClass as String: kSecClassGenericPassword,
         kSecAttrService as String: service,
         kSecAttrAccount as String: key,
         kSecAttrSynchronizable as String: false]
    }
}

import Foundation
import CommonCrypto
import Security

enum LocalAppPIN {
    private static let key = "app_pin_verifier"
    private static let iterations: UInt32 = 200_000

    static func store(_ pin: String, in keychain: KeychainStore) throws {
        guard (6...12).contains(pin.count), pin.allSatisfy({ $0 >= "0" && $0 <= "9" }) else { throw ClientError.invalidInput("Use a 6 to 12 digit app PIN.") }
        var salt = [UInt8](repeating: 0, count: 16)
        guard SecRandomCopyBytes(kSecRandomDefault, salt.count, &salt) == errSecSuccess else { throw KeychainStoreError.unreadableItem }
        let verifier = try derive(pin, salt: salt)
        try keychain.save(Data(salt + verifier).base64EncodedString(), forKey: key)
    }

    static func isConfigured(in keychain: KeychainStore) -> Bool {
        (try? keychain.load(String.self, forKey: key)) != nil
    }

    static func verify(_ pin: String, in keychain: KeychainStore) -> Bool {
        guard (6...12).contains(pin.count), pin.allSatisfy({ $0 >= "0" && $0 <= "9" }) else { return false }
        let now=Int(Date().timeIntervalSince1970)
        if let blocked=try? keychain.load(Int.self,forKey:"app_pin_blocked_until"),now<blocked { return false }
        guard let stored = try? keychain.load(String.self, forKey: key), let bytes = Data(base64Encoded: stored), bytes.count == 48 else { return false }
        let raw = [UInt8](bytes); let salt = Array(raw.prefix(16)); let expected = Array(raw.suffix(32))
        guard let actual = try? derive(pin, salt: salt) else { return false }
        let valid=zip(expected, actual).reduce(UInt8(0)) { $0 | ($1.0 ^ $1.1) } == 0
        if valid {
            try? keychain.remove("app_pin_failures");try? keychain.remove("app_pin_blocked_until")
        } else {
            let failures=((try? keychain.load(Int.self,forKey:"app_pin_failures")) ?? 0)+1
            if failures>=5 { try? keychain.save(0,forKey:"app_pin_failures");try? keychain.save(now+300,forKey:"app_pin_blocked_until") }
            else { try? keychain.save(failures,forKey:"app_pin_failures") }
        }
        return valid
    }

    private static func derive(_ pin: String, salt: [UInt8]) throws -> [UInt8] {
        let password = Array(pin.utf8CString.dropLast())
        var output = [UInt8](repeating: 0, count: 32)
        let status = password.withUnsafeBufferPointer { pass in
            salt.withUnsafeBufferPointer { saltBytes in
                output.withUnsafeMutableBufferPointer { result in
                    CCKeyDerivationPBKDF(CCPBKDFAlgorithm(kCCPBKDF2), pass.baseAddress, pass.count, saltBytes.baseAddress, saltBytes.count, CCPseudoRandomAlgorithm(kCCPRFHmacAlgSHA256), iterations, result.baseAddress, result.count)
                }
            }
        }
        guard status == kCCSuccess else { throw KeychainStoreError.unreadableItem }
        return output
    }
}

import CryptoKit
import Foundation
import XCTest
@testable import TraceBack

final class PlatformTests: XCTestCase {
    func testLocationValidationRejectsInvalidAndStaleObservations() {
        let now = Date(timeIntervalSince1970: 1_800_000_000)
        func observation(latitude: Double = 18, longitude: Double = 73,
                         accuracy: Double = 25, age: Double = 0) -> LocationObservation {
            LocationObservation(latitude: latitude, longitude: longitude,
                                accuracyMeters: accuracy, observedAt: now.addingTimeInterval(-age),
                                isApproximate: true)
        }
        XCTAssertTrue(observation().isUsable(at: now))
        XCTAssertFalse(observation(latitude: 91).isUsable(at: now))
        XCTAssertFalse(observation(longitude: .nan).isUsable(at: now))
        XCTAssertFalse(observation(accuracy: -1).isUsable(at: now))
        XCTAssertFalse(observation(age: 301).isUsable(at: now))
        XCTAssertFalse(observation(age: -6).isUsable(at: now))
    }

    func testKeyLookupAndSigningDoNotCreateMissingIdentity() throws {
        let key = DeviceIdentityKeychain(alias: "test-" + UUID().uuidString)
        defer { try? key.deleteInstallationKey() }
        XCTAssertThrowsError(try key.publicKeyBase64())
        XCTAssertThrowsError(try key.sign(challenge: "challenge"))
        let first = try key.createInstallationKey()
        XCTAssertEqual(first, try key.publicKeyBase64())
        XCTAssertThrowsError(try key.createInstallationKey())
        XCTAssertEqual(first, try key.publicKeyBase64())
    }

    func testInstallationSignatureIsBoundToChallengeAndKey() throws {
        let key = DeviceIdentityKeychain(alias: "test-" + UUID().uuidString)
        defer { try? key.deleteInstallationKey() }
        let publicKey = try XCTUnwrap(Data(base64Encoded: key.createInstallationKey()))
        let verifier = try P256.Signing.PublicKey(x963Representation: publicKey)
        let signatureData = try XCTUnwrap(Data(base64Encoded: key.sign(challenge: "nonce-one")))
        let signature = try P256.Signing.ECDSASignature(derRepresentation: signatureData)
        XCTAssertTrue(verifier.isValidSignature(signature, for: Data("nonce-one".utf8)))
        XCTAssertFalse(verifier.isValidSignature(signature, for: Data("nonce-two".utf8)))
        try key.deleteInstallationKey()
        XCTAssertThrowsError(try key.sign(challenge: "nonce-one"))
    }

    func testKeychainReplacementAndRemoval() throws {
        let store = KeychainStore(service: "ai.traceback.tests." + UUID().uuidString)
        defer { try? store.removeAll() }
        XCTAssertNil(try store.load(String.self, forKey: "session"))
        try store.save("first", forKey: "session")
        try store.save("second", forKey: "session")
        XCTAssertEqual(try store.load(String.self, forKey: "session"), "second")
        try store.remove("session")
        XCTAssertNil(try store.load(String.self, forKey: "session"))
    }
}

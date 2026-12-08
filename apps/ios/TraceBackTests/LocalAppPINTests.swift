import XCTest
@testable import TraceBack

final class LocalAppPINTests: XCTestCase {
    func testPinVerifierAcceptsCorrectPinAndRejectsWrongPin() throws {
        let vault = KeychainStore(service: "ai.traceback.tests.pin.\(UUID().uuidString)")
        defer { try? vault.removeAll() }
        try LocalAppPIN.store("482915", in: vault)
        XCTAssertTrue(LocalAppPIN.verify("482915", in: vault))
        XCTAssertFalse(LocalAppPIN.verify("482916", in: vault))
    }

    func testPinRequiresSixToTwelveAsciiDigits() throws {
        let vault = KeychainStore(service: "ai.traceback.tests.pin.\(UUID().uuidString)")
        defer { try? vault.removeAll() }
        XCTAssertThrowsError(try LocalAppPIN.store("12345", in: vault))
        XCTAssertThrowsError(try LocalAppPIN.store("１２３４５６", in: vault))
    }
}

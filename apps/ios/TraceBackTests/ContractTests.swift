import XCTest
@testable import TraceBack

final class ContractTests: XCTestCase {
    func testPhoneAndOTPRejectAmbiguousInput() {
        XCTAssertTrue(InputValidation.phone("+919876543210"))
        XCTAssertFalse(InputValidation.phone("9876543210"))
        XCTAssertFalse(InputValidation.phone("+0123456789"))
        XCTAssertFalse(InputValidation.otp("12345"))
        XCTAssertFalse(InputValidation.otp("12345x"))
        XCTAssertTrue(InputValidation.otp("012345"))
    }
    func testTransportRejectsInsecureRemoteOrCredentialURLs() throws {
        XCTAssertThrowsError(try APIConfiguration(rawURL: "http://example.com", allowLocalHTTP: true))
        XCTAssertThrowsError(try APIConfiguration(rawURL: "https://user:pass@example.com"))
        XCTAssertThrowsError(try APIConfiguration(rawURL: "http://localhost:8001"))
        XCTAssertNoThrow(try APIConfiguration(rawURL: "http://localhost:8001", allowLocalHTTP: true))
    }
    func testPassportPreservesServerEvidenceLimits() throws {
        let data = Data(#"{"device_id":"record","label":"Phone","platform":"ios","ownership_epoch":4,"evidence_level":"self_declared","legal_title_verified":false}"#.utf8)
        let passport = try JSONDecoder().decode(DevicePassport.self, from: data)
        XCTAssertEqual(passport.ownershipEpoch, 4)
        XCTAssertFalse(passport.legalTitleVerified)
        XCTAssertEqual(passport.displayRows.last?.value, "Not verified")
    }
}

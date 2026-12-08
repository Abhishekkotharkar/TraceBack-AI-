import Foundation
import XCTest
@testable import TraceBack

private final class SessionProtocol: URLProtocol {
    static let lock = NSLock()
    static var refreshCount = 0
    override class func canInit(with request: URLRequest) -> Bool { true }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }
    override func startLoading() {
        let path = request.url!.path
        let code: Int
        let payload: String
        if path.hasSuffix("/auth/refresh") {
            Self.lock.lock(); Self.refreshCount += 1; Self.lock.unlock()
            code = 200
            payload = #"{"user_id":"owner","access_token":"new-access","refresh_token":"new-refresh"}"#
        } else if request.value(forHTTPHeaderField: "Authorization") == "Bearer new-access" {
            code = 200; payload = "[]"
        } else { code = 401; payload = "{}" }
        let response = HTTPURLResponse(url: request.url!, statusCode: code, httpVersion: nil, headerFields: ["Content-Type": "application/json"])!
        client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
        client?.urlProtocol(self, didLoad: Data(payload.utf8))
        client?.urlProtocolDidFinishLoading(self)
    }
    override func stopLoading() {}
}

final class SessionRotationTests: XCTestCase {
    func testUnauthorizedRequestRotatesAndRetriesWithNewAccessToken() async throws {
        let configuration = URLSessionConfiguration.ephemeral
        configuration.protocolClasses = [SessionProtocol.self]
        SessionProtocol.refreshCount = 0
        let transport = URLSession(configuration: configuration)
        defer { transport.invalidateAndCancel() }
        let client = APIClient(configuration: try APIConfiguration(rawURL: "https://test.invalid"),
            vault: KeychainStore(service: UUID().uuidString),
            session: AuthSession(userID: "owner", accessToken: "old-access", refreshToken: "old-refresh"),
            transport: transport, persist: false)
        let devices = try await client.devices()
        let current = await client.currentSession()
        XCTAssertTrue(devices.isEmpty)
        XCTAssertEqual(current?.refreshToken, "new-refresh")
        XCTAssertEqual(SessionProtocol.refreshCount, 1)
        try await client.clearSession()
        do { _ = try await client.devices(); XCTFail("Logged-out requests must fail before transport") }
        catch { XCTAssertEqual(error as? ClientError, .unauthorized) }
    }
}

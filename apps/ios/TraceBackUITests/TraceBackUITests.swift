import XCTest

final class TraceBackUITests: XCTestCase {
    private var app: XCUIApplication!

    override func setUpWithError() throws {
        continueAfterFailure = false
        app = XCUIApplication()
        app.launchArguments += ["--uitesting"]
        app.launch()
    }

    func testOnboardingOpensPhoneSignInWithoutPermissions() {
        let start = app.buttons["onboarding.continue"]
        XCTAssertTrue(start.waitForExistence(timeout: 5))
        start.tap()
        XCTAssertTrue(app.textFields["auth.phone"].waitForExistence(timeout: 3))
        XCTAssertTrue(app.buttons["auth.sendOTP"].exists)
        XCTAssertFalse(app.alerts.firstMatch.exists)
    }

    func testInvalidPhoneIsRejectedBeforeRequest() {
        app.buttons["onboarding.continue"].tap()
        let field = app.textFields["auth.phone"]
        XCTAssertTrue(field.waitForExistence(timeout: 3))
        field.tap()
        field.typeText("123")
        app.buttons["auth.sendOTP"].tap()
        let validation = app.staticTexts.matching(NSPredicate(format: "label CONTAINS[c] %@", "international format")).firstMatch
        XCTAssertTrue(validation.waitForExistence(timeout: 3))
        XCTAssertFalse(app.textFields["auth.code"].exists)
    }

    func testRecoveryRequiresPreviouslySavedCode() {
        app.buttons["onboarding.continue"].tap()
        let recovery = app.buttons["route.accountRecovery"]
        if !recovery.isHittable { app.swipeUp() }
        XCTAssertTrue(recovery.waitForExistence(timeout: 3))
        recovery.tap()
        XCTAssertTrue(app.secureTextFields["recovery.code"].waitForExistence(timeout: 3))
        app.buttons["recovery.submit"].tap()
        let validation = app.staticTexts.matching(NSPredicate(format: "label CONTAINS[c] %@", "saved recovery code")).firstMatch
        XCTAssertTrue(validation.waitForExistence(timeout: 3))
    }
}

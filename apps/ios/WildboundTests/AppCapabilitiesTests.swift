import XCTest
@testable import WildboundApp

final class AppCapabilitiesTests: XCTestCase {
    func testLimitedPlaytestHidesUnavailableHealthImport() {
        XCTAssertFalse(AppCapabilities.healthImportAvailable(info: [
            "WildboundHealthImportEnabled": false
        ]))
        XCTAssertTrue(AppCapabilities.healthImportAvailable(info: [:]))
        XCTAssertTrue(AppCapabilities.healthImportAvailable(info: [
            "WildboundHealthImportEnabled": true
        ]))
    }
}

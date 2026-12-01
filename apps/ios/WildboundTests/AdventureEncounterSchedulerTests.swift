import XCTest
@testable import WildboundApp

final class AdventureEncounterSchedulerTests: XCTestCase {
    func testBundledCatalogMatchesPythonReferenceAndSuppressesUnsafeMoments() throws {
        let scheduler = try AdventureEncounterScheduler.bundled()
        let session = try XCTUnwrap(UUID(uuidString: "11111111-1111-1111-1111-111111111111"))
        let pet = try XCTUnwrap(UUID(uuidString: "22222222-2222-2222-2222-222222222222"))
        var history: [OutingEncounter] = []
        XCTAssertNil(scheduler.choose(sessionID: session, petID: pet, activity: "walk",
                                      elapsed: 299, beatIndex: 4, history: history))
        for (elapsed, expected) in [(300, "quiet_companion"), (780, "leaf_rustle"),
                                    (1260, "moss_trail"), (1740, "quiet_companion")] {
            let choice = scheduler.choose(sessionID: session, petID: pet, activity: "walk",
                                          elapsed: elapsed, beatIndex: elapsed / 60,
                                          history: history)
            XCTAssertEqual(choice?.id, expected)
            history.append(OutingEncounter(id: expected, elapsedSeconds: elapsed,
                                           beatIndex: elapsed / 60))
        }
        XCTAssertNil(scheduler.choose(sessionID: session, petID: pet, activity: "walk",
                                      elapsed: 2220, beatIndex: 37, history: history))
        XCTAssertNil(scheduler.choose(sessionID: session, petID: pet, activity: "run",
                                      elapsed: 300, beatIndex: 5, history: [], phase: "moving"))
        XCTAssertNil(scheduler.choose(sessionID: session, petID: pet, activity: "walk",
                                      elapsed: 300, beatIndex: 5, history: [], foreground: false))
        XCTAssertNil(scheduler.choose(sessionID: session, petID: pet, activity: "walk",
                                      elapsed: 300, beatIndex: 5, history: [],
                                      safeToInterrupt: false))
    }

    func testEncounterUsesDeviceLanguageAndKeepsFictionExplicit() throws {
        let scheduler = try AdventureEncounterScheduler.bundled()
        let encounter = try XCTUnwrap(scheduler.event(id: "leaf_rustle"))
        XCTAssertTrue(encounter.line(for: Locale(identifier: "zh-Hans")).contains("想象"))
        XCTAssertTrue(encounter.fiction(for: Locale(identifier: "zh-Hans")).contains("想象"))
        XCTAssertTrue(encounter.line(for: Locale(identifier: "en-US")).contains("imagine"))
        XCTAssertTrue(encounter.fiction(for: Locale(identifier: "en-US")).contains("imagined"))
        XCTAssertEqual(encounter.line(for: Locale(identifier: "fr-FR")), encounter.lineEn)
    }
}

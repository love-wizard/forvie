import Foundation
import XCTest
@testable import WildboundApp

final class ActivityIntervalMatcherTests: XCTestCase {
    private func event(id: UUID = UUID(), petID: UUID, kind: String = "walk",
                       start: TimeInterval, end: TimeInterval) -> ActivityEvent {
        ActivityEvent(eventID: id, petID: petID, sourceType: .userReport,
                      activityType: kind,
                      startedAt: Date(timeIntervalSince1970: start),
                      endedAt: Date(timeIntervalSince1970: end),
                      dedupKey: "manual:\(id.uuidString)", consentVersion: 0)
    }

    func testOnlyStronglyOverlappingSameTypeIntervalsMatch() {
        let petID = UUID()
        let first = event(petID: petID, start: 0, end: 1800)
        XCTAssertTrue(ActivityIntervalMatcher.isSameActivity(
            first, event(petID: petID, start: 60, end: 1860)))
        XCTAssertFalse(ActivityIntervalMatcher.isSameActivity(
            first, event(petID: petID, start: 660, end: 2460)))
        XCTAssertFalse(ActivityIntervalMatcher.isSameActivity(
            first, event(petID: petID, kind: "run", start: 0, end: 1800)))
        XCTAssertFalse(ActivityIntervalMatcher.isSameActivity(
            first, event(petID: UUID(), start: 0, end: 1800)))
        XCTAssertFalse(ActivityIntervalMatcher.isSameActivity(first, first))
    }
}

import Foundation
import XCTest
@testable import WildboundApp

final class HealthWorkoutSourceTests: XCTestCase {
    func testNormalizerKeepsOnlySupportedLongEnoughWorkouts() {
        let petID = UUID()
        let sampleID = UUID()
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        let walk = WorkoutSummary(sampleID: sampleID, activityType: "walk",
                                  startedAt: start,
                                  endedAt: start.addingTimeInterval(30 * 60))
        let event = WorkoutNormalizer.event(from: walk, petID: petID)
        XCTAssertEqual(event?.eventID, sampleID)
        XCTAssertEqual(event?.petID, petID)
        XCTAssertEqual(event?.sourceType, .verifiedActivity)
        XCTAssertEqual(event?.dedupKey, "healthkit:\(sampleID.uuidString)")
        XCTAssertEqual(event?.consentVersion, 1)

        let short = WorkoutSummary(sampleID: UUID(), activityType: "run",
                                   startedAt: start,
                                   endedAt: start.addingTimeInterval(14 * 60))
        XCTAssertNil(WorkoutNormalizer.event(from: short, petID: petID))
        let unsupported = WorkoutSummary(sampleID: UUID(), activityType: "swim",
                                         startedAt: start,
                                         endedAt: start.addingTimeInterval(30 * 60))
        XCTAssertNil(WorkoutNormalizer.event(from: unsupported, petID: petID))
    }
}

import Foundation
import XCTest
@testable import WildboundApp

final class AdventureStoryTests: XCTestCase {
    private func activity(petID: UUID, id: UUID = UUID(),
                          start: TimeInterval, kind: String = "hike") -> ActivityEvent {
        ActivityEvent(eventID: id, petID: petID, sourceType: .userReport,
                      activityType: kind, startedAt: Date(timeIntervalSince1970: start),
                      endedAt: Date(timeIntervalSince1970: start + 1800),
                      dedupKey: "manual:\(id.uuidString)", consentVersion: 0)
    }

    func testRecapKeepsReportedActivitySeparateFromImaginedScene() {
        let id = UUID(uuidString: "11111111-1111-1111-1111-111111111111")!
        let event = ActivityEvent(eventID: id, petID: UUID(), sourceType: .userReport,
                                  activityType: "walk",
                                  startedAt: Date(timeIntervalSince1970: 0),
                                  endedAt: Date(timeIntervalSince1970: 1800),
                                  dedupKey: "manual:\(id.uuidString)", consentVersion: 0)
        let first = AdventureStory.make(for: event)
        let second = AdventureStory.make(for: event)
        XCTAssertEqual(first.fact, "You reported a 30-minute walk.")
        XCTAssertEqual(first.fiction, second.fiction)
        XCTAssertEqual(first.spokenLine, second.spokenLine)
        XCTAssertTrue(first.spokenLine.hasPrefix("Imagine this with me."))
        XCTAssertLessThan(first.spokenLine.count, 110)
        XCTAssertFalse(first.spokenLine.contains("Apple Health"))
        XCTAssertTrue(first.fiction.contains("imagined forest"))
        XCTAssertFalse(first.fact.contains("forest"))
    }

    func testHealthFactDoesNotClaimOutdoorLocation() {
        let event = ActivityEvent(eventID: UUID(), petID: UUID(),
                                  sourceType: .verifiedActivity, activityType: "run",
                                  startedAt: Date(timeIntervalSince1970: 0),
                                  endedAt: Date(timeIntervalSince1970: 1800),
                                  dedupKey: "healthkit:sample", consentVersion: 1)
        let story = AdventureStory.make(for: event)
        XCTAssertEqual(story.fact, "An Apple Health workout records a 30-minute run.")
        XCTAssertFalse(story.fact.contains("forest"))
        XCTAssertTrue(story.spokenLine.hasPrefix("Imagine this with me."))
        XCTAssertFalse(story.spokenLine.contains("30-minute"))
    }

    func testLaterAdventureRecallsOnlySavedEarlierFiction() throws {
        let petID = UUID()
        let first = activity(petID: petID, start: 0)
        let next = activity(petID: petID, start: 100_000, kind: "walk")
        let saved = AdventureStory.make(for: first)
        let memory = BasicMemory(memoryID: UUID(), petID: petID,
                                 sourceType: .fictionalEvent,
                                 sourceRef: first.eventID.uuidString,
                                 content: saved.fiction, consentVersion: 0,
                                 createdAt: Date(timeIntervalSince1970: 2_000))
        let story = AdventureStory.make(for: next, activities: [first, next],
                                        memories: [memory])
        XCTAssertEqual(story.fact, "You reported a 30-minute walk.")
        let continuity = try XCTUnwrap(story.continuity)
        XCTAssertTrue(continuity.contains(saved.clue))
        XCTAssertTrue(continuity.contains("imagined forest"))
        XCTAssertTrue(story.spokenLine.contains(saved.clue))
        XCTAssertLessThan(story.spokenLine.count, 110)
        XCTAssertEqual(story.fiction, AdventureStory.make(for: next).fiction)
        XCTAssertNil(AdventureStory.make(for: next, activities: [first, next],
                                         memories: []).continuity)
    }

    func testDeletedUnconfirmedOrFutureMemoryCannotBecomeAClue() {
        let petID = UUID()
        let first = activity(petID: petID, start: 0)
        let next = activity(petID: petID, start: 100_000)
        let base = BasicMemory(memoryID: UUID(), petID: petID,
                               sourceType: .fictionalEvent,
                               sourceRef: first.eventID.uuidString,
                               content: AdventureStory.make(for: first).fiction,
                               consentVersion: 0,
                               createdAt: Date(timeIntervalSince1970: 2_000))
        func clue(_ memory: BasicMemory) -> String? {
            AdventureStory.make(for: next, activities: [first, next],
                                memories: [memory]).continuity
        }
        XCTAssertNil(AdventureStory.make(for: next, activities: [first, next],
                                         memories: []).continuity) // deleted
        XCTAssertNotNil(clue(base))
        XCTAssertNil(clue(BasicMemory(memoryID: base.memoryID, petID: UUID(),
                                      sourceType: base.sourceType, sourceRef: base.sourceRef,
                                      content: base.content, consentVersion: 0,
                                      createdAt: base.createdAt)))
        XCTAssertNil(clue(BasicMemory(memoryID: base.memoryID, petID: petID,
                                      sourceType: .userReport, sourceRef: base.sourceRef,
                                      content: base.content, consentVersion: 0,
                                      createdAt: base.createdAt)))
        XCTAssertNil(clue(BasicMemory(memoryID: base.memoryID, petID: petID,
                                      sourceType: .fictionalEvent, sourceRef: base.sourceRef,
                                      content: "A real mountain was found", consentVersion: 0,
                                      createdAt: base.createdAt)))
        XCTAssertNil(clue(BasicMemory(memoryID: base.memoryID, petID: petID,
                                      sourceType: .fictionalEvent, sourceRef: base.sourceRef,
                                      content: base.content, consentVersion: 0,
                                      createdAt: next.startedAt.addingTimeInterval(1))))
    }
}

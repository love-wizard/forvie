import Foundation
import XCTest
@testable import WildboundApp

@MainActor
final class WidgetSnapshotTests: XCTestCase {
    private func temporaryDirectory() -> URL {
        FileManager.default.temporaryDirectory
            .appendingPathComponent("WildboundWidgetTests-\(UUID().uuidString)",
                                isDirectory: true)
    }

    func testWidgetTracksTheSamePetAndOnlyRefreshesForVisibleState() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let widgetStore = WidgetSnapshotStore(directory: directory.appendingPathComponent("group"))
        let now = Date(timeIntervalSince1970: 1_800_000_000)
        var reloadCount = 0
        let publisher = WidgetSnapshotPublisher(store: widgetStore,
                                                now: { now },
                                                reload: { reloadCount += 1 })
        let petStore = LocalPetStore(directory: directory.appendingPathComponent("private"),
                                     widgetPublisher: publisher)
        let identity = try petStore.createDemoIdentity()
        let initial = try XCTUnwrap(widgetStore.read())
        XCTAssertEqual(initial.petID, identity.petID)
        XCTAssertEqual(initial.assetVersion, identity.assetVersion)
        XCTAssertEqual(initial.poseID, "resting")
        XCTAssertEqual(initial.stateVersion, 1)
        XCTAssertEqual(reloadCount, 1)
        _ = try petStore.createDemoIdentity()
        XCTAssertEqual(reloadCount, 1)

        let eventID = UUID()
        let activity = ActivityEvent(eventID: eventID, petID: identity.petID,
                                     sourceType: .userReport, activityType: "walk",
                                     startedAt: now.addingTimeInterval(-1800), endedAt: now,
                                     dedupKey: "manual:\(eventID.uuidString)", consentVersion: 0)
        XCTAssertTrue(try petStore.recordManualAdventure(activity))
        let afterActivity = try XCTUnwrap(widgetStore.read())
        XCTAssertEqual(afterActivity.petID, identity.petID)
        XCTAssertEqual(afterActivity.poseID, "curious")
        XCTAssertEqual(afterActivity.stateVersion, 3)
        XCTAssertEqual(reloadCount, 2)

        let memory = BasicMemory(memoryID: UUID(), petID: identity.petID,
                                 sourceType: .fictionalEvent,
                                 sourceRef: eventID.uuidString,
                                 content: "An imagined forest", consentVersion: 0,
                                 createdAt: now)
        XCTAssertTrue(try petStore.recordMemory(memory))
        XCTAssertEqual(reloadCount, 2)
        let json = try String(contentsOf: widgetStore.directory
            .appendingPathComponent(WidgetSnapshot.fileName), encoding: .utf8)
        XCTAssertFalse(json.contains("activity_events"))
        XCTAssertFalse(json.contains("basic_memories"))
        XCTAssertFalse(json.contains("health"))
        try publisher.clear()
        XCTAssertNil(widgetStore.read())
        XCTAssertEqual(reloadCount, 3)
        try publisher.clear()
        XCTAssertEqual(reloadCount, 3)
    }

    func testOldAndInvalidSnapshotsNeverPretendToBeFresh() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = WidgetSnapshotStore(directory: directory)
        let now = Date(timeIntervalSince1970: 1_800_000_000)
        let snapshot = WidgetSnapshot(petID: UUID(), assetVersion: "forest-spirit-v1",
                                      poseID: "resting", stateVersion: 1,
                                      snapshotTime: now.addingTimeInterval(-25 * 60 * 60))
        try store.write(snapshot)
        XCTAssertEqual(store.read()?.petID, snapshot.petID)
        XCTAssertTrue(try XCTUnwrap(store.read()).isStale(at: now))
        XCTAssertFalse(snapshot.usesForestSpiritIllustration)
        XCTAssertTrue(WidgetSnapshot(petID: snapshot.petID,
                                     assetVersion: WidgetSnapshot.forestSpiritAssetVersion,
                                     poseID: "resting", stateVersion: 1,
                                     snapshotTime: now).usesForestSpiritIllustration)
        XCTAssertEqual(WidgetSnapshot.openURL.absoluteString, "wildbound://companion")

        try Data("{\"state_version\":0}".utf8).write(
            to: directory.appendingPathComponent(WidgetSnapshot.fileName), options: .atomic)
        XCTAssertNil(store.read())
    }
}

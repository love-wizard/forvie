import Foundation
import XCTest
@testable import WildboundApp

@MainActor
final class CloudMemoryRecoveryTests: XCTestCase {
    private func directory() -> URL {
        FileManager.default.temporaryDirectory
            .appendingPathComponent("WildboundMemoryRecovery-\(UUID())", isDirectory: true)
    }

    private func bundle(for petID: UUID) -> CompanionCloudMemoryBundle {
        let eventID = UUID()
        let now = Date(timeIntervalSince1970: 1_796_000_000)
        return CompanionCloudMemoryBundle(
            schemaVersion: 1, petID: petID, consentVersion: 2,
            activities: [ActivityEvent(
                eventID: eventID, petID: petID, sourceType: .userReport,
                activityType: "walk", startedAt: now.addingTimeInterval(-1800),
                endedAt: now, dedupKey: "cloud-recovery:\(eventID)",
                consentVersion: 1)],
            memories: [CloudMemorySnippet(
                memoryID: UUID(), petID: petID, sourceType: "user_report",
                sourceRef: eventID, content: "We walked together",
                userConfirmed: true, consentVersion: 2)])
    }

    func testConfirmedImportKeepsProvenanceWithoutMintingGrowthAndReconnectsCloudIDs() throws {
        let folder = directory()
        defer { try? FileManager.default.removeItem(at: folder) }
        let store = LocalPetStore(directory: folder)
        let petID = try store.createDemoIdentity().petID
        let accountID = UUID()
        let cloud = CompanionCloudConnectionStore(directory: folder)
        try cloud.recordAcceptedClaim(.init(accountID: accountID,
                                            petID: petID, syncConsentVersion: 1))
        let recovered = bundle(for: petID)
        XCTAssertThrowsError(try store.importSharedCloudMemories(
            recovered, confirmedByUser: false))
        XCTAssertTrue(try store.snapshot().basicMemories.isEmpty)
        XCTAssertEqual(try store.importSharedCloudMemories(
            recovered, confirmedByUser: true), 1)
        let snapshot = try LocalPetStore(directory: folder).snapshot()
        XCTAssertEqual(snapshot.activityEvents.map(\.eventID),
                       recovered.activities.map(\.eventID))
        XCTAssertEqual(snapshot.basicMemories.map(\.memoryID),
                       recovered.memories.map(\.memoryID))
        XCTAssertTrue(snapshot.growthEvents.isEmpty)
        XCTAssertEqual(snapshot.basicMemories[0].sourceType, .userReport)
        XCTAssertEqual(snapshot.basicMemories[0].sourceRef,
                       recovered.activities[0].eventID.uuidString)

        let memoryState = CompanionCloudMemoryStore(directory: folder)
        XCTAssertThrowsError(try memoryState.acceptRecoveredBundle(
            recovered, accountID: accountID, confirmedByUser: false,
            petStore: store))
        try memoryState.acceptRecoveredBundle(recovered, accountID: accountID,
                                              confirmedByUser: true, petStore: store)
        XCTAssertEqual(try memoryState.activeGrant()?.consentVersion, 2)
        XCTAssertEqual(try memoryState.uploadedLocalMemoryID(
            for: recovered.memories[0].memoryID, accountID: accountID,
            petID: petID), recovered.memories[0].memoryID)
        XCTAssertEqual(try store.importSharedCloudMemories(
            recovered, confirmedByUser: true), 0)
        try memoryState.acceptRecoveredBundle(recovered, accountID: accountID,
                                              confirmedByUser: true, petStore: store)
        XCTAssertEqual(try memoryState.uploadedMemoryIDs().count, 1)
    }

    func testInvalidSourceOrLocalConflictCannotPartiallyImport() throws {
        let folder = directory()
        defer { try? FileManager.default.removeItem(at: folder) }
        let store = LocalPetStore(directory: folder)
        let petID = try store.createDemoIdentity().petID
        let valid = bundle(for: petID)
        let invalid = CompanionCloudMemoryBundle(
            schemaVersion: 1, petID: petID, consentVersion: 2,
            activities: valid.activities,
            memories: [CloudMemorySnippet(
                memoryID: valid.memories[0].memoryID, petID: petID,
                sourceType: "user_report", sourceRef: UUID(),
                content: "No source", userConfirmed: true, consentVersion: 2)])
        XCTAssertThrowsError(try store.importSharedCloudMemories(
            invalid, confirmedByUser: true))
        XCTAssertTrue(try store.snapshot().activityEvents.isEmpty)
        XCTAssertTrue(try store.snapshot().basicMemories.isEmpty)

        _ = try store.recordActivity(valid.activities[0])
        _ = try store.recordMemory(BasicMemory(
            memoryID: valid.memories[0].memoryID, petID: petID,
            sourceType: .userReport,
            sourceRef: valid.activities[0].eventID.uuidString,
            content: "Locally corrected", consentVersion: 2,
            createdAt: Date()))
        XCTAssertThrowsError(try store.importSharedCloudMemories(
            valid, confirmedByUser: true))
        XCTAssertEqual(try store.snapshot().basicMemories[0].content,
                       "Locally corrected")
    }
}

import Foundation
import XCTest
@testable import WildboundApp

@MainActor
final class CompanionCloudMemoryStoreTests: XCTestCase {
    private func fixture() throws -> (URL, LocalPetStore, CompanionCloudMemoryStore,
                                      CompanionAccountSession, BasicMemory) {
        let folder = FileManager.default.temporaryDirectory
            .appendingPathComponent("WildboundCloudMemory-\(UUID())", isDirectory: true)
        let petStore = LocalPetStore(directory: folder)
        let petID = try petStore.createDemoIdentity().petID
        let activity = ActivityEvent(
            eventID: UUID(), petID: petID, sourceType: .userReport,
            activityType: "walk", startedAt: Date().addingTimeInterval(-1800),
            endedAt: Date(), dedupKey: "manual:\(UUID())", consentVersion: 0)
        try petStore.recordActivity(activity)
        let memory = BasicMemory(
            memoryID: UUID(), petID: petID, sourceType: .userReport,
            sourceRef: activity.eventID.uuidString, content: "A quiet walk",
            consentVersion: 0, createdAt: Date())
        try petStore.recordMemory(memory)
        let account = CompanionAccountSession(
            accountID: UUID(), bearerToken: "test-session",
            expiresAt: Date().addingTimeInterval(3600),
            baseURL: URL(string: "https://api.example.test")!)
        try CompanionCloudConnectionStore(directory: folder).recordAcceptedClaim(
            .init(accountID: account.accountID, petID: petID, syncConsentVersion: 1))
        let cloud = CompanionCloudMemoryStore(directory: folder)
        try cloud.recordAcceptedGrant(.init(accountID: account.accountID,
                                            petID: petID, consentVersion: 1))
        return (folder, petStore, cloud, account, memory)
    }

    func testLocalMemoryDeleteQueuesCloudDeleteBeforeErasingText() async throws {
        let (folder, petStore, cloud, account, memory) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        try cloud.prepareUpload(memory, cloudMemoryID: memory.memoryID)
        try cloud.confirmUpload(memory.memoryID, petStore: petStore)
        XCTAssertEqual(try cloud.uploadedMemoryIDs(), [memory.memoryID])

        try petStore.deleteMemory(id: memory.memoryID)
        XCTAssertTrue(try petStore.snapshot().basicMemories.isEmpty)
        XCTAssertEqual(try cloud.pendingDeletionIDs(), [memory.memoryID])
        let state = try Data(contentsOf: folder.appendingPathComponent("cloud-memory-state.json"))
        XCTAssertFalse(String(decoding: state, as: UTF8.self).contains(memory.content))
        do {
            _ = try await cloud.retryPendingDeletion(account: account) { _, _, _ in
                throw URLError(.notConnectedToInternet)
            }
            XCTFail("Offline delete should remain queued")
        } catch is URLError { }
        XCTAssertEqual(try cloud.pendingDeletionIDs(), [memory.memoryID])
        let completed = try await cloud.retryPendingDeletion(account: account) {
            memoryID, petID, access in
            XCTAssertEqual(memoryID, memory.memoryID)
            XCTAssertEqual(petID, memory.petID)
            XCTAssertEqual(access.bearerToken, "test-session")
            return false
        }
        XCTAssertEqual(completed, 1)
        XCTAssertTrue(try cloud.pendingDeletionIDs().isEmpty)
    }

    func testEditDuringUploadLeavesCleanupQueued() async throws {
        let (folder, petStore, cloud, account, memory) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        try cloud.prepareUpload(memory, cloudMemoryID: memory.memoryID)
        try petStore.updateMemory(id: memory.memoryID, content: "A corrected walk")
        let inFlight = try await cloud.retryPendingDeletion(account: account) { _, _, _ in
            XCTFail("An active upload must not be deleted before it finishes")
            return true
        }
        XCTAssertEqual(inFlight, 0)
        do {
            try cloud.confirmUpload(memory.memoryID, petStore: petStore)
            XCTFail("An edited local memory must not be marked uploaded")
        } catch CompanionCloudMemoryError.localMemoryChanged { }
        XCTAssertEqual(try cloud.pendingDeletionIDs(), [memory.memoryID])
        _ = try await cloud.retryPendingDeletion(account: account) { _, _, _ in true }
        XCTAssertTrue(try cloud.pendingDeletionIDs().isEmpty)
        XCTAssertEqual(try petStore.snapshot().basicMemories.first?.content,
                       "A corrected walk")
        let edited = try XCTUnwrap(petStore.snapshot().basicMemories.first)
        let newCloudID = try cloud.prepareUpload(edited)
        XCTAssertNotEqual(newCloudID, memory.memoryID)
        try cloud.confirmUpload(memory.memoryID, petStore: petStore)
        XCTAssertEqual(try cloud.uploadedMemoryIDs(), [memory.memoryID])
    }

    func testWholePetDeleteAcknowledgmentClearsMemoryTracking() async throws {
        let (folder, petStore, cloud, account, memory) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        try cloud.prepareUpload(memory, cloudMemoryID: memory.memoryID)
        try cloud.confirmUpload(memory.memoryID, petStore: petStore)
        try petStore.deleteAllLocalData()
        let connection = CompanionCloudConnectionStore(directory: folder)
        _ = try await connection.retryPendingDeletion(account: account) { _, _ in true }
        XCTAssertTrue(try cloud.uploadedMemoryIDs().isEmpty)
        XCTAssertTrue(try cloud.pendingDeletionIDs().isEmpty)
        XCTAssertNil(try petStore.snapshot().identity)
    }

    func testFailedUploadStageCanBeDeletedAfterRequestEnds() async throws {
        let (folder, _, cloud, account, memory) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        try cloud.prepareUpload(memory, cloudMemoryID: memory.memoryID)
        cloud.abandonUpload(memory.memoryID)
        _ = try await cloud.retryPendingDeletion(account: account) { _, _, _ in false }
        XCTAssertTrue(try cloud.pendingDeletionIDs().isEmpty)
        XCTAssertTrue(try cloud.uploadedMemoryIDs().isEmpty)
    }

    func testMemoryConsentWithdrawalKeepsLocalMemoryAndBlocksNewUpload() async throws {
        let (folder, petStore, cloud, account, memory) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        try cloud.prepareUpload(memory, cloudMemoryID: memory.memoryID)
        try cloud.confirmUpload(memory.memoryID, petStore: petStore)
        try cloud.withdrawConsent()
        XCTAssertNil(try cloud.activeGrant())
        XCTAssertNotNil(try cloud.pendingRevoke())
        XCTAssertThrowsError(try cloud.prepareUpload(memory)) { error in
            XCTAssertEqual(error as? CompanionCloudMemoryError, .missingMemoryConsent)
        }
        do {
            _ = try await cloud.retryPendingRevoke(account: account) { _, _ in
                throw URLError(.notConnectedToInternet)
            }
            XCTFail("Offline revocation must remain queued")
        } catch is URLError { }
        XCTAssertNotNil(try cloud.pendingRevoke())
        let completed = try await cloud.retryPendingRevoke(account: account) { petID, _ in
            XCTAssertEqual(petID, memory.petID)
            return 1
        }
        XCTAssertTrue(completed)
        XCTAssertNil(try cloud.pendingRevoke())
        XCTAssertTrue(try cloud.uploadedMemoryIDs().isEmpty)
        XCTAssertEqual(try cloud.nextConsentVersion(for: memory.petID), 2)
        try cloud.recordAcceptedGrant(.init(accountID: account.accountID,
                                            petID: memory.petID, consentVersion: 2))
        XCTAssertEqual(try cloud.activeGrant()?.consentVersion, 2)
        XCTAssertEqual(try petStore.snapshot().basicMemories.first?.memoryID,
                       memory.memoryID)
    }

    func testIdentityClaimAloneCannotStageMemoryUpload() throws {
        let (folder, _, cloud, _, memory) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        try cloud.withdrawConsent()
        XCTAssertThrowsError(try cloud.prepareUpload(memory)) { error in
            XCTAssertEqual(error as? CompanionCloudMemoryError, .missingMemoryConsent)
        }
    }

    func testCloudReferenceResolvesOnlyWhileCurrentCopyIsShared() throws {
        let (folder, petStore, cloud, account, memory) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        let cloudID = UUID()
        XCTAssertNil(try cloud.uploadedLocalMemoryID(
            for: cloudID, accountID: account.accountID, petID: memory.petID))
        try cloud.prepareUpload(memory, cloudMemoryID: cloudID)
        XCTAssertNil(try cloud.uploadedLocalMemoryID(
            for: cloudID, accountID: account.accountID, petID: memory.petID))
        try cloud.confirmUpload(memory.memoryID, petStore: petStore)
        XCTAssertEqual(try cloud.uploadedLocalMemoryID(
            for: cloudID, accountID: account.accountID, petID: memory.petID),
                       memory.memoryID)
        XCTAssertNil(try cloud.uploadedLocalMemoryID(
            for: cloudID, accountID: UUID(), petID: memory.petID))
        try petStore.updateMemory(id: memory.memoryID, content: "A corrected walk")
        XCTAssertNil(try cloud.uploadedLocalMemoryID(
            for: cloudID, accountID: account.accountID, petID: memory.petID))
    }

    func testSharedReportDeleteRetriesBothCloudObjectsInOrder() async throws {
        let (folder, petStore, cloud, account, memory) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        let localEventID = try XCTUnwrap(UUID(uuidString: memory.sourceRef))
        let cloudEventID = UUID()
        let cloudID = UUID()
        try cloud.prepareUpload(memory, cloudMemoryID: cloudID,
                                localActivityID: localEventID,
                                cloudActivityID: cloudEventID)
        try cloud.confirmUpload(memory.memoryID, petStore: petStore)
        XCTAssertEqual(try cloud.uploadedCloudActivityID(
            for: localEventID, accountID: account.accountID, petID: memory.petID),
                       cloudEventID)
        try petStore.deleteMemory(id: memory.memoryID)
        var calls: [String] = []
        do {
            _ = try await cloud.retryPendingDeletion(account: account,
                deleteActivity: { _, _, _ in
                    calls.append("activity")
                    throw URLError(.notConnectedToInternet)
                }) { _, _, _ in
                    calls.append("memory")
                    return true
                }
            XCTFail("The activity delete must remain queued after a network error")
        } catch is URLError { }
        XCTAssertEqual(calls, ["memory", "activity"])
        XCTAssertEqual(try cloud.pendingDeletionIDs(), [cloudID])
        _ = try await cloud.retryPendingDeletion(account: account,
            deleteActivity: { eventID, petID, _ in
                XCTAssertEqual(eventID, cloudEventID)
                XCTAssertEqual(petID, memory.petID)
                return false
            }) { memoryID, _, _ in
                XCTAssertEqual(memoryID, cloudID)
                return false
            }
        XCTAssertTrue(try cloud.pendingDeletionIDs().isEmpty)
    }

    func testMemoryConsentWithdrawalAlsoDeletesSharedReport() async throws {
        let (folder, petStore, cloud, account, memory) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        let localEventID = try XCTUnwrap(UUID(uuidString: memory.sourceRef))
        let cloudEventID = UUID()
        try cloud.prepareUpload(memory, cloudMemoryID: UUID(),
                                localActivityID: localEventID,
                                cloudActivityID: cloudEventID)
        try cloud.confirmUpload(memory.memoryID, petStore: petStore)
        try cloud.withdrawConsent()
        var calls: [String] = []
        let finished = try await cloud.retryPendingRevoke(account: account,
            deleteActivity: { eventID, _, _ in
                XCTAssertEqual(eventID, cloudEventID)
                calls.append("activity")
                return true
            }) { _, _ in
                calls.append("revoke")
                return 1
            }
        XCTAssertTrue(finished)
        XCTAssertEqual(calls, ["revoke", "activity"])
        XCTAssertNil(try cloud.pendingRevoke())
        XCTAssertEqual(try petStore.snapshot().basicMemories, [memory])
    }
}

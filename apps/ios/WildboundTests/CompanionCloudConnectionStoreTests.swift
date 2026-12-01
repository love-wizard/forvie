import Foundation
import XCTest
@testable import WildboundApp

@MainActor
final class CompanionCloudConnectionStoreTests: XCTestCase {
    private func directory() -> URL {
        FileManager.default.temporaryDirectory
            .appendingPathComponent("WildboundCloudConnection-\(UUID())", isDirectory: true)
    }

    private func account(_ accountID: UUID) -> CompanionAccountSession {
        CompanionAccountSession(accountID: accountID, bearerToken: "session-secret",
                                expiresAt: Date().addingTimeInterval(3600),
                                baseURL: URL(string: "https://api.example.test")!)
    }

    func testClaimMovesToDurableDeletionQueueBeforeLocalPetIsRemoved() throws {
        let folder = directory()
        defer { try? FileManager.default.removeItem(at: folder) }
        let petStore = LocalPetStore(directory: folder)
        let oldPet = try petStore.createDemoIdentity().petID
        let cloud = CompanionCloudConnectionStore(directory: folder)
        let claim = CompanionCloudConnectionStore.Claim(
            accountID: UUID(), petID: oldPet, syncConsentVersion: 1)
        try cloud.recordAcceptedClaim(claim)
        try cloud.recordAcceptedClaim(claim)

        try petStore.deleteAllLocalData()
        XCTAssertNil(try petStore.snapshot().identity)
        XCTAssertNil(try cloud.activeClaim())
        XCTAssertEqual(try cloud.pendingDeletions(), [claim])
        let newPet = try petStore.startNewCompanion().petID
        XCTAssertNotEqual(newPet, oldPet)
        XCTAssertEqual(try CompanionCloudConnectionStore(
            directory: folder).pendingDeletions(), [claim])
        let bytes = try Data(contentsOf: folder.appendingPathComponent("cloud-connection.json"))
        XCTAssertFalse(String(decoding: bytes, as: UTF8.self).contains("session-secret"))
    }

    func testFailedDeletionStaysQueuedAndIdempotentReplyClearsIt() async throws {
        let folder = directory()
        defer { try? FileManager.default.removeItem(at: folder) }
        let cloud = CompanionCloudConnectionStore(directory: folder)
        let accountID = UUID()
        let petID = UUID()
        try cloud.recordAcceptedClaim(.init(accountID: accountID,
                                            petID: petID, syncConsentVersion: 1))
        try cloud.prepareLocalDeletion()
        do {
            _ = try await cloud.retryPendingDeletion(account: account(accountID)) { _, _ in
                throw URLError(.notConnectedToInternet)
            }
            XCTFail("Offline deletion should remain queued")
        } catch is URLError { }
        XCTAssertEqual(try cloud.pendingDeletions().count, 1)
        let completed = try await cloud.retryPendingDeletion(account: account(accountID)) {
            requestedPet, access in
            XCTAssertEqual(requestedPet, petID)
            XCTAssertEqual(access.bearerToken, "session-secret")
            return false // Server already deleted it; acknowledgement still clears the queue.
        }
        XCTAssertEqual(completed, 1)
        XCTAssertTrue(try cloud.pendingDeletions().isEmpty)
    }

    func testAccountMismatchCannotDeleteAnotherAccountsPendingPet() async throws {
        let folder = directory()
        defer { try? FileManager.default.removeItem(at: folder) }
        let cloud = CompanionCloudConnectionStore(directory: folder)
        try cloud.recordAcceptedClaim(.init(accountID: UUID(), petID: UUID(),
                                            syncConsentVersion: 1))
        try cloud.prepareLocalDeletion()
        do {
            _ = try await cloud.retryPendingDeletion(account: account(UUID())) { _, _ in
                XCTFail("Wrong account must not send a deletion request")
                return true
            }
            XCTFail("Wrong account must not clear the queue")
        } catch CompanionCloudConnectionError.accountMismatch { }
        XCTAssertEqual(try cloud.pendingDeletions().count, 1)
    }

    func testCloudWithdrawalKeepsLocalPetAndRequiresNewConsentVersion() async throws {
        let folder = directory()
        defer { try? FileManager.default.removeItem(at: folder) }
        let petStore = LocalPetStore(directory: folder)
        let petID = try petStore.createDemoIdentity().petID
        let cloud = CompanionCloudConnectionStore(directory: folder)
        let accountID = UUID()
        let first = CompanionCloudConnectionStore.Claim(
            accountID: accountID, petID: petID, syncConsentVersion: 1)
        try cloud.recordAcceptedClaim(first)

        try cloud.withdrawCloudSync()
        XCTAssertEqual(try petStore.snapshot().identity?.petID, petID)
        XCTAssertFalse(petStore.isCompanionDeleted())
        XCTAssertNil(try cloud.activeClaim())
        XCTAssertEqual(try cloud.pendingDeletions(), [first])
        XCTAssertThrowsError(try cloud.recordAcceptedClaim(first))

        _ = try await cloud.retryPendingDeletion(account: account(accountID)) { _, _ in false }
        XCTAssertTrue(try cloud.pendingDeletions().isEmpty)
        XCTAssertEqual(try cloud.nextSyncConsentVersion(for: petID), 2)
        let second = CompanionCloudConnectionStore.Claim(
            accountID: accountID, petID: petID, syncConsentVersion: 2)
        try cloud.recordAcceptedClaim(second)
        XCTAssertEqual(try cloud.activeClaim(), second)
        XCTAssertEqual(try petStore.snapshot().identity?.petID, petID)
    }

    func testOlderConnectionFileMigratesConsentHistoryBeforeDeleteAck() async throws {
        let folder = directory()
        defer { try? FileManager.default.removeItem(at: folder) }
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let accountID = UUID()
        let petID = UUID()
        let oldFile = """
        {"activeClaim":null,"pendingDeletion":[{"accountID":"\(accountID)",
        "petID":"\(petID)","syncConsentVersion":1}]}
        """
        try Data(oldFile.utf8).write(to: folder.appendingPathComponent("cloud-connection.json"))
        let cloud = CompanionCloudConnectionStore(directory: folder)
        XCTAssertEqual(try cloud.pendingDeletions().count, 1)
        _ = try await cloud.retryPendingDeletion(account: account(accountID)) { _, _ in true }
        XCTAssertEqual(try CompanionCloudConnectionStore(directory: folder)
            .nextSyncConsentVersion(for: petID), 2)
    }

    func testCorruptConnectionStateCannotSilentlyErasePet() throws {
        let folder = directory()
        defer { try? FileManager.default.removeItem(at: folder) }
        let petStore = LocalPetStore(directory: folder)
        _ = try petStore.createDemoIdentity()
        let connection = folder.appendingPathComponent("cloud-connection.json")
        try Data("not-json".utf8).write(to: connection)
        XCTAssertThrowsError(try petStore.deleteAllLocalData())
        XCTAssertTrue(FileManager.default.fileExists(
            atPath: folder.appendingPathComponent("pet-snapshot.json").path))
        XCTAssertTrue(petStore.isCompanionDeleted())
        try FileManager.default.removeItem(at: connection)
        XCTAssertNil(try petStore.snapshot().identity)
    }
}

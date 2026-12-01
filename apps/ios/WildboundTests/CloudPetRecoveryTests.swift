import Foundation
import XCTest
@testable import WildboundApp

@MainActor
final class CloudPetRecoveryTests: XCTestCase {
    private func directory() -> URL {
        FileManager.default.temporaryDirectory
            .appendingPathComponent("WildboundRecovery-\(UUID())", isDirectory: true)
    }

    private func cloudPet(assetVersion: String = WidgetSnapshot.forestSpiritAssetVersion)
        -> CompanionCloudPetSnapshot {
        let petID = UUID()
        return CompanionCloudPetSnapshot(
            schemaVersion: 1, syncConsentVersion: 2,
            identity: PetIdentity(petID: petID, species: "forest_spirit",
                                  assetVersion: assetVersion, identityOrigin: .demo,
                                  genomeVersion: nil, appearanceSignature: nil),
            persona: PetPersona(petID: petID, version: 3,
                                tonePreference: .warm))
    }

    func testUntouchedDemoCanRestoreCloudIdentityAndToneWithoutOldBackup() throws {
        let folder = directory()
        defer { try? FileManager.default.removeItem(at: folder) }
        let store = LocalPetStore(directory: folder)
        let oldID = try store.createDemoIdentity().petID
        let remote = cloudPet()
        XCTAssertTrue(try store.canRestoreCloudPet(remote))
        try store.restoreCloudPet(remote)
        let recovered = try LocalPetStore(directory: folder).snapshot()
        XCTAssertNotEqual(oldID, recovered.identity?.petID)
        XCTAssertEqual(recovered.identity, remote.identity)
        XCTAssertEqual(recovered.persona, remote.persona)
        XCTAssertTrue(recovered.activityEvents.isEmpty)
        XCTAssertTrue(recovered.growthEvents.isEmpty)
        XCTAssertTrue(recovered.basicMemories.isEmpty)
        XCTAssertTrue(try store.canRestoreCloudPet(remote))
        try store.restoreCloudPet(remote) // Retry after claim persistence failed.
        XCTAssertEqual(try store.snapshot().identity, remote.identity)
        let backup = try Data(contentsOf: folder.appendingPathComponent(
            "pet-snapshot.backup.json"))
        XCTAssertFalse(String(decoding: backup, as: UTF8.self).contains(oldID.uuidString))
    }

    func testActivityOrCloudDeletionQueueBlocksReplacement() throws {
        let folder = directory()
        defer { try? FileManager.default.removeItem(at: folder) }
        let store = LocalPetStore(directory: folder)
        let old = try store.createDemoIdentity()
        let now = Date()
        _ = try store.recordActivity(ActivityEvent(
            eventID: UUID(), petID: old.petID, sourceType: .userReport,
            activityType: "walk", startedAt: now.addingTimeInterval(-1800),
            endedAt: now, dedupKey: UUID().uuidString, consentVersion: 0))
        let remote = cloudPet()
        XCTAssertFalse(try store.canRestoreCloudPet(remote))
        XCTAssertThrowsError(try store.restoreCloudPet(remote))
        XCTAssertEqual(try store.snapshot().identity?.petID, old.petID)

        let emptyFolder = directory()
        defer { try? FileManager.default.removeItem(at: emptyFolder) }
        let otherStore = LocalPetStore(directory: emptyFolder)
        let other = try otherStore.createDemoIdentity()
        let connection = CompanionCloudConnectionStore(directory: emptyFolder)
        try connection.recordAcceptedClaim(.init(accountID: UUID(),
                                                  petID: other.petID, syncConsentVersion: 1))
        try connection.withdrawCloudSync()
        XCTAssertFalse(try otherStore.canRestoreCloudPet(remote))
    }

    func testUnsupportedArtVersionCannotRestore() throws {
        let folder = directory()
        defer { try? FileManager.default.removeItem(at: folder) }
        let store = LocalPetStore(directory: folder)
        _ = try store.createDemoIdentity()
        XCTAssertThrowsError(try store.canRestoreCloudPet(
            cloudPet(assetVersion: "unknown-art-version")))
    }
}

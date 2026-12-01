import Foundation
import XCTest
@testable import WildboundApp

@MainActor
final class CompanionCloudIntentServiceTests: XCTestCase {
    private func fixture() throws -> (URL, LocalPetStore,
                                      CompanionCloudConnectionStore,
                                      CompanionCloudMemoryStore,
                                      CompanionAccountSession, ActivityEvent,
                                      BasicMemory, UUID) {
        let folder = FileManager.default.temporaryDirectory
            .appendingPathComponent("WildboundIntent-\(UUID())", isDirectory: true)
        let petStore = LocalPetStore(directory: folder)
        let petID = try petStore.createDemoIdentity().petID
        let event = ActivityEvent(
            eventID: UUID(), petID: petID, sourceType: .userReport,
            activityType: "walk", startedAt: Date().addingTimeInterval(-1800),
            endedAt: Date(), dedupKey: "manual:\(UUID())", consentVersion: 0)
        try petStore.recordActivity(event)
        let memory = BasicMemory(
            memoryID: UUID(), petID: petID, sourceType: .userReport,
            sourceRef: event.eventID.uuidString, content: "Our walk was calm",
            consentVersion: 0, createdAt: Date())
        try petStore.recordMemory(memory)
        let account = CompanionAccountSession(
            accountID: UUID(), bearerToken: "test-session",
            expiresAt: Date().addingTimeInterval(3600),
            baseURL: URL(string: "https://api.example.test")!)
        let connection = CompanionCloudConnectionStore(directory: folder)
        try connection.recordAcceptedClaim(.init(
            accountID: account.accountID, petID: petID, syncConsentVersion: 1))
        let cloud = CompanionCloudMemoryStore(directory: folder)
        try cloud.recordAcceptedGrant(.init(
            accountID: account.accountID, petID: petID, consentVersion: 1))
        let cloudID = UUID()
        let cloudEventID = UUID()
        try cloud.prepareUpload(memory, cloudMemoryID: cloudID,
                                localActivityID: event.eventID,
                                cloudActivityID: cloudEventID)
        try cloud.confirmUpload(memory.memoryID, petStore: petStore)
        return (folder, petStore, connection, cloud, account, event, memory, cloudID)
    }

    private func decision(memoryID: UUID?) -> CompanionPolicyDecision {
        CompanionPolicyDecision(policyVersion: 1, decision: "deliver",
                                intent: memoryID == nil ? "recap" : "remember",
                                memoryRef: memoryID, tone: "warm")
    }

    func testSharedMemoryCloudReferenceUsesCurrentLocalCopy() async throws {
        let (folder, petStore, connection, cloud, account, event, memory, cloudID) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        let service = CompanionCloudIntentService(
            petStore: petStore, connectionStore: connection, memoryStore: cloud,
            request: { requestedEvent, requestedPet, _, _ in
                XCTAssertEqual(requestedEvent, try cloud.uploadedCloudActivityID(
                    for: event.eventID, accountID: account.accountID, petID: event.petID))
                XCTAssertEqual(requestedPet, event.petID)
                return self.decision(memoryID: cloudID)
            })
        let result = try await service.delivery(for: event.eventID, account: account)
        XCTAssertEqual(result, .model(.recall(memory, .warm)))
    }

    func testLocalDeleteDuringRequestPreventsStaleRecall() async throws {
        let (folder, petStore, connection, cloud, account, event, memory, cloudID) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        let service = CompanionCloudIntentService(
            petStore: petStore, connectionStore: connection, memoryStore: cloud,
            request: { _, _, _, _ in
                try petStore.deleteMemory(id: memory.memoryID)
                return self.decision(memoryID: cloudID)
            })
        let result = try await service.delivery(for: event.eventID, account: account)
        XCTAssertEqual(result, .localRecap(.quiet))
    }

    func testUnsharedActivityNeverCallsModel() async throws {
        let (folder, petStore, connection, cloud, account, event, memory, _) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        try petStore.deleteMemory(id: memory.memoryID)
        let service = CompanionCloudIntentService(
            petStore: petStore, connectionStore: connection, memoryStore: cloud,
            request: { _, _, _, _ in
                XCTFail("An unshared activity must not reach the model")
                return self.decision(memoryID: nil)
            })
        do {
            _ = try await service.delivery(for: event.eventID, account: account)
            XCTFail("Expected unavailable activity")
        } catch CompanionCloudIntentError.unavailableActivity { }
    }
}

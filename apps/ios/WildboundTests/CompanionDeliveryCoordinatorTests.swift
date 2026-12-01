import Foundation
import XCTest
@testable import WildboundApp

@MainActor
final class CompanionDeliveryCoordinatorTests: XCTestCase {
    private let petID = UUID()
    private let eventID = UUID()

    private func access() throws -> CompanionCloudAccess {
        try CompanionCloudAccess(baseURL: URL(string: "https://example.test")!,
                                 bearerToken: "test-token", syncConsentVersion: 1,
                                 memoryConsentVersion: 1)
    }

    private func snapshot(memory: BasicMemory? = nil) -> PetSnapshot {
        let event = ActivityEvent(
            eventID: eventID, petID: petID, sourceType: .userReport,
            activityType: "walk", startedAt: Date(timeIntervalSince1970: 100),
            endedAt: Date(timeIntervalSince1970: 1900), dedupKey: "manual:test",
            consentVersion: 1)
        return PetSnapshot(
            schemaVersion: 1,
            identity: PetIdentity(petID: petID, species: "forest_spirit",
                                  assetVersion: "test", identityOrigin: .demo,
                                  genomeVersion: nil, appearanceSignature: nil),
            activityEvents: [event], growthEvents: [],
            basicMemories: memory.map { [$0] } ?? [],
            persona: PetPersona.initial(for: petID))
    }

    private func decision(_ kind: String, intent: String? = nil,
                          memoryID: UUID? = nil) -> CompanionPolicyDecision {
        let payload: [String: Any] = [
            "policy_version": 1, "decision": kind, "intent": intent as Any? ?? NSNull(),
            "memory_ref": memoryID?.uuidString as Any? ?? NSNull(), "tone": "warm",
        ]
        return try! JSONDecoder().decode(CompanionPolicyDecision.self,
                                         from: JSONSerialization.data(withJSONObject: payload))
    }

    private func state(_ snapshot: PetSnapshot, consent: Bool = true,
                       active: Bool = true, touch: Bool = false) -> CompanionDeliveryState {
        CompanionDeliveryState(snapshot: snapshot, cloudConsent: consent,
                               syncConsentVersion: 1, memoryConsentVersion: 1,
                               appActive: active, touchActive: touch,
                               riskActivity: false, companionMuted: false)
    }

    func testCurrentApprovedMemoryCanBePresented() async throws {
        let cloudID = UUID()
        let memory = BasicMemory(memoryID: UUID(), petID: petID,
                                 sourceType: .userReport, sourceRef: eventID.uuidString,
                                 content: "I enjoyed the walk", consentVersion: 1,
                                 createdAt: Date())
        let current = snapshot(memory: memory)
        let coordinator = CompanionDeliveryCoordinator(request: { _, _, _, _ in
            self.decision("deliver", intent: "remember", memoryID: cloudID)
        }, resolveMemory: { requestedID, requestedPetID in
            requestedID == cloudID && requestedPetID == self.petID ? memory.memoryID : nil
        })
        let result = await coordinator.delivery(for: eventID, petID: petID,
                                                access: try access(), currentState: {
            self.state(current)
        })
        XCTAssertEqual(result, .model(.recall(memory, .warm)))
    }

    func testDeletionAndRevocationWhileRequestRunsUseCurrentLocalState() async throws {
        let cloudID = UUID()
        let memory = BasicMemory(memoryID: UUID(), petID: petID,
                                 sourceType: .userReport, sourceRef: eventID.uuidString,
                                 content: "I enjoyed the walk", consentVersion: 1,
                                 createdAt: Date())
        var current = snapshot(memory: memory)
        var consent = true
        let coordinator = CompanionDeliveryCoordinator(request: { _, _, _, _ in
            current.basicMemories = []
            return self.decision("deliver", intent: "remember", memoryID: cloudID)
        }, resolveMemory: { _, _ in memory.memoryID })
        let deleted = await coordinator.delivery(for: eventID, petID: petID,
                                                 access: try access(), currentState: {
            self.state(current, consent: consent)
        })
        XCTAssertEqual(deleted, .localRecap(.quiet))

        let revoked = CompanionDeliveryCoordinator(request: { _, _, _, _ in
            consent = false
            return self.decision("deliver", intent: "recap")
        })
        let result = await revoked.delivery(for: eventID, petID: petID,
                                            access: try access(), currentState: {
            self.state(current, consent: consent)
        })
        XCTAssertEqual(result, .localRecap(.quiet))
    }

    func testOfflineFallbackAndInterruptionsDoNotDeliverStaleModelOutput() async throws {
        var current = snapshot()
        var active = true
        var calls = 0
        let offline = CompanionDeliveryCoordinator(request: { _, _, _, _ in
            calls += 1
            throw URLError(.notConnectedToInternet)
        })
        let localOnly = await offline.delivery(for: eventID, petID: petID,
                                               access: try access(), currentState: {
            self.state(current, consent: false)
        })
        XCTAssertEqual(localOnly, .localRecap(.quiet))
        XCTAssertEqual(calls, 0)
        let unavailable = await offline.delivery(for: eventID, petID: petID,
                                                 access: try access(), currentState: {
            self.state(current)
        })
        XCTAssertEqual(unavailable, .localRecap(.quiet))
        XCTAssertEqual(calls, 1)

        let interrupted = CompanionDeliveryCoordinator(request: { _, _, _, _ in
            active = false
            return self.decision("deliver", intent: "recap")
        })
        let backgrounded = await interrupted.delivery(for: eventID, petID: petID,
                                                       access: try access(), currentState: {
            self.state(current, active: active)
        })
        XCTAssertEqual(backgrounded, .silent)
        current.activityEvents = []
        let deletedEvent = await offline.delivery(for: eventID, petID: petID,
                                                  access: try access(), currentState: {
            self.state(current)
        })
        XCTAssertEqual(deletedEvent, .silent)
        XCTAssertEqual(calls, 1)
    }

    func testPersonaChangeDuringRequestDiscardsOldVersionDecision() async throws {
        var current = snapshot()
        let coordinator = CompanionDeliveryCoordinator(request: { _, _, _, _ in
            current.persona?.version = 2
            current.persona?.tonePreference = .curious
            return self.decision("deliver", intent: "recap")
        })
        let result = await coordinator.delivery(for: eventID, petID: petID,
                                                access: try access(), currentState: {
            self.state(current)
        })
        XCTAssertEqual(result, .localRecap(.curious))
    }

    func testUnknownCloudMemoryReferenceFallsBackLocally() async throws {
        let memory = BasicMemory(memoryID: UUID(), petID: petID,
                                 sourceType: .userReport, sourceRef: eventID.uuidString,
                                 content: "A local memory", consentVersion: 1,
                                 createdAt: Date())
        let coordinator = CompanionDeliveryCoordinator(request: { _, _, _, _ in
            self.decision("deliver", intent: "remember", memoryID: UUID())
        }, resolveMemory: { _, _ in nil })
        let result = await coordinator.delivery(for: eventID, petID: petID,
                                                access: try access(), currentState: {
            self.state(self.snapshot(memory: memory))
        })
        XCTAssertEqual(result, .localRecap(.quiet))
    }
}

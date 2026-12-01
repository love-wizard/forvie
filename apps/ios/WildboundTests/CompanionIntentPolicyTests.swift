import Foundation
import XCTest
@testable import WildboundApp

final class CompanionIntentPolicyTests: XCTestCase {
    private let petID = UUID()

    private func snapshot(with memory: BasicMemory? = nil) -> PetSnapshot {
        PetSnapshot(schemaVersion: 1,
                    identity: PetIdentity(petID: petID, species: "forest_spirit",
                                          assetVersion: "test", identityOrigin: .demo,
                                          genomeVersion: nil, appearanceSignature: nil),
                    activityEvents: [], growthEvents: [],
                    basicMemories: memory.map { [$0] } ?? [],
                    persona: PetPersona.initial(for: petID))
    }

    private func decision(intent: String = "recap", memoryRef: UUID? = nil,
                          policyVersion: Int = 1) -> CompanionPolicyDecision {
        let data: [String: Any] = [
            "policy_version": policyVersion, "decision": "deliver",
            "intent": intent, "memory_ref": memoryRef?.uuidString as Any? ?? NSNull(),
            "tone": "warm",
        ]
        return try! JSONDecoder().decode(CompanionPolicyDecision.self,
                                         from: JSONSerialization.data(withJSONObject: data))
    }

    private func resolve(_ proposed: CompanionPolicyDecision, snapshot: PetSnapshot,
                         cloudConsent: Bool = true, appActive: Bool = true,
                         touchActive: Bool = false, riskActivity: Bool = false,
                         companionMuted: Bool = false,
                         requestedPersonaVersion: Int = 1) -> CompanionPresentation {
        CompanionIntentPolicy.resolve(proposed, snapshot: snapshot,
                                      requestedPersonaVersion: requestedPersonaVersion,
                                      expectedPolicyVersion: 1, cloudConsent: cloudConsent,
                                      appActive: appActive, touchActive: touchActive,
                                      riskActivity: riskActivity,
                                      companionMuted: companionMuted)
    }

    func testOnlyKnownRecapAndExistingMemoryCanBePresented() {
        let memory = BasicMemory(memoryID: UUID(), petID: petID,
                                 sourceType: .fictionalEvent, sourceRef: "story",
                                 content: "a paper butterfly", consentVersion: 1,
                                 createdAt: Date())
        let current = snapshot(with: memory)
        XCTAssertEqual(resolve(decision(), snapshot: current), .recap(.warm))
        XCTAssertEqual(resolve(decision(intent: "remember", memoryRef: memory.memoryID),
                               snapshot: current), .recall(memory, .warm))
        XCTAssertEqual(resolve(decision(intent: "reward"), snapshot: current), .silent)
        XCTAssertEqual(resolve(decision(intent: "remember", memoryRef: UUID()),
                               snapshot: current), .silent)
        XCTAssertEqual(resolve(decision(intent: "recap", memoryRef: memory.memoryID),
                               snapshot: current), .silent)
        XCTAssertEqual(resolve(decision(intent: "remember", memoryRef: memory.memoryID),
                               snapshot: snapshot()), .silent)
    }

    func testConsentInterruptionsAndVersionMismatchSilenceResponse() {
        let current = snapshot()
        let proposed = decision()
        XCTAssertEqual(resolve(proposed, snapshot: current, cloudConsent: false), .silent)
        XCTAssertEqual(resolve(proposed, snapshot: current, appActive: false), .silent)
        XCTAssertEqual(resolve(proposed, snapshot: current, touchActive: true), .silent)
        XCTAssertEqual(resolve(proposed, snapshot: current, riskActivity: true), .silent)
        XCTAssertEqual(resolve(proposed, snapshot: current, companionMuted: true), .silent)
        XCTAssertEqual(resolve(proposed, snapshot: current,
                               requestedPersonaVersion: 2), .silent)
        XCTAssertEqual(resolve(decision(policyVersion: 2), snapshot: current), .silent)
    }

    func testProactiveGateDefaultsSilentAndHonorsFrequencyQuietHoursAndInterruptions() {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = TimeZone(secondsFromGMT: 0)!
        let noon = Date(timeIntervalSince1970: 12 * 60 * 60)
        var persona = PetPersona.initial(for: petID)
        func allowed(at time: Date = noon, last: Date? = nil,
                     permission: Bool = true, active: Bool = true,
                     touch: Bool = false, risk: Bool = false,
                     muted: Bool = false) -> Bool {
            CompanionIntentPolicy.allowsProactiveDelivery(
                persona: persona, at: time, lastDeliveredAt: last, calendar: calendar,
                notificationAuthorized: permission, appActive: active,
                touchActive: touch, riskActivity: risk, companionMuted: muted)
        }
        XCTAssertFalse(allowed())
        persona.initiativePreference = .occasional
        XCTAssertTrue(allowed())
        XCTAssertFalse(allowed(last: noon.addingTimeInterval(-60 * 60)))
        XCTAssertTrue(allowed(last: noon.addingTimeInterval(-24 * 60 * 60)))
        XCTAssertFalse(allowed(at: Date(timeIntervalSince1970: 23 * 60 * 60)))
        XCTAssertFalse(allowed(permission: false))
        XCTAssertFalse(allowed(active: false))
        XCTAssertFalse(allowed(touch: true))
        XCTAssertFalse(allowed(risk: true))
        XCTAssertFalse(allowed(muted: true))
        persona.initiativePreference = .lively
        XCTAssertFalse(allowed(last: noon.addingTimeInterval(-3 * 60 * 60)))
        XCTAssertTrue(allowed(last: noon.addingTimeInterval(-4 * 60 * 60)))
    }
}

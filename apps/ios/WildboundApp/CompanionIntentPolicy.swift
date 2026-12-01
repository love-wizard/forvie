import Foundation

/// Decodes a policy decision without granting the model control over game state.
struct CompanionPolicyDecision: Decodable {
    let policyVersion: Int
    let decision: String
    let intent: String?
    let memoryRef: UUID?
    let tone: String?

    enum CodingKeys: String, CodingKey {
        case policyVersion = "policy_version"
        case decision, intent
        case memoryRef = "memory_ref"
        case tone
    }
}

enum CompanionPresentation: Equatable {
    case recap(CompanionTone)
    case recall(BasicMemory, CompanionTone)
    case silent
}

enum CompanionIntentPolicy {
    /// Gate for a future user-opted-in proactive notification. An activity recap
    /// opened by the user continues to use resolve(_:) without this gate.
    static func allowsProactiveDelivery(persona: PetPersona,
                                        at now: Date,
                                        lastDeliveredAt: Date?,
                                        calendar: Calendar,
                                        notificationAuthorized: Bool,
                                        appActive: Bool,
                                        touchActive: Bool,
                                        riskActivity: Bool,
                                        companionMuted: Bool) -> Bool {
        guard notificationAuthorized, appActive, !touchActive, !riskActivity,
              !companionMuted else { return false }
        let hour = calendar.component(.hour, from: now)
        guard (8..<22).contains(hour) else { return false }
        let minimumInterval: TimeInterval
        switch persona.initiativePreference {
        case .quiet: return false
        case .occasional: minimumInterval = 24 * 60 * 60
        case .lively: minimumInterval = 4 * 60 * 60
        }
        if let lastDeliveredAt {
            guard now.timeIntervalSince(lastDeliveredAt) >= minimumInterval else { return false }
        }
        return true
    }

    static func resolve(_ proposed: CompanionPolicyDecision,
                        snapshot: PetSnapshot,
                        requestedPersonaVersion: Int,
                        expectedPolicyVersion: Int,
                        cloudConsent: Bool,
                        appActive: Bool,
                        touchActive: Bool,
                        riskActivity: Bool,
                        companionMuted: Bool) -> CompanionPresentation {
        guard cloudConsent, appActive, !touchActive, !riskActivity, !companionMuted,
              proposed.policyVersion == expectedPolicyVersion,
              proposed.decision == "deliver",
              let petID = snapshot.identity?.petID,
              let persona = snapshot.persona,
              persona.petID == petID,
              persona.version == requestedPersonaVersion,
              let toneRaw = proposed.tone,
              let tone = CompanionTone(rawValue: toneRaw) else {
            return .silent
        }
        switch proposed.intent {
        case "recap" where proposed.memoryRef == nil:
            return .recap(tone)
        case "remember":
            guard let memoryID = proposed.memoryRef,
                  let memory = snapshot.basicMemories.first(where: {
                      $0.memoryID == memoryID && $0.petID == petID
                  }) else { return .silent }
            return .recall(memory, tone)
        default:
            return .silent
        }
    }
}

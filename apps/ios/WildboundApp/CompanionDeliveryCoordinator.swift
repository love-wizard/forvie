import Foundation

/// The caller reads this again after a network response, so a changed consent,
/// deleted memory, or interrupted interaction cannot use stale request state.
struct CompanionDeliveryState {
    let snapshot: PetSnapshot
    let cloudConsent: Bool
    let syncConsentVersion: Int
    let memoryConsentVersion: Int
    let appActive: Bool
    let touchActive: Bool
    let riskActivity: Bool
    let companionMuted: Bool
}

enum CompanionDelivery: Equatable {
    case model(CompanionPresentation)
    case localRecap(CompanionTone)
    case silent
}

/// B1 request boundary. Local recaps remain available when cloud processing is
/// off or unavailable; only a current, validated decision may reference memory.
@MainActor
struct CompanionDeliveryCoordinator {
    typealias Request = @MainActor (UUID, UUID, Int, CompanionCloudAccess) async throws
        -> CompanionPolicyDecision
    typealias ResolveMemory = @MainActor (UUID, UUID) throws -> UUID?

    private let request: Request
    private let resolveMemory: ResolveMemory

    init(client: CompanionCloudClient = CompanionCloudClient()) {
        request = { eventID, petID, personaVersion, access in
            try await client.requestIntent(for: eventID, petID: petID,
                                           personaVersion: personaVersion, access: access)
        }
        resolveMemory = { cloudID, petID in
            let account = try CompanionAccountKeychain().load()
            guard let account, account.isValid else { return nil }
            return try CompanionCloudMemoryStore(
                directory: LocalPetStore.defaultDirectory()).uploadedLocalMemoryID(
                    for: cloudID, accountID: account.accountID, petID: petID)
        }
    }

    init(request: @escaping Request,
         resolveMemory: @escaping ResolveMemory = { _, _ in nil }) {
        self.request = request
        self.resolveMemory = resolveMemory
    }

    func delivery(for eventID: UUID, petID: UUID, access: CompanionCloudAccess,
                  currentState: @escaping @MainActor () -> CompanionDeliveryState) async
        -> CompanionDelivery {
        let initial = currentState()
        guard let tone = safeTone(in: initial, eventID: eventID, petID: petID) else {
            return .silent
        }
        guard initial.cloudConsent,
              initial.syncConsentVersion == access.syncConsentVersion,
              initial.memoryConsentVersion == access.memoryConsentVersion,
              let requestedVersion = initial.snapshot.persona?.version else {
            return .localRecap(tone)
        }
        let proposed: CompanionPolicyDecision
        do {
            proposed = try await request(eventID, petID, requestedVersion, access)
        } catch {
            guard let currentTone = safeTone(in: currentState(), eventID: eventID,
                                             petID: petID) else { return .silent }
            return .localRecap(currentTone)
        }
        let current = currentState()
        guard let currentTone = safeTone(in: current, eventID: eventID,
                                         petID: petID) else { return .silent }
        guard current.cloudConsent,
              current.syncConsentVersion == access.syncConsentVersion,
              current.memoryConsentVersion == access.memoryConsentVersion,
              current.snapshot.persona?.version == requestedVersion else {
            return .localRecap(currentTone)
        }
        if proposed.decision == "silent" { return .silent }
        if proposed.decision == "fallback" { return .localRecap(currentTone) }
        var localDecision = proposed
        if proposed.intent == "remember", let cloudID = proposed.memoryRef {
            guard let localID = try? resolveMemory(cloudID, petID) else {
                return .localRecap(currentTone)
            }
            localDecision = CompanionPolicyDecision(
                policyVersion: proposed.policyVersion, decision: proposed.decision,
                intent: proposed.intent, memoryRef: localID, tone: proposed.tone)
        }
        let presentation = CompanionIntentPolicy.resolve(
            localDecision, snapshot: current.snapshot,
            requestedPersonaVersion: requestedVersion, expectedPolicyVersion: 1,
            cloudConsent: current.cloudConsent, appActive: current.appActive,
            touchActive: current.touchActive, riskActivity: current.riskActivity,
            companionMuted: current.companionMuted)
        return presentation == .silent ? .localRecap(currentTone) : .model(presentation)
    }

    private func safeTone(in state: CompanionDeliveryState, eventID: UUID,
                          petID: UUID) -> CompanionTone? {
        guard state.appActive, !state.touchActive, !state.riskActivity,
              !state.companionMuted,
              state.snapshot.identity?.petID == petID,
              let persona = state.snapshot.persona, persona.petID == petID,
              state.snapshot.activityEvents.contains(where: {
                  $0.eventID == eventID && $0.petID == petID
              }) else { return nil }
        return persona.tonePreference
    }
}

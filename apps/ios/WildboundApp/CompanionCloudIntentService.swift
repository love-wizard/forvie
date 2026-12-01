import Foundation

enum CompanionCloudIntentError: Error, Equatable {
    case invalidSession
    case missingConsent
    case unavailableActivity
}

/// An explicit journal request for a server-side intent. The server already
/// holds the selected user report through a separately confirmed memory share.
@MainActor
struct CompanionCloudIntentService {
    let petStore: LocalPetStore
    let connectionStore: CompanionCloudConnectionStore
    let memoryStore: CompanionCloudMemoryStore
    let request: CompanionDeliveryCoordinator.Request

    init(petStore: LocalPetStore, connectionStore: CompanionCloudConnectionStore,
         memoryStore: CompanionCloudMemoryStore,
         client: CompanionCloudClient = CompanionCloudClient()) {
        self.petStore = petStore
        self.connectionStore = connectionStore
        self.memoryStore = memoryStore
        self.request = { eventID, petID, version, access in
            try await client.requestIntent(for: eventID, petID: petID,
                                           personaVersion: version, access: access)
        }
    }

    init(petStore: LocalPetStore, connectionStore: CompanionCloudConnectionStore,
         memoryStore: CompanionCloudMemoryStore,
         request: @escaping CompanionDeliveryCoordinator.Request) {
        self.petStore = petStore
        self.connectionStore = connectionStore
        self.memoryStore = memoryStore
        self.request = request
    }

    func delivery(for eventID: UUID, account: CompanionAccountSession,
                  isActive: @escaping @MainActor () -> Bool = { true }) async throws
        -> CompanionDelivery {
        guard account.isValid else { throw CompanionCloudIntentError.invalidSession }
        guard let claim = try connectionStore.activeClaim(),
              let grant = try memoryStore.activeGrant(),
              claim.accountID == account.accountID,
              grant.accountID == account.accountID,
              claim.petID == grant.petID else {
            throw CompanionCloudIntentError.missingConsent
        }
        let snapshot = try petStore.snapshot()
        let uploadedIDs = Set(try memoryStore.uploadedMemoryIDs())
        guard snapshot.identity?.petID == claim.petID,
              snapshot.activityEvents.contains(where: {
                  $0.eventID == eventID && $0.petID == claim.petID &&
                  $0.sourceType == .userReport
              }),
              snapshot.basicMemories.contains(where: {
                  $0.petID == claim.petID && $0.sourceRef == eventID.uuidString &&
                  uploadedIDs.contains($0.memoryID)
              }),
              let cloudActivityID = try memoryStore.uploadedCloudActivityID(
                  for: eventID, accountID: account.accountID, petID: claim.petID) else {
            throw CompanionCloudIntentError.unavailableActivity
        }
        let access = try CompanionCloudAccess(
            baseURL: account.baseURL, bearerToken: account.bearerToken,
            syncConsentVersion: claim.syncConsentVersion,
            memoryConsentVersion: grant.consentVersion)
        let coordinator = CompanionDeliveryCoordinator(request: { _, petID, version, access in
            try await request(cloudActivityID, petID, version, access)
        }) { cloudID, petID in
            try memoryStore.uploadedLocalMemoryID(
                for: cloudID, accountID: account.accountID, petID: petID)
        }
        return await coordinator.delivery(for: eventID, petID: claim.petID,
                                          access: access, currentState: {
            guard let current = try? petStore.snapshot() else {
                return CompanionDeliveryState(
                    snapshot: .empty, cloudConsent: false,
                    syncConsentVersion: 0, memoryConsentVersion: 0,
                    appActive: false, touchActive: false,
                    riskActivity: false, companionMuted: false)
            }
            let currentClaim = try? connectionStore.activeClaim()
            let currentGrant = try? memoryStore.activeGrant()
            let currentUploaded = Set((try? memoryStore.uploadedMemoryIDs()) ?? [])
            let currentCloudActivityID = try? memoryStore.uploadedCloudActivityID(
                for: eventID, accountID: account.accountID, petID: claim.petID)
            let selectedMemoryStillShared = current.basicMemories.contains {
                $0.petID == claim.petID && $0.sourceRef == eventID.uuidString &&
                currentUploaded.contains($0.memoryID)
            }
            return CompanionDeliveryState(
                snapshot: current,
                cloudConsent: account.isValid &&
                    currentClaim?.accountID == account.accountID &&
                    currentClaim?.petID == claim.petID &&
                    currentGrant?.accountID == account.accountID &&
                    currentGrant?.petID == claim.petID && selectedMemoryStillShared &&
                    currentCloudActivityID == cloudActivityID,
                syncConsentVersion: currentClaim?.syncConsentVersion ?? 0,
                memoryConsentVersion: currentGrant?.consentVersion ?? 0,
                appActive: isActive(), touchActive: false, riskActivity: false,
                companionMuted: false)
        })
    }
}

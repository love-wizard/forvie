import Foundation

enum CompanionCloudOnboardingError: Error, Equatable {
    case missingPet
    case petChanged
    case deletionPending
    case sessionMismatch
}

/// Runs only after a separate, explicit identity/persona sync confirmation.
/// Activity and memory upload have their own consent paths.
@MainActor
struct CompanionCloudOnboarding {
    let auth: CompanionAppleAuthClient
    let cloud: CompanionCloudClient
    let petStore: LocalPetStore
    let connectionStore: CompanionCloudConnectionStore

    func saveIdentityAndPersona(account: CompanionAccountSession,
                                confirmedByUser: Bool) async throws {
        guard account.isValid, account.baseURL == auth.baseURL else {
            throw CompanionCloudOnboardingError.sessionMismatch
        }
        guard confirmedByUser else { throw CompanionAuthError.unconfirmedSync }
        guard !petStore.isCompanionDeleted(),
              let identity = try petStore.snapshot().identity else {
            throw CompanionCloudOnboardingError.missingPet
        }
        guard try connectionStore.pendingDeletions().isEmpty else {
            throw CompanionCloudOnboardingError.deletionPending
        }
        let consentVersion = try connectionStore.nextSyncConsentVersion(for: identity.petID)
        let claim = CompanionCloudConnectionStore.Claim(
            accountID: account.accountID, petID: identity.petID,
            syncConsentVersion: consentVersion)
        if let existing = try connectionStore.activeClaim(), existing != claim {
            throw CompanionCloudOnboardingError.sessionMismatch
        }
        _ = try await auth.claimPet(identity.petID, syncConsentVersion: consentVersion,
                                    confirmedByUser: true, account: account)
        // A local deletion can complete while the network request is in flight.
        // Record the accepted claim first so any subsequent local deletion queues it.
        try connectionStore.recordAcceptedClaim(claim)
        guard !petStore.isCompanionDeleted(),
              try petStore.snapshot().identity?.petID == identity.petID else {
            try connectionStore.prepareLocalDeletion()
            throw CompanionCloudOnboardingError.petChanged
        }
        let access = try CompanionCloudAccess(
            baseURL: account.baseURL, bearerToken: account.bearerToken,
            syncConsentVersion: claim.syncConsentVersion, memoryConsentVersion: 1)
        try await cloud.uploadIdentity(identity, access: access)
        guard !petStore.isCompanionDeleted(),
              let current = try petStore.snapshot().identity,
              current.petID == identity.petID else {
            throw CompanionCloudOnboardingError.petChanged
        }
        let persona = try petStore.snapshot().persona ?? .initial(for: identity.petID)
        try await cloud.uploadPersona(persona, access: access)
    }
}

import Foundation

enum CompanionCloudMemorySyncError: Error, Equatable {
    case unconfirmed
    case invalidSession
    case missingMemory
    case unsupportedSource
    case consentMismatch
}

/// Uploads exactly one selected local memory and its user-reported source.
/// A fresh cloud ID lets an edited local memory be shared again after the old
/// cloud copy has been deleted, without reviving the deleted cloud ID.
@MainActor
struct CompanionCloudMemorySync {
    let client: CompanionCloudClient
    let petStore: LocalPetStore
    let connectionStore: CompanionCloudConnectionStore
    let memoryStore: CompanionCloudMemoryStore

    func uploadSelectedMemory(_ localMemoryID: UUID,
                              account: CompanionAccountSession,
                              confirmedByUser: Bool) async throws {
        guard confirmedByUser else { throw CompanionCloudMemorySyncError.unconfirmed }
        guard account.isValid else { throw CompanionCloudMemorySyncError.invalidSession }
        let snapshot = try petStore.snapshot()
        guard let memory = snapshot.basicMemories.first(where: {
            $0.memoryID == localMemoryID
        }) else { throw CompanionCloudMemorySyncError.missingMemory }
        guard let sourceID = UUID(uuidString: memory.sourceRef),
              let activity = snapshot.activityEvents.first(where: {
                  $0.eventID == sourceID && $0.petID == memory.petID &&
                  $0.sourceType == .userReport
              }),
              memory.sourceType == .userReport || memory.sourceType == .fictionalEvent else {
            throw CompanionCloudMemorySyncError.unsupportedSource
        }
        guard let claim = try connectionStore.activeClaim(),
              let grant = try memoryStore.activeGrant(),
              claim.accountID == account.accountID,
              grant.accountID == account.accountID,
              claim.petID == memory.petID,
              grant.petID == memory.petID else {
            throw CompanionCloudMemorySyncError.consentMismatch
        }
        let access = try CompanionCloudAccess(
            baseURL: account.baseURL, bearerToken: account.bearerToken,
            syncConsentVersion: claim.syncConsentVersion,
            memoryConsentVersion: grant.consentVersion)
        // Stage cleanup before either POST. A crash after the activity reaches
        // the server must still be able to remove the shared report.
        let cloudID = UUID()
        let cloudActivityID = UUID()
        try memoryStore.prepareUpload(memory, cloudMemoryID: cloudID,
                                      localActivityID: activity.eventID,
                                      cloudActivityID: cloudActivityID)
        let cloudActivity = ActivityEvent(
            eventID: cloudActivityID, petID: activity.petID,
            sourceType: .userReport, activityType: activity.activityType,
            startedAt: activity.startedAt, endedAt: activity.endedAt,
            dedupKey: "cloud-memory:\(cloudID.uuidString)",
            consentVersion: claim.syncConsentVersion)
        let cloudMemory = BasicMemory(
            memoryID: cloudID, petID: memory.petID,
            sourceType: memory.sourceType, sourceRef: cloudActivityID.uuidString,
            content: memory.content, consentVersion: grant.consentVersion,
            createdAt: memory.createdAt, editedAt: memory.editedAt)
        do {
            try await client.uploadActivity(cloudActivity, access: access)
            // Recheck after the first network request before sending content.
            guard let current = try petStore.snapshot().basicMemories.first(where: {
                $0.memoryID == localMemoryID
            }), current == memory else {
                throw CompanionCloudMemorySyncError.missingMemory
            }
            try await client.uploadMemory(cloudMemory, linkedActivity: cloudActivity,
                                          confirmedByUser: true, access: access)
            try memoryStore.confirmUpload(localMemoryID, petStore: petStore)
        } catch {
            memoryStore.abandonUpload(cloudID)
            throw error
        }
    }
}

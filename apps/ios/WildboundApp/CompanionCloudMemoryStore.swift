import CryptoKit
import Foundation

enum CompanionCloudMemoryError: Error, Equatable {
    case invalidState
    case missingCloudClaim
    case missingMemoryConsent
    case localMemoryChanged
    case accountMismatch
}

/// Durable write-ahead cleanup for memory upload. An upload is staged as a
/// deletion until its server receipt and unchanged local source are confirmed.
@MainActor
final class CompanionCloudMemoryStore {
    private static var inFlightUploads: Set<UUID> = []

    struct Grant: Codable, Equatable {
        let accountID: UUID
        let petID: UUID
        let consentVersion: Int
    }

    struct Record: Codable, Equatable {
        let accountID: UUID
        let petID: UUID
        let localMemoryID: UUID
        let cloudMemoryID: UUID
        let contentDigest: String
        /// Older local records predate per-share activity IDs. Their activity
        /// can only be removed by whole-pet cloud deletion.
        let localActivityID: UUID?
        let cloudActivityID: UUID?
    }

    private struct State: Codable {
        var uploaded: [Record]
        var pendingDeletion: [Record]
        var activeGrant: Grant?
        var pendingRevoke: Grant?
        var highestConsentVersion: [String: Int]?

        static var empty: State {
            State(uploaded: [], pendingDeletion: [], activeGrant: nil,
                  pendingRevoke: nil, highestConsentVersion: [:])
        }
    }

    private let directory: URL
    private let fileURL: URL
    private let fileManager: FileManager

    init(directory: URL, fileManager: FileManager = .default) {
        self.directory = directory
        self.fileURL = directory.appendingPathComponent("cloud-memory-state.json")
        self.fileManager = fileManager
    }

    func uploadedMemoryIDs() throws -> [UUID] { try load().uploaded.map(\.localMemoryID) }

    func uploadedLocalActivityIDs() throws -> [UUID] {
        try load().uploaded.compactMap { $0.cloudActivityID == nil ? nil : $0.localActivityID }
    }

    /// A model decision names the cloud ID, while presentation must use the
    /// current local copy. Only an active grant and claim may resolve it.
    func uploadedLocalMemoryID(for cloudMemoryID: UUID, accountID: UUID,
                               petID: UUID) throws -> UUID? {
        let state = try load()
        guard state.pendingRevoke == nil,
              state.activeGrant?.accountID == accountID,
              state.activeGrant?.petID == petID,
              let claim = try CompanionCloudConnectionStore(
                  directory: directory, fileManager: fileManager).activeClaim(),
              claim.accountID == accountID, claim.petID == petID else { return nil }
        return state.uploaded.first(where: {
            $0.cloudMemoryID == cloudMemoryID &&
            $0.accountID == accountID && $0.petID == petID
        })?.localMemoryID
    }

    func uploadedCloudActivityID(for localActivityID: UUID, accountID: UUID,
                                 petID: UUID) throws -> UUID? {
        let state = try load()
        guard state.pendingRevoke == nil,
              state.activeGrant?.accountID == accountID,
              state.activeGrant?.petID == petID else { return nil }
        return state.uploaded.first(where: {
            $0.localActivityID == localActivityID &&
            $0.accountID == accountID && $0.petID == petID
        })?.cloudActivityID
    }

    func pendingDeletionIDs() throws -> [UUID] {
        try load().pendingDeletion.map(\.cloudMemoryID)
    }

    func pendingLocalMemoryIDs() throws -> [UUID] {
        try load().pendingDeletion.map(\.localMemoryID)
    }

    func activeGrant() throws -> Grant? { try load().activeGrant }

    func pendingRevoke() throws -> Grant? { try load().pendingRevoke }

    func nextConsentVersion(for petID: UUID) throws -> Int {
        let state = try load()
        if let grant = state.activeGrant, grant.petID == petID {
            return grant.consentVersion
        }
        let last = state.highestConsentVersion?[petID.uuidString] ?? 0
        guard last < Int.max else { throw CompanionCloudMemoryError.invalidState }
        return last + 1
    }

    func recordAcceptedGrant(_ grant: Grant) throws {
        guard grant.consentVersion > 0 else { throw CompanionCloudMemoryError.invalidState }
        let claim = try CompanionCloudConnectionStore(
            directory: directory, fileManager: fileManager).activeClaim()
        guard claim?.accountID == grant.accountID, claim?.petID == grant.petID else {
            throw CompanionCloudMemoryError.missingCloudClaim
        }
        var state = try load()
        guard state.pendingRevoke == nil else {
            throw CompanionCloudMemoryError.invalidState
        }
        if let existing = state.activeGrant {
            guard existing == grant else { throw CompanionCloudMemoryError.invalidState }
            return
        }
        guard grant.consentVersion >
                (state.highestConsentVersion?[grant.petID.uuidString] ?? 0) else {
            throw CompanionCloudMemoryError.invalidState
        }
        state.activeGrant = grant
        state.highestConsentVersion?[grant.petID.uuidString] = grant.consentVersion
        try persist(state)
    }

    /// Reconnects confirmed cloud snippets to their imported local copies.
    /// A single state write makes grant and ID mappings appear together.
    func acceptRecoveredBundle(_ bundle: CompanionCloudMemoryBundle,
                               accountID: UUID, confirmedByUser: Bool,
                               petStore: LocalPetStore) throws {
        let claim = try CompanionCloudConnectionStore(
            directory: directory, fileManager: fileManager).activeClaim()
        guard confirmedByUser,
              claim?.accountID == accountID, claim?.petID == bundle.petID,
              bundle.consentVersion > 0,
              bundle.activities.allSatisfy({
                  $0.consentVersion == claim?.syncConsentVersion
              }) else {
            throw CompanionCloudMemoryError.missingCloudClaim
        }
        let local = try petStore.snapshot()
        guard local.identity?.petID == bundle.petID else {
            throw CompanionCloudMemoryError.localMemoryChanged
        }
        var state = try load()
        let grant = Grant(accountID: accountID, petID: bundle.petID,
                          consentVersion: bundle.consentVersion)
        guard state.pendingRevoke == nil,
              state.activeGrant == nil || state.activeGrant == grant,
              state.pendingDeletion.allSatisfy({ $0.petID != bundle.petID }),
              (state.highestConsentVersion?[bundle.petID.uuidString] ?? 0) <=
                bundle.consentVersion else {
            throw CompanionCloudMemoryError.invalidState
        }
        let bundleIDs = Set(bundle.memories.map(\.memoryID))
        guard state.uploaded.allSatisfy({
            $0.accountID != accountID || $0.petID != bundle.petID ||
                bundleIDs.contains($0.cloudMemoryID)
        }) else { throw CompanionCloudMemoryError.invalidState }
        for remote in bundle.memories {
            guard let memory = local.basicMemories.first(where: {
                $0.memoryID == remote.memoryID && $0.petID == bundle.petID
            }), memory.content == remote.content,
                  memory.sourceType.rawValue == remote.sourceType,
                  memory.sourceRef == remote.sourceRef.uuidString,
                  memory.consentVersion == bundle.consentVersion,
                  local.activityEvents.contains(where: {
                      $0.eventID == remote.sourceRef && $0.sourceType == .userReport
                  }) else { throw CompanionCloudMemoryError.localMemoryChanged }
            let record = Record(accountID: accountID, petID: bundle.petID,
                                localMemoryID: remote.memoryID,
                                cloudMemoryID: remote.memoryID,
                                contentDigest: Self.digest(remote.content),
                                localActivityID: remote.sourceRef,
                                cloudActivityID: remote.sourceRef)
            if let existing = state.uploaded.first(where: {
                $0.cloudMemoryID == remote.memoryID
            }) {
                guard existing == record else {
                    throw CompanionCloudMemoryError.invalidState
                }
            } else {
                state.uploaded.append(record)
            }
        }
        state.activeGrant = grant
        state.highestConsentVersion?[bundle.petID.uuidString] = bundle.consentVersion
        try persist(state)
    }

    func withdrawConsent() throws {
        var state = try load()
        guard let grant = state.activeGrant else { return }
        state.activeGrant = nil
        state.pendingRevoke = grant
        try persist(state)
    }

    func retryPendingRevoke(
        account: CompanionAccountSession,
        deleteActivity: (@MainActor (UUID, UUID, CompanionCloudDeletionAccess)
            async throws -> Bool)? = nil,
        revoke: @MainActor (UUID, CompanionCloudDeletionAccess) async throws -> Int
    ) async throws -> Bool {
        guard account.isValid, let grant = try pendingRevoke() else { return false }
        guard account.accountID == grant.accountID else {
            throw CompanionCloudMemoryError.accountMismatch
        }
        let claim = try CompanionCloudConnectionStore(
            directory: directory, fileManager: fileManager).activeClaim()
        guard claim?.petID == grant.petID, claim?.accountID == grant.accountID else {
            // A queued whole-pet DELETE will also clear cloud memory.
            return false
        }
        let access = try CompanionCloudDeletionAccess(
            baseURL: account.baseURL, bearerToken: account.bearerToken)
        _ = try await revoke(grant.petID, access)
        let pending = try load()
        for record in pending.uploaded + pending.pendingDeletion {
            guard record.accountID == grant.accountID,
                  record.petID == grant.petID else { continue }
            if let eventID = record.cloudActivityID {
                guard let deleteActivity else { throw CompanionCloudMemoryError.invalidState }
                _ = try await deleteActivity(eventID, grant.petID, access)
            }
        }
        var state = try load()
        guard state.pendingRevoke == grant else { return false }
        state.pendingRevoke = nil
        state.uploaded.removeAll { $0.petID == grant.petID }
        state.pendingDeletion.removeAll { $0.petID == grant.petID }
        try persist(state)
        return true
    }

    /// Write before POST; a crash after server acceptance will trigger DELETE.
    @discardableResult
    func prepareUpload(_ memory: BasicMemory, cloudMemoryID: UUID = UUID(),
                       localActivityID: UUID? = nil,
                       cloudActivityID: UUID? = nil) throws -> UUID {
        guard (localActivityID == nil) == (cloudActivityID == nil) else {
            throw CompanionCloudMemoryError.invalidState
        }
        guard let claim = try CompanionCloudConnectionStore(
            directory: directory, fileManager: fileManager).activeClaim(),
              claim.petID == memory.petID else {
            throw CompanionCloudMemoryError.missingCloudClaim
        }
        var state = try load()
        guard state.activeGrant?.accountID == claim.accountID,
              state.activeGrant?.petID == memory.petID,
              state.pendingRevoke == nil else {
            throw CompanionCloudMemoryError.missingMemoryConsent
        }
        guard !state.uploaded.contains(where: { $0.localMemoryID == memory.memoryID }),
              !state.pendingDeletion.contains(where: {
                  $0.localMemoryID == memory.memoryID || $0.cloudMemoryID == cloudMemoryID
              }) else {
            throw CompanionCloudMemoryError.invalidState
        }
        state.pendingDeletion.append(Record(
            accountID: claim.accountID, petID: claim.petID,
            localMemoryID: memory.memoryID, cloudMemoryID: cloudMemoryID,
            contentDigest: Self.digest(memory.content),
            localActivityID: localActivityID, cloudActivityID: cloudActivityID))
        try persist(state)
        Self.inFlightUploads.insert(cloudMemoryID)
        return cloudMemoryID
    }

    /// Move a staged upload to uploaded only while the same local memory exists.
    /// An edit or deletion during the network request leaves DELETE queued.
    func confirmUpload(_ localMemoryID: UUID, petStore: LocalPetStore) throws {
        var state = try load()
        guard let record = state.pendingDeletion.first(where: {
            $0.localMemoryID == localMemoryID
        }) else {
            throw CompanionCloudMemoryError.invalidState
        }
        defer { Self.inFlightUploads.remove(record.cloudMemoryID) }
        let claim = try CompanionCloudConnectionStore(
            directory: directory, fileManager: fileManager).activeClaim()
        guard claim?.accountID == record.accountID, claim?.petID == record.petID else {
            throw CompanionCloudMemoryError.missingCloudClaim
        }
        guard state.activeGrant?.accountID == record.accountID,
              state.activeGrant?.petID == record.petID,
              state.pendingRevoke == nil else {
            throw CompanionCloudMemoryError.missingMemoryConsent
        }
        guard let memory = try petStore.snapshot().basicMemories.first(where: {
            $0.memoryID == localMemoryID && $0.petID == record.petID
        }), Self.digest(memory.content) == record.contentDigest else {
            throw CompanionCloudMemoryError.localMemoryChanged
        }
        state.pendingDeletion.removeAll { $0.cloudMemoryID == record.cloudMemoryID }
        state.uploaded.append(record)
        try persist(state)
    }

    /// Call after a failed POST; the staged cleanup remains durable.
    func abandonUpload(_ cloudMemoryID: UUID) {
        Self.inFlightUploads.remove(cloudMemoryID)
    }

    /// Called before local edit or deletion, including when an upload is in flight.
    func prepareMemoryRemoval(_ localMemoryID: UUID) throws {
        var state = try load()
        guard let record = state.uploaded.first(where: {
            $0.localMemoryID == localMemoryID
        }) else {
            return
        }
        state.uploaded.removeAll { $0.localMemoryID == localMemoryID }
        if !state.pendingDeletion.contains(where: {
            $0.cloudMemoryID == record.cloudMemoryID
        }) {
            state.pendingDeletion.append(record)
        }
        try persist(state)
    }

    func retryPendingDeletion(
        account: CompanionAccountSession,
        deleteActivity: (@MainActor (UUID, UUID, CompanionCloudDeletionAccess)
            async throws -> Bool)? = nil,
        delete: @MainActor (UUID, UUID, CompanionCloudDeletionAccess) async throws -> Bool
    ) async throws -> Int {
        guard account.isValid else { return 0 }
        let connection = CompanionCloudConnectionStore(
            directory: directory, fileManager: fileManager)
        if try pendingRevoke() != nil { return 0 }
        var completed = 0
        for record in try load().pendingDeletion {
            if Self.inFlightUploads.contains(record.cloudMemoryID) { continue }
            let active = try connection.activeClaim()
            if active == nil {
                // Whole-pet DELETE is responsible for clearing these records.
                continue
            }
            guard active?.petID == record.petID,
                  active?.accountID == record.accountID,
                  account.accountID == record.accountID else {
                throw CompanionCloudMemoryError.accountMismatch
            }
            let access = try CompanionCloudDeletionAccess(
                baseURL: account.baseURL, bearerToken: account.bearerToken)
            _ = try await delete(record.cloudMemoryID, record.petID, access)
            if let eventID = record.cloudActivityID {
                guard let deleteActivity else { throw CompanionCloudMemoryError.invalidState }
                _ = try await deleteActivity(eventID, record.petID, access)
            }
            var current = try load()
            current.pendingDeletion.removeAll {
                $0.cloudMemoryID == record.cloudMemoryID
            }
            try persist(current)
            completed += 1
        }
        return completed
    }

    func retryWithStoredSession() async {
        guard ((try? pendingDeletionIDs().isEmpty) == false ||
               (try? pendingRevoke()) != nil),
              let account = try? CompanionAccountKeychain().load() else { return }
        let client = CompanionCloudClient()
        _ = try? await retryPendingRevoke(account: account, deleteActivity: {
            eventID, petID, access in
            try await client.deleteActivity(eventID, for: petID, access: access)
        }) { petID, access in
            try await client.revokeMemoryConsent(for: petID, access: access)
        }
        _ = try? await retryPendingDeletion(account: account, deleteActivity: {
            eventID, petID, access in
            try await client.deleteActivity(eventID, for: petID, access: access)
        }) { memoryID, petID, access in
            try await client.deleteMemory(memoryID, for: petID, access: access)
        }
    }

    /// Called after a whole-pet DELETE acknowledgement, before its queue entry
    /// is removed. A crash can then safely retry that idempotent DELETE.
    func clearForPet(_ petID: UUID) throws {
        var state = try load()
        state.uploaded.removeAll { $0.petID == petID }
        state.pendingDeletion.removeAll { $0.petID == petID }
        if state.activeGrant?.petID == petID { state.activeGrant = nil }
        if state.pendingRevoke?.petID == petID { state.pendingRevoke = nil }
        try persist(state)
    }

    func clearForAccount(_ accountID: UUID) throws {
        var state = try load()
        let records = state.uploaded + state.pendingDeletion
        let grants = [state.activeGrant, state.pendingRevoke].compactMap { $0 }
        let petIDs = records.filter { $0.accountID == accountID }.map(\.petID) +
            grants.filter { $0.accountID == accountID }.map(\.petID)
        state.uploaded.removeAll { $0.accountID == accountID }
        state.pendingDeletion.removeAll { $0.accountID == accountID }
        if state.activeGrant?.accountID == accountID { state.activeGrant = nil }
        if state.pendingRevoke?.accountID == accountID { state.pendingRevoke = nil }
        for petID in petIDs { state.highestConsentVersion?.removeValue(forKey: petID.uuidString) }
        try persist(state)
    }

    private static func digest(_ content: String) -> String {
        SHA256.hash(data: Data(content.utf8))
            .map { String(format: "%02x", $0) }.joined()
    }

    private func load() throws -> State {
        guard fileManager.fileExists(atPath: fileURL.path) else { return .empty }
        guard var state = try? JSONDecoder().decode(
            State.self, from: Data(contentsOf: fileURL)),
              (state.uploaded + state.pendingDeletion).allSatisfy({
                  $0.contentDigest.count == 64
              }),
              (state.activeGrant?.consentVersion ?? 1) > 0,
              (state.pendingRevoke?.consentVersion ?? 1) > 0,
              (state.highestConsentVersion ?? [:]).values.allSatisfy({ $0 > 0 }) else {
            throw CompanionCloudMemoryError.invalidState
        }
        var highest = state.highestConsentVersion ?? [:]
        for grant in [state.activeGrant, state.pendingRevoke].compactMap({ $0 }) {
            highest[grant.petID.uuidString] = max(
                highest[grant.petID.uuidString] ?? 0, grant.consentVersion)
        }
        state.highestConsentVersion = highest
        return state
    }

    private func persist(_ state: State) throws {
        try fileManager.createDirectory(at: directory, withIntermediateDirectories: true)
        try JSONEncoder().encode(state).write(to: fileURL, options: .atomic)
    }
}

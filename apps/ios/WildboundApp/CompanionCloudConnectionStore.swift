import Foundation

enum CompanionCloudConnectionError: Error, Equatable {
    case invalidState
    case deletionPending
    case accountMismatch
}

/// A claim is recorded only after the server accepts it. Pending deletion is
/// written before local pet data is erased, and survives a new local hatch.
@MainActor
final class CompanionCloudConnectionStore {
    struct Claim: Codable, Equatable {
        let accountID: UUID
        let petID: UUID
        let syncConsentVersion: Int
    }

    private struct State: Codable {
        var activeClaim: Claim?
        var pendingDeletion: [Claim]
        // Retain the last version after DELETE, so the same pet can be
        // reconnected only with a new user consent version.
        var highestConsentVersion: [String: Int]?

        static var empty: State {
            State(activeClaim: nil, pendingDeletion: [], highestConsentVersion: [:])
        }
    }

    private let fileURL: URL
    private let fileManager: FileManager

    init(directory: URL, fileManager: FileManager = .default) {
        self.fileURL = directory.appendingPathComponent("cloud-connection.json")
        self.fileManager = fileManager
    }

    func recordAcceptedClaim(_ claim: Claim) throws {
        guard claim.syncConsentVersion > 0 else {
            throw CompanionCloudConnectionError.invalidState
        }
        var state = try load()
        guard state.pendingDeletion.isEmpty else {
            throw CompanionCloudConnectionError.deletionPending
        }
        if let existing = state.activeClaim {
            guard existing == claim else { throw CompanionCloudConnectionError.invalidState }
            return
        }
        guard claim.syncConsentVersion >
                (state.highestConsentVersion?[claim.petID.uuidString] ?? 0) else {
            throw CompanionCloudConnectionError.invalidState
        }
        state.activeClaim = claim
        state.highestConsentVersion?[claim.petID.uuidString] = claim.syncConsentVersion
        try persist(state)
    }

    func activeClaim() throws -> Claim? { try load().activeClaim }

    func pendingDeletions() throws -> [Claim] { try load().pendingDeletion }

    /// Only cloud bookkeeping is removed after whole-account deletion.
    func clearForAccount(_ accountID: UUID) throws {
        var state = try load()
        let claims = state.pendingDeletion + [state.activeClaim].compactMap { $0 }
        let petIDs = claims.filter { $0.accountID == accountID }.map(\.petID)
        state.pendingDeletion.removeAll { $0.accountID == accountID }
        if state.activeClaim?.accountID == accountID { state.activeClaim = nil }
        for petID in petIDs { state.highestConsentVersion?.removeValue(forKey: petID.uuidString) }
        try persist(state)
    }

    func nextSyncConsentVersion(for petID: UUID) throws -> Int {
        let state = try load()
        if let active = state.activeClaim, active.petID == petID {
            return active.syncConsentVersion
        }
        let last = state.highestConsentVersion?[petID.uuidString] ?? 0
        guard last < Int.max else { throw CompanionCloudConnectionError.invalidState }
        return last + 1
    }

    /// Idempotent; the tombstone is retained until the server acknowledges DELETE.
    func prepareLocalDeletion() throws {
        try withdrawCloudSync()
    }

    /// Withdraws cloud sync without deleting the local pet. The accepted
    /// claim remains queued until the server acknowledges its deletion.
    func withdrawCloudSync() throws {
        var state = try load()
        guard let claim = state.activeClaim else { return }
        if !state.pendingDeletion.contains(claim) {
            state.pendingDeletion.append(claim)
        }
        state.activeClaim = nil
        try persist(state)
    }

    /// A failed request leaves the durable queue intact for the next foreground visit.
    func retryPendingDeletion(
        account: CompanionAccountSession,
        delete: @MainActor (UUID, CompanionCloudDeletionAccess) async throws -> Bool
    ) async throws -> Int {
        guard account.isValid else { return 0 }
        var completed = 0
        for claim in try pendingDeletions() {
            guard claim.accountID == account.accountID else {
                throw CompanionCloudConnectionError.accountMismatch
            }
            let access = try CompanionCloudDeletionAccess(
                baseURL: account.baseURL, bearerToken: account.bearerToken)
            _ = try await delete(claim.petID, access)
            try CompanionCloudMemoryStore(
                directory: fileURL.deletingLastPathComponent(),
                fileManager: fileManager).clearForPet(claim.petID)
            var current = try load()
            current.pendingDeletion.removeAll { $0.petID == claim.petID }
            try persist(current)
            completed += 1
        }
        return completed
    }

    func retryWithStoredSession() async {
        guard (try? pendingDeletions().isEmpty) == false,
              let account = try? CompanionAccountKeychain().load() else { return }
        let client = CompanionCloudClient()
        _ = try? await retryPendingDeletion(account: account) { petID, access in
            try await client.deletePetSync(for: petID, access: access)
        }
    }

    private func load() throws -> State {
        guard fileManager.fileExists(atPath: fileURL.path) else { return .empty }
        guard var decoded = try? JSONDecoder().decode(
            State.self, from: Data(contentsOf: fileURL)),
              decoded.pendingDeletion.allSatisfy({ $0.syncConsentVersion > 0 }),
              (decoded.activeClaim?.syncConsentVersion ?? 1) > 0,
              (decoded.highestConsentVersion ?? [:]).values.allSatisfy({ $0 > 0 }) else {
            throw CompanionCloudConnectionError.invalidState
        }
        var highest = decoded.highestConsentVersion ?? [:]
        for claim in decoded.pendingDeletion + [decoded.activeClaim].compactMap({ $0 }) {
            highest[claim.petID.uuidString] = max(
                highest[claim.petID.uuidString] ?? 0, claim.syncConsentVersion)
        }
        decoded.highestConsentVersion = highest
        return decoded
    }

    private func persist(_ state: State) throws {
        try fileManager.createDirectory(
            at: fileURL.deletingLastPathComponent(), withIntermediateDirectories: true)
        try JSONEncoder().encode(state).write(to: fileURL, options: .atomic)
    }
}

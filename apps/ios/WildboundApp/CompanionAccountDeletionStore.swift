import Foundation

enum CompanionAccountDeletionError: Error, Equatable {
    case accountMismatch
    case invalidState
}

/// Durable handoff from confirmed remote deletion to local cloud bookkeeping.
/// The local pet and journal are intentionally outside this state machine.
@MainActor
final class CompanionAccountDeletionStore {
    struct Pending: Codable, Equatable {
        let accountID: UUID
        var acknowledged: Bool
    }

    private let directory: URL
    private let fileURL: URL
    private let keychain: CompanionAccountKeychain
    private let fileManager: FileManager

    init(directory: URL, keychain: CompanionAccountKeychain = CompanionAccountKeychain(),
         fileManager: FileManager = .default) {
        self.directory = directory
        self.fileURL = directory.appendingPathComponent("cloud-account-deletion.json")
        self.keychain = keychain
        self.fileManager = fileManager
    }

    func pending() throws -> Pending? {
        guard fileManager.fileExists(atPath: fileURL.path) else { return nil }
        guard let state = try? JSONDecoder().decode(
            Pending.self, from: Data(contentsOf: fileURL)) else {
            throw CompanionAccountDeletionError.invalidState
        }
        return state
    }

    func delete(account: CompanionAccountSession,
                remote: @MainActor (CompanionAccountSession) async throws -> Void) async throws {
        if let existing = try pending() {
            guard existing.accountID == account.accountID else {
                throw CompanionAccountDeletionError.accountMismatch
            }
            if existing.acknowledged {
                try finishAcknowledgedDeletion()
                return
            }
        } else {
            try persist(Pending(accountID: account.accountID, acknowledged: false))
        }
        try await remote(account)
        try persist(Pending(accountID: account.accountID, acknowledged: true))
        try finishAcknowledgedDeletion()
    }

    /// Safe to run on every screen load after a successful server reply.
    func finishAcknowledgedDeletion() throws {
        guard let state = try pending(), state.acknowledged else { return }
        try CompanionCloudMemoryStore(directory: directory,
                                      fileManager: fileManager).clearForAccount(state.accountID)
        try CompanionCloudConnectionStore(directory: directory,
                                          fileManager: fileManager).clearForAccount(state.accountID)
        if try keychain.load()?.accountID == state.accountID { try keychain.delete() }
        try fileManager.removeItem(at: fileURL)
    }

    private func persist(_ state: Pending) throws {
        try fileManager.createDirectory(at: directory, withIntermediateDirectories: true)
        try JSONEncoder().encode(state).write(to: fileURL, options: .atomic)
    }
}

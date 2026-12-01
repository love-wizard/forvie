import Foundation
import Security
import XCTest
@testable import WildboundApp

private final class DeletionKeychainAccess: CompanionKeychainAccess {
    var data: Data?

    func update(_ query: CFDictionary, data: Data) -> OSStatus {
        guard self.data != nil else { return errSecItemNotFound }
        self.data = data
        return errSecSuccess
    }

    func add(_ attributes: CFDictionary) -> OSStatus {
        data = (attributes as NSDictionary)[kSecValueData] as? Data
        return errSecSuccess
    }

    func read(_ query: CFDictionary) -> (OSStatus, Data?) {
        data.map { (errSecSuccess, $0) } ?? (errSecItemNotFound, nil)
    }

    func delete(_ query: CFDictionary) -> OSStatus {
        data = nil
        return errSecSuccess
    }
}

@MainActor
final class CompanionAccountDeletionStoreTests: XCTestCase {
    private func directory() -> URL {
        FileManager.default.temporaryDirectory
            .appendingPathComponent("WildboundAccountDeletion-\(UUID())", isDirectory: true)
    }

    private func account(_ id: UUID) -> CompanionAccountSession {
        CompanionAccountSession(accountID: id, bearerToken: "private-session-token",
                                expiresAt: Date().addingTimeInterval(3600),
                                baseURL: URL(string: "https://api.example.test")!)
    }

    func testFailureRetainsRequestAndAcknowledgementClearsOnlyCloudState() async throws {
        let folder = directory()
        defer { try? FileManager.default.removeItem(at: folder) }
        let petStore = LocalPetStore(directory: folder)
        let petID = try petStore.createDemoIdentity().petID
        let user = account(UUID())
        let connection = CompanionCloudConnectionStore(directory: folder)
        try connection.recordAcceptedClaim(.init(accountID: user.accountID,
                                                  petID: petID, syncConsentVersion: 1))
        let memory = CompanionCloudMemoryStore(directory: folder)
        try memory.recordAcceptedGrant(.init(accountID: user.accountID,
                                             petID: petID, consentVersion: 1))
        let fakeKeychain = DeletionKeychainAccess()
        let keychain = CompanionAccountKeychain(access: fakeKeychain)
        try keychain.save(user)
        let deletion = CompanionAccountDeletionStore(directory: folder, keychain: keychain)

        do {
            try await deletion.delete(account: user) { _ in
                throw URLError(.notConnectedToInternet)
            }
            XCTFail("Offline deletion must remain pending")
        } catch is URLError { }
        XCTAssertEqual(try deletion.pending(), .init(accountID: user.accountID,
                                                     acknowledged: false))
        XCTAssertEqual(try connection.activeClaim()?.petID, petID)
        XCTAssertNotNil(try memory.activeGrant())
        XCTAssertEqual(try keychain.load(), user)
        let marker = try String(contentsOf: folder.appendingPathComponent(
            "cloud-account-deletion.json"), encoding: .utf8)
        XCTAssertFalse(marker.contains(user.bearerToken))

        var remoteCalls = 0
        try await deletion.delete(account: user) { session in
            XCTAssertEqual(session.accountID, user.accountID)
            remoteCalls += 1
        }
        XCTAssertEqual(remoteCalls, 1)
        XCTAssertNil(try deletion.pending())
        XCTAssertNil(try connection.activeClaim())
        XCTAssertNil(try memory.activeGrant())
        XCTAssertNil(try keychain.load())
        XCTAssertEqual(try petStore.snapshot().identity?.petID, petID)
    }

    func testAcknowledgedCrashRecoveryDoesNotRepeatRemoteRequest() async throws {
        let folder = directory()
        defer { try? FileManager.default.removeItem(at: folder) }
        let user = account(UUID())
        let fakeKeychain = DeletionKeychainAccess()
        let keychain = CompanionAccountKeychain(access: fakeKeychain)
        try keychain.save(user)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        try JSONEncoder().encode(CompanionAccountDeletionStore.Pending(
            accountID: user.accountID, acknowledged: true)).write(
                to: folder.appendingPathComponent("cloud-account-deletion.json"))
        let deletion = CompanionAccountDeletionStore(directory: folder, keychain: keychain)
        try await deletion.delete(account: user) { _ in
            XCTFail("Server already acknowledged deletion")
        }
        XCTAssertNil(try deletion.pending())
        XCTAssertNil(try keychain.load())
    }

    func testDifferentAccountCannotTakeOverPendingDeletion() async throws {
        let folder = directory()
        defer { try? FileManager.default.removeItem(at: folder) }
        let deletion = CompanionAccountDeletionStore(directory: folder)
        let original = account(UUID())
        do {
            try await deletion.delete(account: original) { _ in
                throw URLError(.notConnectedToInternet)
            }
        } catch is URLError { }
        do {
            try await deletion.delete(account: account(UUID())) { _ in
                XCTFail("Wrong account must not call server")
            }
            XCTFail("Wrong account must be rejected")
        } catch CompanionAccountDeletionError.accountMismatch { }
        XCTAssertEqual(try deletion.pending()?.accountID, original.accountID)
    }
}

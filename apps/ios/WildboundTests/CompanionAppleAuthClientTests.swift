import Foundation
import Security
import XCTest
@testable import WildboundApp

private final class AppleAuthURLProtocol: URLProtocol {
    struct CapturedRequest {
        let path: String
        let method: String
        let authorization: String?
        let body: [String: Any]
    }

    private static let lock = NSLock()
    private static var requests: [CapturedRequest] = []
    static let challengeID = UUID(uuidString: "00000000-0000-0000-0000-000000000041")!
    static let accountID = UUID(uuidString: "00000000-0000-0000-0000-000000000042")!

    static func reset() {
        lock.lock()
        defer { lock.unlock() }
        requests = []
    }

    static func captured() -> [CapturedRequest] {
        lock.lock()
        defer { lock.unlock() }
        return requests
    }

    override class func canInit(with request: URLRequest) -> Bool { true }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }
    override func stopLoading() { }

    override func startLoading() {
        var payload = request.httpBody ?? Data()
        if payload.isEmpty, let stream = request.httpBodyStream {
            stream.open()
            defer { stream.close() }
            var buffer = [UInt8](repeating: 0, count: 4096)
            while true {
                let count = stream.read(&buffer, maxLength: buffer.count)
                if count <= 0 { break }
                payload.append(contentsOf: buffer.prefix(count))
            }
        }
        let body = (try? JSONSerialization.jsonObject(with: payload)
            as? [String: Any]) ?? [:]
        Self.lock.lock()
        Self.requests.append(CapturedRequest(
            path: request.url!.path,
            method: request.httpMethod ?? "",
            authorization: request.value(forHTTPHeaderField: "Authorization"),
            body: body))
        Self.lock.unlock()
        let reply: String
        switch request.url!.path {
        case "/v1/auth/apple/challenge":
            reply = "{\"challenge_id\":\"\(Self.challengeID)\",\"nonce\":\"server-nonce\"}"
        case "/v1/auth/apple/exchange":
            reply = "{\"account_id\":\"\(Self.accountID)\",\"bearer_token\":\"wildbound-secret\",\"expires_at\":\"2099-01-01T00:00:00.123456+00:00\"}"
        case "/v1/auth/pets/claim":
            reply = "{\"claimed\":true,\"pet_id\":\"\(body["pet_id"] as? String ?? "")\"}"
        case "/v1/auth/account":
            reply = "{\"deleted\":true}"
        case "/v1/auth/pet":
            reply = """
            {"schema_version":1,"sync_consent_version":2,
            "identity":{"schema_version":1,
            "pet_id":"00000000-0000-0000-0000-000000000043",
            "species":"forest_spirit","asset_version":"\(WidgetSnapshot.forestSpiritAssetVersion)",
            "identity_origin":"demo","sync_consent_version":2},
            "persona":{"schema_version":1,
            "pet_id":"00000000-0000-0000-0000-000000000043",
            "persona_version":3,"tone_preference":"warm"}}
            """
        case "/v1/auth/pet/memory-recovery":
            reply = """
            {"schema_version":1,
            "pet_id":"00000000-0000-0000-0000-000000000043",
            "consent_version":2,
            "activities":[{"schema_version":1,
            "event_id":"00000000-0000-0000-0000-000000000044",
            "pet_id":"00000000-0000-0000-0000-000000000043",
            "source_type":"user_report","activity_type":"walk",
            "started_at":"2026-11-30T08:00:00+00:00",
            "ended_at":"2026-11-30T08:30:00+00:00",
            "dedup_key":"cloud-memory:44","consent_version":2}],
            "memories":[{"memory_id":"00000000-0000-0000-0000-000000000045",
            "pet_id":"00000000-0000-0000-0000-000000000043",
            "source_type":"user_report",
            "source_ref":"00000000-0000-0000-0000-000000000044",
            "content":"A quiet walk","user_confirmed":true,"consent_version":2}]}
            """
        default:
            XCTFail("Unexpected auth endpoint")
            reply = "{}"
        }
        let response = HTTPURLResponse(url: request.url!, statusCode: 200,
                                       httpVersion: nil,
                                       headerFields: ["Content-Type": "application/json"])!
        client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
        client?.urlProtocol(self, didLoad: Data(reply.utf8))
        client?.urlProtocolDidFinishLoading(self)
    }
}

private final class FakeKeychainAccess: CompanionKeychainAccess {
    var data: Data?

    func update(_ query: CFDictionary, data: Data) -> OSStatus {
        guard self.data != nil else { return errSecItemNotFound }
        self.data = data
        return errSecSuccess
    }

    func add(_ attributes: CFDictionary) -> OSStatus {
        data = (attributes as NSDictionary)[kSecValueData] as? Data
        return data == nil ? errSecParam : errSecSuccess
    }

    func read(_ query: CFDictionary) -> (OSStatus, Data?) {
        guard let data else { return (errSecItemNotFound, nil) }
        return (errSecSuccess, data)
    }

    func delete(_ query: CFDictionary) -> OSStatus {
        guard data != nil else { return errSecItemNotFound }
        data = nil
        return errSecSuccess
    }
}

final class CompanionAppleAuthClientTests: XCTestCase {
    private func client() throws -> CompanionAppleAuthClient {
        let configuration = URLSessionConfiguration.ephemeral
        configuration.protocolClasses = [AppleAuthURLProtocol.self]
        return try CompanionAppleAuthClient(
            baseURL: URL(string: "https://api.example.test")!,
            session: URLSession(configuration: configuration))
    }

    func testChallengeExchangeAndConfirmedPetClaimUseMinimalContract() async throws {
        AppleAuthURLProtocol.reset()
        let auth = try client()
        let challenge = try await auth.fetchChallenge()
        XCTAssertEqual(challenge.nonce, "server-nonce")
        let account = try await auth.exchange(
            identityToken: Data("signed-apple-token".utf8), challenge: challenge)
        XCTAssertEqual(account.accountID, AppleAuthURLProtocol.accountID)
        XCTAssertEqual(account.bearerToken, "wildbound-secret")
        XCTAssertTrue(account.isValid)
        let petID = UUID()
        let claimed = try await auth.claimPet(petID, syncConsentVersion: 1,
                                              confirmedByUser: true, account: account)
        XCTAssertTrue(claimed)

        let requests = AppleAuthURLProtocol.captured()
        XCTAssertEqual(requests.map(\.path), [
            "/v1/auth/apple/challenge", "/v1/auth/apple/exchange",
            "/v1/auth/pets/claim",
        ])
        XCTAssertNil(requests[0].authorization)
        XCTAssertNil(requests[1].authorization)
        XCTAssertEqual(requests[1].body["schema_version"] as? Int, 1)
        XCTAssertEqual(requests[1].body["challenge_id"] as? String,
                       AppleAuthURLProtocol.challengeID.uuidString)
        XCTAssertEqual(requests[1].body["identity_token"] as? String,
                       "signed-apple-token")
        XCTAssertEqual(requests[2].authorization, "Bearer wildbound-secret")
        XCTAssertEqual(requests[2].body["pet_id"] as? String, petID.uuidString)
        XCTAssertEqual(requests[2].body["confirmed"] as? Bool, true)
        XCTAssertEqual(requests[2].body["sync_consent_version"] as? Int, 1)
    }

    func testInvalidInputsAndUnconfirmedSyncNeverSendRequests() async throws {
        AppleAuthURLProtocol.reset()
        XCTAssertThrowsError(try CompanionAppleAuthClient(
            baseURL: URL(string: "http://api.example.test")!))
        let auth = try client()
        let challenge = CompanionAppleChallenge(
            challengeID: AppleAuthURLProtocol.challengeID, nonce: "nonce")
        do {
            _ = try await auth.exchange(identityToken: Data(), challenge: challenge)
            XCTFail("Empty Apple token must not be sent")
        } catch let error as CompanionAuthError {
            XCTAssertEqual(error, .invalidIdentityToken)
        }
        let account = CompanionAccountSession(
            accountID: AppleAuthURLProtocol.accountID, bearerToken: "wildbound-secret",
            expiresAt: Date().addingTimeInterval(3600),
            baseURL: URL(string: "https://api.example.test")!)
        do {
            _ = try await auth.claimPet(UUID(), syncConsentVersion: 1,
                                        confirmedByUser: false, account: account)
            XCTFail("Pet claim must require current user confirmation")
        } catch let error as CompanionAuthError {
            XCTAssertEqual(error, .unconfirmedSync)
        }
        XCTAssertTrue(AppleAuthURLProtocol.captured().isEmpty)
    }

    func testConfirmedAccountDeletionUsesAuthenticatedDelete() async throws {
        AppleAuthURLProtocol.reset()
        let auth = try client()
        let account = CompanionAccountSession(
            accountID: AppleAuthURLProtocol.accountID, bearerToken: "wildbound-secret",
            expiresAt: Date().addingTimeInterval(3600),
            baseURL: URL(string: "https://api.example.test")!)
        do {
            try await auth.deleteAccount(confirmedByUser: false, account: account)
            XCTFail("Deletion needs explicit user confirmation")
        } catch let error as CompanionAuthError {
            XCTAssertEqual(error, .unconfirmedSync)
        }
        XCTAssertTrue(AppleAuthURLProtocol.captured().isEmpty)
        try await auth.deleteAccount(confirmedByUser: true, account: account)
        let request = try XCTUnwrap(AppleAuthURLProtocol.captured().first)
        XCTAssertEqual(request.path, "/v1/auth/account")
        XCTAssertEqual(request.method, "DELETE")
        XCTAssertEqual(request.authorization, "Bearer wildbound-secret")
        XCTAssertEqual(request.body["schema_version"] as? Int, 1)
        XCTAssertEqual(request.body["confirmed"] as? Bool, true)
    }

    func testCloudPetReadUsesAccountBearerAndDecodesIdentityAndTone() async throws {
        AppleAuthURLProtocol.reset()
        let auth = try client()
        let account = CompanionAccountSession(
            accountID: AppleAuthURLProtocol.accountID, bearerToken: "wildbound-secret",
            expiresAt: Date().addingTimeInterval(3600),
            baseURL: URL(string: "https://api.example.test")!)
        let pet = try await auth.fetchCloudPet(account: account)
        XCTAssertEqual(pet.identity.petID.uuidString,
                       "00000000-0000-0000-0000-000000000043")
        XCTAssertEqual(pet.identity.assetVersion, WidgetSnapshot.forestSpiritAssetVersion)
        XCTAssertEqual(pet.syncConsentVersion, 2)
        XCTAssertEqual(pet.persona?.version, 3)
        XCTAssertEqual(pet.persona?.tonePreference, .warm)
        let request = try XCTUnwrap(AppleAuthURLProtocol.captured().first)
        XCTAssertEqual(request.path, "/v1/auth/pet")
        XCTAssertEqual(request.method, "GET")
        XCTAssertEqual(request.authorization, "Bearer wildbound-secret")
    }

    func testSharedMemoryRecoveryReadKeepsSourceAndConsentVersion() async throws {
        AppleAuthURLProtocol.reset()
        let auth = try client()
        let account = CompanionAccountSession(
            accountID: AppleAuthURLProtocol.accountID, bearerToken: "wildbound-secret",
            expiresAt: Date().addingTimeInterval(3600),
            baseURL: URL(string: "https://api.example.test")!)
        let bundle = try await auth.fetchSharedMemories(account: account)
        XCTAssertEqual(bundle.consentVersion, 2)
        XCTAssertEqual(bundle.activities.count, 1)
        XCTAssertEqual(bundle.memories.count, 1)
        XCTAssertEqual(bundle.memories[0].sourceRef, bundle.activities[0].eventID)
        XCTAssertEqual(bundle.memories[0].content, "A quiet walk")
        let request = try XCTUnwrap(AppleAuthURLProtocol.captured().first)
        XCTAssertEqual(request.path, "/v1/auth/pet/memory-recovery")
        XCTAssertEqual(request.method, "GET")
        XCTAssertEqual(request.authorization, "Bearer wildbound-secret")
    }

    func testAccountSessionIsStoredInKeychainAndExpiredSessionIsRemoved() throws {
        let fake = FakeKeychainAccess()
        let keychain = CompanionAccountKeychain(service: "com.wildbound.test.\(UUID())",
                                                access: fake)
        let account = CompanionAccountSession(
            accountID: UUID(), bearerToken: "private-session-token",
            expiresAt: Date().addingTimeInterval(3600),
            baseURL: URL(string: "https://api.example.test")!)
        XCTAssertNil(try keychain.load())
        try keychain.save(account)
        XCTAssertEqual(try keychain.load(), account)
        XCTAssertFalse(String(data: try XCTUnwrap(fake.data), encoding: .utf8)?.contains(
            "signed-apple-token") ?? false)
        try keychain.delete()
        XCTAssertNil(try keychain.load())
        XCTAssertThrowsError(try keychain.save(CompanionAccountSession(
            accountID: account.accountID, bearerToken: account.bearerToken,
            expiresAt: Date().addingTimeInterval(-1), baseURL: account.baseURL)))
    }
}

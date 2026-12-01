import Foundation
import XCTest
@testable import WildboundApp

private final class OnboardingURLProtocol: URLProtocol {
    private static let lock = NSLock()
    private static var paths: [String] = []
    private static var claimVersions: [Int] = []
    private static var failingPath: String?
    private static var wrongReplyPath: String?

    static func reset(failingPath: String? = nil, wrongReplyPath: String? = nil) {
        lock.lock()
        paths = []
        claimVersions = []
        self.failingPath = failingPath
        self.wrongReplyPath = wrongReplyPath
        lock.unlock()
    }

    static func requestedPaths() -> [String] {
        lock.lock()
        defer { lock.unlock() }
        return paths
    }

    static func requestedClaimVersions() -> [Int] {
        lock.lock()
        defer { lock.unlock() }
        return claimVersions
    }

    override class func canInit(with request: URLRequest) -> Bool { true }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }
    override func stopLoading() { }

    override func startLoading() {
        let path = request.url!.path
        var data = request.httpBody ?? Data()
        if data.isEmpty, let stream = request.httpBodyStream {
            stream.open()
            defer { stream.close() }
            var buffer = [UInt8](repeating: 0, count: 4096)
            while true {
                let count = stream.read(&buffer, maxLength: buffer.count)
                if count <= 0 { break }
                data.append(contentsOf: buffer.prefix(count))
            }
        }
        let payload = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any]
        Self.lock.lock()
        Self.paths.append(path)
        if path == "/v1/auth/pets/claim",
           let version = payload?["sync_consent_version"] as? Int {
            Self.claimVersions.append(version)
        }
        let fail = Self.failingPath == path
        let wrongReply = Self.wrongReplyPath == path
        Self.lock.unlock()
        let body: String
        if path == "/v1/auth/pets/claim" {
            let petID = payload?["pet_id"] as? String ?? ""
            body = "{\"claimed\":true,\"pet_id\":\"\(petID)\"}"
        } else if path.hasSuffix("/persona") {
            let petID = wrongReply ? UUID().uuidString
                : request.url!.pathComponents.dropLast().last ?? ""
            body = "{\"changed\":true,\"pet_id\":\"\(petID)\",\"persona_version\":1}"
        } else {
            let objectID = wrongReply ? UUID().uuidString
                : payload?["pet_id"] as? String ?? ""
            body = "{\"created\":true,\"object_id\":\"\(objectID)\"}"
        }
        let response = HTTPURLResponse(url: request.url!, statusCode: fail ? 503 : 200,
                                       httpVersion: nil,
                                       headerFields: ["Content-Type": "application/json"])!
        client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
        client?.urlProtocol(self, didLoad: Data(body.utf8))
        client?.urlProtocolDidFinishLoading(self)
    }
}

@MainActor
final class CompanionCloudOnboardingTests: XCTestCase {
    private func fixture() throws -> (CompanionCloudOnboarding,
                                      CompanionAccountSession, URL, UUID) {
        let folder = FileManager.default.temporaryDirectory
            .appendingPathComponent("WildboundOnboarding-\(UUID())", isDirectory: true)
        let petStore = LocalPetStore(directory: folder)
        let petID = try petStore.createDemoIdentity().petID
        let configuration = URLSessionConfiguration.ephemeral
        configuration.protocolClasses = [OnboardingURLProtocol.self]
        let network = URLSession(configuration: configuration)
        let baseURL = URL(string: "https://api.example.test")!
        let onboarding = CompanionCloudOnboarding(
            auth: try CompanionAppleAuthClient(baseURL: baseURL, session: network),
            cloud: CompanionCloudClient(session: network), petStore: petStore,
            connectionStore: CompanionCloudConnectionStore(directory: folder))
        let account = CompanionAccountSession(
            accountID: UUID(), bearerToken: "opaque-session",
            expiresAt: Date().addingTimeInterval(3600), baseURL: baseURL)
        return (onboarding, account, folder, petID)
    }

    func testSeparateConfirmationUploadsOnlyIdentityAndPersona() async throws {
        OnboardingURLProtocol.reset()
        let (onboarding, account, folder, petID) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        do {
            try await onboarding.saveIdentityAndPersona(account: account,
                                                        confirmedByUser: false)
            XCTFail("Cloud upload requires a separate confirmation")
        } catch CompanionAuthError.unconfirmedSync { }
        XCTAssertTrue(OnboardingURLProtocol.requestedPaths().isEmpty)

        try await onboarding.saveIdentityAndPersona(account: account,
                                                    confirmedByUser: true)
        XCTAssertEqual(OnboardingURLProtocol.requestedPaths(), [
            "/v1/auth/pets/claim", "/v1/identities", "/v1/pets/\(petID)/persona"
        ])
        let claim = try CompanionCloudConnectionStore(directory: folder).activeClaim()
        XCTAssertEqual(claim?.petID, petID)
        XCTAssertEqual(claim?.accountID, account.accountID)
    }

    func testFailedIdentityUploadRetainsAcceptedClaimForRetryOrDeletion() async throws {
        OnboardingURLProtocol.reset(failingPath: "/v1/identities")
        let (onboarding, account, folder, petID) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        do {
            try await onboarding.saveIdentityAndPersona(account: account,
                                                        confirmedByUser: true)
            XCTFail("Server failure should be visible")
        } catch CompanionCloudError.httpStatus(503) { }
        XCTAssertEqual(try CompanionCloudConnectionStore(directory: folder)
            .activeClaim()?.petID, petID)
        OnboardingURLProtocol.reset()
        try await onboarding.saveIdentityAndPersona(account: account,
                                                    confirmedByUser: true)
        XCTAssertEqual(OnboardingURLProtocol.requestedPaths().count, 3)
    }

    func testDifferentAccountCannotReclaimExistingConnection() async throws {
        OnboardingURLProtocol.reset()
        let (onboarding, account, folder, petID) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        try CompanionCloudConnectionStore(directory: folder).recordAcceptedClaim(
            .init(accountID: UUID(), petID: petID, syncConsentVersion: 1))
        do {
            try await onboarding.saveIdentityAndPersona(account: account,
                                                        confirmedByUser: true)
            XCTFail("Existing cloud ownership must be checked before claim")
        } catch CompanionCloudOnboardingError.sessionMismatch { }
        XCTAssertTrue(OnboardingURLProtocol.requestedPaths().isEmpty)
    }

    func testWrongIdentityReceiptCannotReportSavedCompanion() async throws {
        OnboardingURLProtocol.reset(wrongReplyPath: "/v1/identities")
        let (onboarding, account, folder, petID) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        do {
            try await onboarding.saveIdentityAndPersona(account: account,
                                                        confirmedByUser: true)
            XCTFail("Wrong object receipt must fail")
        } catch CompanionCloudError.invalidResponse { }
        XCTAssertEqual(OnboardingURLProtocol.requestedPaths(), [
            "/v1/auth/pets/claim", "/v1/identities"
        ])
        XCTAssertEqual(try CompanionCloudConnectionStore(directory: folder)
            .activeClaim()?.petID, petID)
    }

    func testReconnectionAfterCloudDeletionUsesFreshConsentVersion() async throws {
        OnboardingURLProtocol.reset()
        let (onboarding, account, folder, petID) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        try await onboarding.saveIdentityAndPersona(account: account,
                                                    confirmedByUser: true)
        let connection = CompanionCloudConnectionStore(directory: folder)
        try connection.withdrawCloudSync()
        _ = try await connection.retryPendingDeletion(account: account) { _, _ in true }
        XCTAssertEqual(try connection.nextSyncConsentVersion(for: petID), 2)
        try await onboarding.saveIdentityAndPersona(account: account,
                                                    confirmedByUser: true)
        XCTAssertEqual(OnboardingURLProtocol.requestedClaimVersions(), [1, 2])
    }
}

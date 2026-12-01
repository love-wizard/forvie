import Foundation
import XCTest
@testable import WildboundApp

private final class CloudURLProtocol: URLProtocol {
    struct CapturedRequest {
        let url: URL
        let method: String?
        let authorization: String?
        let body: Data
    }

    private static var requests: [CapturedRequest] = []
    private static let lock = NSLock()

    static func reset() {
        lock.lock()
        defer { lock.unlock() }
        requests = []
    }

    static func snapshot() -> [CapturedRequest] {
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
        Self.lock.lock()
        Self.requests.append(CapturedRequest(
            url: request.url!, method: request.httpMethod,
            authorization: request.value(forHTTPHeaderField: "Authorization"),
            body: payload))
        Self.lock.unlock()
        let isPersona = request.url?.path.hasSuffix("/persona") == true
        let isIntent = request.url?.path.hasSuffix("/intent") == true
        let petID = request.url?.pathComponents.dropLast().last ?? ""
        let isMemoryRevocation = request.httpMethod == "DELETE" &&
            request.url?.path.hasSuffix("/memory-consent") == true
        let isSyncDeletion = request.httpMethod == "DELETE" &&
            request.url?.path.contains("/v1/sync/pets/") == true
        let isMemoryDeletion = request.httpMethod == "DELETE" &&
            request.url?.path.contains("/memories/") == true
        let isActivityDeletion = request.httpMethod == "DELETE" &&
            request.url?.path.contains("/activities/") == true
        let isMemoryEdit = request.httpMethod == "PATCH" &&
            request.url?.path.contains("/memories/") == true
        let isMemoryRead = request.httpMethod == "GET" &&
            (request.url?.path.hasSuffix("/memories") == true ||
             request.url?.path.hasSuffix("/memories/export") == true)
        let body: String
        if isMemoryRead {
            let components = request.url!.pathComponents
            let readPetID = request.url!.path.hasSuffix("/export")
                ? components.dropLast(2).last! : components.dropLast().last!
            body = "[{\"memory_id\":\"00000000-0000-0000-0000-000000000001\",\"pet_id\":\"\(readPetID)\",\"source_type\":\"fictional_event\",\"source_ref\":\"00000000-0000-0000-0000-000000000002\",\"content\":\"A paper butterfly\",\"user_confirmed\":true,\"consent_version\":2}]"
        } else if isMemoryRevocation {
            body = "{\"deleted_count\":2,\"pet_id\":\"\(petID)\"}"
        } else if isMemoryDeletion || isActivityDeletion {
            let memoryPetID = request.url!.pathComponents.dropLast(2).last ?? ""
            body = "{\"deleted\":true,\"pet_id\":\"\(memoryPetID)\"}"
        } else if isMemoryEdit {
            body = "{\"changed\":true,\"memory_id\":\"\(request.url!.lastPathComponent)\"}"
        } else if isSyncDeletion {
            body = "{\"deleted\":true,\"pet_id\":\"\(request.url!.lastPathComponent)\"}"
        } else if isPersona {
            let payload = (try? JSONSerialization.jsonObject(with: payload)) as? [String: Any]
            let version = payload?["persona_version"] as? Int ?? 1
            body = "{\"changed\":true,\"pet_id\":\"\(petID)\",\"persona_version\":\(version)}"
        } else if isIntent {
            body = #"{"policy_version":1,"decision":"deliver","intent":"recap","memory_ref":null,"tone":"quiet"}"#
        } else {
            let payload = (try? JSONSerialization.jsonObject(with: payload)) as? [String: Any]
            let objectID = payload?["memory_id"] as? String ??
                payload?["event_id"] as? String ??
                payload?["pet_id"] as? String ?? petID
            body = "{\"created\":true,\"object_id\":\"\(objectID)\"}"
        }
        let response = HTTPURLResponse(url: request.url!, statusCode: 200,
                                       httpVersion: nil,
                                       headerFields: ["Content-Type": "application/json"])!
        client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
        client?.urlProtocol(self, didLoad: Data(body.utf8))
        client?.urlProtocolDidFinishLoading(self)
    }
}

final class CompanionCloudClientTests: XCTestCase {
    private func fixture() throws -> (CompanionCloudClient, CompanionCloudAccess,
                                      PetIdentity, ActivityEvent, BasicMemory) {
        let configuration = URLSessionConfiguration.ephemeral
        configuration.protocolClasses = [CloudURLProtocol.self]
        let client = CompanionCloudClient(session: URLSession(configuration: configuration))
        let access = try CompanionCloudAccess(baseURL: URL(string: "https://api.example.test")!,
                                              bearerToken: "account-token", syncConsentVersion: 3,
                                              memoryConsentVersion: 2)
        let petID = UUID()
        let identity = PetIdentity(petID: petID, species: "forest_spirit",
                                   assetVersion: "forest-01-v1", identityOrigin: .demo,
                                   genomeVersion: nil, appearanceSignature: nil)
        let eventID = UUID()
        let endedAt = Date(timeIntervalSince1970: 1_800_000_000)
        let activity = ActivityEvent(eventID: eventID, petID: petID,
                                     sourceType: .userReport, activityType: "walk",
                                     startedAt: endedAt.addingTimeInterval(-1800),
                                     endedAt: endedAt,
                                     dedupKey: "manual:\(eventID)", consentVersion: 0)
        let memory = BasicMemory(memoryID: UUID(), petID: petID,
                                 sourceType: .fictionalEvent,
                                 sourceRef: eventID.uuidString,
                                 content: "A paper butterfly", consentVersion: 0,
                                 createdAt: endedAt)
        return (client, access, identity, activity, memory)
    }

    private func body(_ request: CloudURLProtocol.CapturedRequest) throws -> [String: Any] {
        try XCTUnwrap(JSONSerialization.jsonObject(with: request.body)
            as? [String: Any])
    }

    func testUploadsOnlyMinimalContractAndDecodesIntent() async throws {
        CloudURLProtocol.reset()
        let (client, access, identity, activity, memory) = try fixture()
        try await client.uploadIdentity(identity, access: access)
        try await client.uploadPersona(PetPersona.initial(for: identity.petID), access: access)
        try await client.uploadActivity(activity, access: access)
        try await client.grantMemoryConsent(for: identity.petID, confirmedByUser: true,
                                            access: access)
        try await client.uploadMemory(memory, linkedActivity: activity,
                                      confirmedByUser: true, access: access)
        let intent = try await client.requestIntent(for: activity.eventID,
                                                    petID: identity.petID,
                                                    personaVersion: 1, access: access)
        XCTAssertEqual(intent.decision, "deliver")
        let requests = CloudURLProtocol.snapshot()
        XCTAssertEqual(requests.count, 6)
        XCTAssertEqual(requests.map { $0.url.path }, [
            "/v1/identities", "/v1/pets/\(identity.petID)/persona", "/v1/activities",
            "/v1/pets/\(identity.petID)/memory-consent",
            "/v1/pets/\(identity.petID)/memories",
            "/v1/pets/\(identity.petID)/intent",
        ])
        XCTAssertTrue(requests.allSatisfy {
            $0.authorization == "Bearer account-token"
        })
        let activityBody = try body(requests[2])
        XCTAssertEqual(activityBody["source_type"] as? String, "user_report")
        XCTAssertEqual(activityBody["consent_version"] as? Int, 3)
        XCTAssertNil(activityBody["fictional_encounters"])
        XCTAssertNil(activityBody["linked_to_event_id"])
        XCTAssertNil(activityBody["route"])
        XCTAssertNil(activityBody["heart_rate"])
        let memoryBody = try body(requests[4])
        XCTAssertEqual(memoryBody["consent_version"] as? Int, 2)
        XCTAssertEqual(memoryBody["user_confirmed"] as? Bool, true)
        XCTAssertEqual(memoryBody["source_ref"] as? String, activity.eventID.uuidString)
        let intentBody = try body(requests[5])
        XCTAssertEqual(Set(intentBody.keys), Set(["schema_version", "event_id",
                                                  "persona_version", "policy_version",
                                                  "consent_version"]))
    }

    func testRequiresAccessAndRejectsUnverifiedOrUnconfirmedUploads() async throws {
        XCTAssertThrowsError(try CompanionCloudAccess(
            baseURL: URL(string: "http://api.example.test")!, bearerToken: "token",
            syncConsentVersion: 1, memoryConsentVersion: 1))
        XCTAssertThrowsError(try CompanionCloudAccess(
            baseURL: URL(string: "https://api.example.test")!, bearerToken: " ",
            syncConsentVersion: 1, memoryConsentVersion: 1))
        let (client, access, identity, activity, memory) = try fixture()
        let healthEvent = ActivityEvent(eventID: activity.eventID,
                                        petID: activity.petID, sourceType: .verifiedActivity,
                                        activityType: "walk", startedAt: activity.startedAt,
                                        endedAt: activity.endedAt,
                                        dedupKey: activity.dedupKey, consentVersion: 1)
        do {
            try await client.uploadActivity(healthEvent, access: access)
            XCTFail("HealthKit activity must remain local")
        } catch let error as CompanionCloudError {
            XCTAssertEqual(error, .unsupportedActivity)
        }
        do {
            try await client.uploadMemory(memory, linkedActivity: activity,
                                          confirmedByUser: false, access: access)
            XCTFail("Memory upload requires current user confirmation")
        } catch let error as CompanionCloudError {
            XCTAssertEqual(error, .unconfirmedMemory)
        }
        do {
            try await client.uploadMemory(memory, linkedActivity: healthEvent,
                                          confirmedByUser: true, access: access)
            XCTFail("Unverified source must remain local")
        } catch let error as CompanionCloudError {
            XCTAssertEqual(error, .invalidMemorySource)
        }
        do {
            try await client.uploadMemory(
                BasicMemory(memoryID: memory.memoryID, petID: memory.petID,
                            sourceType: memory.sourceType, sourceRef: memory.sourceRef,
                            content: " \n ", consentVersion: memory.consentVersion,
                            createdAt: memory.createdAt),
                linkedActivity: activity, confirmedByUser: true, access: access)
            XCTFail("Blank memory text must be rejected before upload")
        } catch let error as CompanionCloudError {
            XCTAssertEqual(error, .invalidMemoryContent)
        }
        XCTAssertEqual(identity.petID, activity.petID)
    }

    func testRevocationAndSyncDeletionWorkWithoutActiveConsentVersions() async throws {
        CloudURLProtocol.reset()
        let (client, _, identity, _, _) = try fixture()
        let deletion = try CompanionCloudDeletionAccess(
            baseURL: URL(string: "https://api.example.test")!, bearerToken: "account-token")
        let deletedMemories = try await client.revokeMemoryConsent(for: identity.petID,
                                                                   access: deletion)
        let deletedSync = try await client.deletePetSync(for: identity.petID, access: deletion)
        XCTAssertEqual(deletedMemories, 2)
        XCTAssertTrue(deletedSync)
        let requests = CloudURLProtocol.snapshot()
        XCTAssertEqual(requests.map(\.method), ["DELETE", "DELETE"])
        XCTAssertEqual(requests.map { $0.url.path }, [
            "/v1/pets/\(identity.petID)/memory-consent",
            "/v1/sync/pets/\(identity.petID)",
        ])
        XCTAssertTrue(requests.allSatisfy {
            $0.authorization == "Bearer account-token" && $0.body.isEmpty
        })
        XCTAssertThrowsError(try CompanionCloudDeletionAccess(
            baseURL: URL(string: "http://api.example.test")!, bearerToken: "account-token"))
        XCTAssertThrowsError(try CompanionCloudDeletionAccess(
            baseURL: URL(string: "https://api.example.test")!, bearerToken: " "))
    }

    func testMemoryEditNeedsCurrentConsentAndDeletionWorksAfterRevocation() async throws {
        CloudURLProtocol.reset()
        let (client, access, identity, _, memory) = try fixture()
        let deletion = try CompanionCloudDeletionAccess(
            baseURL: access.baseURL, bearerToken: access.bearerToken)
        let changed = try await client.editMemory(memory.memoryID, for: identity.petID,
                                                  content: "  A new butterfly  ", access: access)
        let deleted = try await client.deleteMemory(memory.memoryID, for: identity.petID,
                                                    access: deletion)
        XCTAssertTrue(changed)
        XCTAssertTrue(deleted)
        let requests = CloudURLProtocol.snapshot()
        XCTAssertEqual(requests.map(\.method), ["PATCH", "DELETE"])
        XCTAssertEqual(requests.map { $0.url.path }, [
            "/v1/pets/\(identity.petID)/memories/\(memory.memoryID)",
            "/v1/pets/\(identity.petID)/memories/\(memory.memoryID)",
        ])
        XCTAssertEqual(Set(try body(requests[0]).keys),
                       Set(["schema_version", "content", "consent_version"]))
        XCTAssertEqual(try body(requests[0])["content"] as? String, "A new butterfly")
        XCTAssertEqual(try body(requests[0])["consent_version"] as? Int, 2)
        XCTAssertTrue(requests[1].body.isEmpty)
        XCTAssertTrue(requests.allSatisfy {
            $0.authorization == "Bearer account-token"
        })
        do {
            _ = try await client.editMemory(memory.memoryID, for: identity.petID,
                                            content: "", access: access)
            XCTFail("Empty memory text must be rejected before a request")
        } catch let error as CompanionCloudError {
            XCTAssertEqual(error, .invalidMemoryContent)
        }
        do {
            _ = try await client.editMemory(memory.memoryID, for: identity.petID,
                                            content: " \n ", access: access)
            XCTFail("Blank edited text must be rejected before a request")
        } catch let error as CompanionCloudError {
            XCTAssertEqual(error, .invalidMemoryContent)
        }
        XCTAssertEqual(CloudURLProtocol.snapshot().count, 2)
    }

    func testMemoryListAndExportUseCurrentConsentVersion() async throws {
        CloudURLProtocol.reset()
        let (client, access, identity, _, _) = try fixture()
        let listed = try await client.listMemories(for: identity.petID, access: access)
        let exported = try await client.exportMemories(for: identity.petID, access: access)
        XCTAssertEqual(listed.count, 1)
        XCTAssertEqual(listed[0].petID, identity.petID)
        XCTAssertEqual(listed[0].content, "A paper butterfly")
        XCTAssertTrue(listed[0].userConfirmed)
        XCTAssertEqual(listed[0].consentVersion, access.memoryConsentVersion)
        let exportItems = try XCTUnwrap(JSONSerialization.jsonObject(with: exported)
            as? [[String: Any]])
        XCTAssertEqual(exportItems.first?["content"] as? String, listed[0].content)
        let requests = CloudURLProtocol.snapshot()
        XCTAssertEqual(requests.map(\.method), ["GET", "GET"])
        XCTAssertEqual(requests.map { $0.url.path }, [
            "/v1/pets/\(identity.petID)/memories",
            "/v1/pets/\(identity.petID)/memories/export",
        ])
        XCTAssertTrue(requests.allSatisfy {
            $0.url.query == "consent_version=2" && $0.body.isEmpty &&
                $0.authorization == "Bearer account-token"
        })
    }

    func testActivityDeletionUsesPetScopeAndAccountSession() async throws {
        CloudURLProtocol.reset()
        let (client, access, identity, activity, _) = try fixture()
        let deletion = try CompanionCloudDeletionAccess(
            baseURL: access.baseURL, bearerToken: access.bearerToken)
        let deleted = try await client.deleteActivity(activity.eventID,
                                                      for: identity.petID, access: deletion)
        XCTAssertTrue(deleted)
        let request = try XCTUnwrap(CloudURLProtocol.snapshot().first)
        XCTAssertEqual(request.method, "DELETE")
        XCTAssertEqual(request.url.path,
                       "/v1/pets/\(identity.petID)/activities/\(activity.eventID)")
        XCTAssertEqual(request.authorization, "Bearer account-token")
    }
}

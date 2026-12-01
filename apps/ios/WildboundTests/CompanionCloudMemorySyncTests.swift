import Foundation
import XCTest
@testable import WildboundApp

private final class MemorySyncURLProtocol: URLProtocol {
    struct Sent {
        let path: String
        let body: [String: Any]
    }

    private static let lock = NSLock()
    private static var sent: [Sent] = []
    private static var failMemory = false
    private static var wrongMemoryReceipt = false

    static func reset(failMemory: Bool = false, wrongMemoryReceipt: Bool = false) {
        lock.lock()
        sent = []
        self.failMemory = failMemory
        self.wrongMemoryReceipt = wrongMemoryReceipt
        lock.unlock()
    }

    static func requests() -> [Sent] {
        lock.lock()
        defer { lock.unlock() }
        return sent
    }

    override class func canInit(with request: URLRequest) -> Bool { true }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }
    override func stopLoading() { }

    override func startLoading() {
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
        let body = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any] ?? [:]
        let path = request.url!.path
        Self.lock.lock()
        Self.sent.append(Sent(path: path, body: body))
        let failed = Self.failMemory && path.hasSuffix("/memories")
        let wrong = Self.wrongMemoryReceipt && path.hasSuffix("/memories")
        Self.lock.unlock()
        let objectID = wrong ? UUID().uuidString :
            (body["memory_id"] ?? body["event_id"] ?? "") as? String ?? ""
        let response = HTTPURLResponse(
            url: request.url!, statusCode: failed ? 503 : 200,
            httpVersion: nil, headerFields: ["Content-Type": "application/json"])!
        client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
        client?.urlProtocol(self, didLoad: Data(
            "{\"created\":true,\"object_id\":\"\(objectID)\"}".utf8))
        client?.urlProtocolDidFinishLoading(self)
    }
}

@MainActor
final class CompanionCloudMemorySyncTests: XCTestCase {
    private func fixture(source: ActivitySourceType = .userReport) throws
        -> (CompanionCloudMemorySync, CompanionCloudMemoryStore,
            CompanionAccountSession, LocalPetStore, BasicMemory, URL) {
        let folder = FileManager.default.temporaryDirectory
            .appendingPathComponent("WildboundMemorySync-\(UUID())", isDirectory: true)
        let petStore = LocalPetStore(directory: folder)
        let petID = try petStore.createDemoIdentity().petID
        let event = ActivityEvent(
            eventID: UUID(), petID: petID, sourceType: source,
            activityType: "walk", startedAt: Date().addingTimeInterval(-1800),
            endedAt: Date(), dedupKey: "manual:\(UUID())", consentVersion: 0)
        try petStore.recordActivity(event)
        let memory = BasicMemory(
            memoryID: UUID(), petID: petID,
            sourceType: source == .userReport ? .userReport : .verifiedActivity,
            sourceRef: event.eventID.uuidString, content: "A walk we chose to remember",
            consentVersion: 0, createdAt: Date())
        try petStore.recordMemory(memory)
        let account = CompanionAccountSession(
            accountID: UUID(), bearerToken: "opaque-test-session",
            expiresAt: Date().addingTimeInterval(3600),
            baseURL: URL(string: "https://api.example.test")!)
        let connection = CompanionCloudConnectionStore(directory: folder)
        try connection.recordAcceptedClaim(.init(
            accountID: account.accountID, petID: petID, syncConsentVersion: 1))
        let memoryStore = CompanionCloudMemoryStore(directory: folder)
        try memoryStore.recordAcceptedGrant(.init(
            accountID: account.accountID, petID: petID, consentVersion: 1))
        let config = URLSessionConfiguration.ephemeral
        config.protocolClasses = [MemorySyncURLProtocol.self]
        let service = CompanionCloudMemorySync(
            client: CompanionCloudClient(session: URLSession(configuration: config)),
            petStore: petStore, connectionStore: connection, memoryStore: memoryStore)
        return (service, memoryStore, account, petStore, memory, folder)
    }

    func testOneConfirmedMemoryUploadsOnlyItsUserReportAndFreshCloudID() async throws {
        MemorySyncURLProtocol.reset()
        let (service, memoryStore, account, _, memory, folder) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        do {
            try await service.uploadSelectedMemory(memory.memoryID,
                                                   account: account, confirmedByUser: false)
            XCTFail("Memory upload requires a separate confirmation")
        } catch CompanionCloudMemorySyncError.unconfirmed { }
        XCTAssertTrue(MemorySyncURLProtocol.requests().isEmpty)

        try await service.uploadSelectedMemory(memory.memoryID,
                                               account: account, confirmedByUser: true)
        let requests = MemorySyncURLProtocol.requests()
        XCTAssertEqual(requests.map(\.path), [
            "/v1/activities", "/v1/pets/\(memory.petID)/memories"
        ])
        XCTAssertEqual(requests[0].body["source_type"] as? String, "user_report")
        XCTAssertNil(requests[0].body["route"])
        XCTAssertNil(requests[0].body["heart_rate"])
        XCTAssertNotEqual(requests[1].body["memory_id"] as? String,
                          memory.memoryID.uuidString)
        XCTAssertNotEqual(requests[0].body["event_id"] as? String,
                          memory.sourceRef)
        XCTAssertEqual(requests[1].body["source_ref"] as? String,
                       requests[0].body["event_id"] as? String)
        XCTAssertEqual(requests[1].body["content"] as? String, memory.content)
        XCTAssertEqual(try memoryStore.uploadedMemoryIDs(), [memory.memoryID])
    }

    func testHealthKitMemoryIsRejectedBeforeNetwork() async throws {
        MemorySyncURLProtocol.reset()
        let (service, memoryStore, account, _, memory, folder) = try fixture(
            source: .verifiedActivity)
        defer { try? FileManager.default.removeItem(at: folder) }
        do {
            try await service.uploadSelectedMemory(memory.memoryID,
                                                   account: account, confirmedByUser: true)
            XCTFail("HealthKit activity must remain local")
        } catch CompanionCloudMemorySyncError.unsupportedSource { }
        XCTAssertTrue(MemorySyncURLProtocol.requests().isEmpty)
        XCTAssertTrue(try memoryStore.pendingDeletionIDs().isEmpty)
    }

    func testFailedOrWrongMemoryReceiptLeavesCloudCleanupQueued() async throws {
        for wrongReceipt in [false, true] {
            MemorySyncURLProtocol.reset(failMemory: !wrongReceipt,
                                        wrongMemoryReceipt: wrongReceipt)
            let (service, memoryStore, account, petStore, memory, folder) = try fixture()
            defer { try? FileManager.default.removeItem(at: folder) }
            do {
                try await service.uploadSelectedMemory(memory.memoryID,
                                                       account: account,
                                                       confirmedByUser: true)
                XCTFail("A failed memory write cannot be marked uploaded")
            } catch { }
            XCTAssertTrue(try memoryStore.uploadedMemoryIDs().isEmpty)
            XCTAssertEqual(try memoryStore.pendingDeletionIDs().count, 1)
            XCTAssertEqual(try petStore.snapshot().basicMemories.first?.memoryID,
                           memory.memoryID)
            var removedActivity = false
            _ = try await memoryStore.retryPendingDeletion(account: account,
                deleteActivity: { _, _, _ in
                    removedActivity = true
                    return true
                }) { _, _, _ in false }
            XCTAssertTrue(removedActivity)
            XCTAssertTrue(try memoryStore.pendingDeletionIDs().isEmpty)
        }
    }

    func testEditedMemoryReshareUsesFreshCloudActivityAfterCleanup() async throws {
        MemorySyncURLProtocol.reset()
        let (service, memoryStore, account, petStore, memory, folder) = try fixture()
        defer { try? FileManager.default.removeItem(at: folder) }
        try await service.uploadSelectedMemory(memory.memoryID,
                                               account: account, confirmedByUser: true)
        let first = MemorySyncURLProtocol.requests()
        try petStore.updateMemory(id: memory.memoryID, content: "A corrected walk")
        XCTAssertEqual(try memoryStore.pendingDeletionIDs().count, 1)
        _ = try await memoryStore.retryPendingDeletion(account: account,
            deleteActivity: { _, _, _ in true }) { _, _, _ in true }
        try await service.uploadSelectedMemory(memory.memoryID,
                                               account: account, confirmedByUser: true)
        let all = MemorySyncURLProtocol.requests()
        XCTAssertEqual(all.count, 4)
        XCTAssertNotEqual(first[0].body["event_id"] as? String,
                          all[2].body["event_id"] as? String)
        XCTAssertNotEqual(first[1].body["memory_id"] as? String,
                          all[3].body["memory_id"] as? String)
        XCTAssertEqual(all[3].body["source_ref"] as? String,
                       all[2].body["event_id"] as? String)
    }
}

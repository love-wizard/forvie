import Foundation

enum CompanionCloudError: Error, Equatable {
    case invalidAccess
    case unsupportedActivity
    case unconfirmedMemory
    case invalidMemorySource
    case invalidMemoryContent
    case httpStatus(Int)
    case invalidResponse
}

/// A caller supplies a short-lived account token after an explicit cloud opt-in.
/// This type neither obtains nor persists credentials.
struct CompanionCloudAccess {
    let baseURL: URL
    let bearerToken: String
    let syncConsentVersion: Int
    let memoryConsentVersion: Int

    init(baseURL: URL, bearerToken: String, syncConsentVersion: Int,
         memoryConsentVersion: Int) throws {
        guard baseURL.scheme == "https", baseURL.host != nil,
              !bearerToken.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              syncConsentVersion > 0, memoryConsentVersion > 0 else {
            throw CompanionCloudError.invalidAccess
        }
        self.baseURL = baseURL
        self.bearerToken = bearerToken
        self.syncConsentVersion = syncConsentVersion
        self.memoryConsentVersion = memoryConsentVersion
    }
}

/// Deletion remains available after cloud-processing consent is withdrawn.
/// The caller must still supply a valid account token for the server to verify.
struct CompanionCloudDeletionAccess {
    let baseURL: URL
    let bearerToken: String

    init(baseURL: URL, bearerToken: String) throws {
        guard baseURL.scheme == "https", baseURL.host != nil,
              !bearerToken.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw CompanionCloudError.invalidAccess
        }
        self.baseURL = baseURL
        self.bearerToken = bearerToken
    }
}

/// Minimal v1 transport. The B0 app never constructs this without account and consent UI.
struct CompanionCloudClient {
    private let session: URLSession

    init(session: URLSession = .shared) { self.session = session }

    func uploadIdentity(_ identity: PetIdentity, access: CompanionCloudAccess) async throws {
        let body = IdentityBody(schemaVersion: 1, petID: identity.petID,
                                species: identity.species, assetVersion: identity.assetVersion,
                                identityOrigin: identity.identityOrigin.rawValue,
                                syncConsentVersion: access.syncConsentVersion)
        let reply: IdentityReply = try await send(
            "/v1/identities", method: "POST", body: body, access: access)
        guard reply.objectID == identity.petID else { throw CompanionCloudError.invalidResponse }
    }

    func uploadPersona(_ persona: PetPersona, access: CompanionCloudAccess) async throws {
        let body = PersonaBody(schemaVersion: 1, petID: persona.petID,
                               personaVersion: persona.version,
                               tonePreference: persona.tonePreference.rawValue)
        let reply: PersonaReply = try await send("/v1/pets/\(persona.petID)/persona",
                                                method: "PUT", body: body, access: access)
        guard reply.petID == persona.petID, reply.personaVersion == persona.version else {
            throw CompanionCloudError.invalidResponse
        }
    }

    func uploadActivity(_ event: ActivityEvent, access: CompanionCloudAccess) async throws {
        let minutes = (event.endedAt.timeIntervalSince(event.startedAt)) / 60
        guard event.sourceType == .userReport,
              ["walk", "run", "hike"].contains(event.activityType),
              (15...1440).contains(minutes) else {
            throw CompanionCloudError.unsupportedActivity
        }
        let body = ActivityBody(schemaVersion: 1, eventID: event.eventID, petID: event.petID,
                                sourceType: "user_report", activityType: event.activityType,
                                startedAt: event.startedAt, endedAt: event.endedAt,
                                dedupKey: event.dedupKey,
                                consentVersion: access.syncConsentVersion)
        let reply: WriteReply = try await send(
            "/v1/activities", method: "POST", body: body, access: access)
        guard reply.objectID == event.eventID else { throw CompanionCloudError.invalidResponse }
    }

    func grantMemoryConsent(for petID: UUID, confirmedByUser: Bool,
                            access: CompanionCloudAccess) async throws {
        guard confirmedByUser else { throw CompanionCloudError.unconfirmedMemory }
        let body = ConsentBody(schemaVersion: 1,
                               consentVersion: access.memoryConsentVersion, confirmed: true)
        let reply: WriteReply = try await send("/v1/pets/\(petID)/memory-consent",
                                              method: "POST", body: body, access: access)
        guard reply.objectID == petID else { throw CompanionCloudError.invalidResponse }
    }

    func uploadMemory(_ memory: BasicMemory, linkedActivity: ActivityEvent,
                      confirmedByUser: Bool, access: CompanionCloudAccess) async throws {
        guard confirmedByUser else { throw CompanionCloudError.unconfirmedMemory }
        let content = memory.content.trimmingCharacters(in: .whitespacesAndNewlines)
        guard (1...160).contains(content.unicodeScalars.count) else {
            throw CompanionCloudError.invalidMemoryContent
        }
        guard memory.sourceType == .userReport || memory.sourceType == .fictionalEvent,
              linkedActivity.sourceType == .userReport,
              memory.petID == linkedActivity.petID,
              UUID(uuidString: memory.sourceRef) == linkedActivity.eventID else {
            throw CompanionCloudError.invalidMemorySource
        }
        let body = MemoryBody(schemaVersion: 1, memoryID: memory.memoryID,
                              petID: memory.petID, sourceType: memory.sourceType.rawValue,
                              sourceRef: linkedActivity.eventID, content: content,
                              consentVersion: access.memoryConsentVersion, userConfirmed: true)
        let reply: WriteReply = try await send("/v1/pets/\(memory.petID)/memories",
                                              method: "POST", body: body, access: access)
        guard reply.objectID == memory.memoryID else { throw CompanionCloudError.invalidResponse }
    }

    func requestIntent(for eventID: UUID, petID: UUID, personaVersion: Int,
                       access: CompanionCloudAccess) async throws -> CompanionPolicyDecision {
        guard personaVersion > 0 else { throw CompanionCloudError.invalidAccess }
        let body = IntentBody(schemaVersion: 1, eventID: eventID,
                              personaVersion: personaVersion, policyVersion: 1,
                              consentVersion: access.memoryConsentVersion)
        return try await send("/v1/pets/\(petID)/intent", method: "POST", body: body, access: access)
    }

    func editMemory(_ memoryID: UUID, for petID: UUID, content: String,
                    access: CompanionCloudAccess) async throws -> Bool {
        let cleaned = content.trimmingCharacters(in: .whitespacesAndNewlines)
        guard (1...160).contains(cleaned.unicodeScalars.count) else {
            throw CompanionCloudError.invalidMemoryContent
        }
        let body = MemoryEditBody(schemaVersion: 1, content: cleaned,
                                  consentVersion: access.memoryConsentVersion)
        let reply: MemoryEditReply = try await send(
            "/v1/pets/\(petID)/memories/\(memoryID)", method: "PATCH",
            body: body, access: access)
        guard reply.memoryID == memoryID else { throw CompanionCloudError.invalidResponse }
        return reply.changed
    }

    func listMemories(for petID: UUID,
                      access: CompanionCloudAccess) async throws -> [CloudMemorySnippet] {
        try await perform(memoryReadRequest(
            "/v1/pets/\(petID)/memories", access: access))
    }

    func exportMemories(for petID: UUID,
                        access: CompanionCloudAccess) async throws -> Data {
        try await performData(memoryReadRequest(
            "/v1/pets/\(petID)/memories/export", access: access))
    }

    func deleteMemory(_ memoryID: UUID, for petID: UUID,
                      access: CompanionCloudDeletionAccess) async throws -> Bool {
        let reply: DeleteReply = try await delete(
            "/v1/pets/\(petID)/memories/\(memoryID)", access: access)
        guard reply.petID == petID else { throw CompanionCloudError.invalidResponse }
        return reply.deleted
    }

    func deleteActivity(_ eventID: UUID, for petID: UUID,
                        access: CompanionCloudDeletionAccess) async throws -> Bool {
        let reply: DeleteReply = try await delete(
            "/v1/pets/\(petID)/activities/\(eventID)", access: access)
        guard reply.petID == petID else { throw CompanionCloudError.invalidResponse }
        return reply.deleted
    }

    func revokeMemoryConsent(for petID: UUID,
                             access: CompanionCloudDeletionAccess) async throws -> Int {
        let reply: RevocationReply = try await delete(
            "/v1/pets/\(petID)/memory-consent", access: access)
        guard reply.petID == petID else { throw CompanionCloudError.invalidResponse }
        return reply.deletedCount
    }

    func deletePetSync(for petID: UUID,
                       access: CompanionCloudDeletionAccess) async throws -> Bool {
        let reply: DeleteReply = try await delete("/v1/sync/pets/\(petID)", access: access)
        guard reply.petID == petID else { throw CompanionCloudError.invalidResponse }
        return reply.deleted
    }

    private func send<Body: Encodable, Reply: Decodable>(
        _ path: String, method: String, body: Body, access: CompanionCloudAccess
    ) async throws -> Reply {
        let url = access.baseURL.appendingPathComponent(String(path.dropFirst()))
        var request = URLRequest(url: url)
        request.httpMethod = method
        request.timeoutInterval = 8
        request.setValue("Bearer \(access.bearerToken)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        request.httpBody = try encoder.encode(body)
        return try await perform(request)
    }

    private func delete<Reply: Decodable>(
        _ path: String, access: CompanionCloudDeletionAccess
    ) async throws -> Reply {
        let url = access.baseURL.appendingPathComponent(String(path.dropFirst()))
        var request = URLRequest(url: url)
        request.httpMethod = "DELETE"
        request.timeoutInterval = 8
        request.setValue("Bearer \(access.bearerToken)", forHTTPHeaderField: "Authorization")
        return try await perform(request)
    }

    private func memoryReadRequest(_ path: String,
                                   access: CompanionCloudAccess) throws -> URLRequest {
        let endpoint = access.baseURL.appendingPathComponent(String(path.dropFirst()))
        guard var components = URLComponents(url: endpoint, resolvingAgainstBaseURL: false) else {
            throw CompanionCloudError.invalidAccess
        }
        components.queryItems = [URLQueryItem(name: "consent_version",
                                              value: String(access.memoryConsentVersion))]
        guard let url = components.url else { throw CompanionCloudError.invalidAccess }
        var request = URLRequest(url: url)
        request.httpMethod = "GET"
        request.timeoutInterval = 8
        request.setValue("Bearer \(access.bearerToken)", forHTTPHeaderField: "Authorization")
        return request
    }

    private func perform<Reply: Decodable>(_ request: URLRequest) async throws -> Reply {
        try JSONDecoder().decode(Reply.self, from: await performData(request))
    }

    private func performData(_ request: URLRequest) async throws -> Data {
        let (data, response) = try await session.data(for: request)
        guard let response = response as? HTTPURLResponse else {
            throw CompanionCloudError.invalidResponse
        }
        guard (200...299).contains(response.statusCode) else {
            throw CompanionCloudError.httpStatus(response.statusCode)
        }
        return data
    }
}

struct CloudMemorySnippet: Decodable, Equatable {
    let memoryID: UUID
    let petID: UUID
    let sourceType: String
    let sourceRef: UUID
    let content: String
    let userConfirmed: Bool
    let consentVersion: Int

    enum CodingKeys: String, CodingKey {
        case memoryID = "memory_id", petID = "pet_id"
        case sourceType = "source_type", sourceRef = "source_ref"
        case content, userConfirmed = "user_confirmed"
        case consentVersion = "consent_version"
    }
}

private struct IdentityBody: Encodable {
    let schemaVersion: Int
    let petID: UUID
    let species: String
    let assetVersion: String
    let identityOrigin: String
    let syncConsentVersion: Int

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version", petID = "pet_id", species
        case assetVersion = "asset_version", identityOrigin = "identity_origin"
        case syncConsentVersion = "sync_consent_version"
    }
}

private struct PersonaBody: Encodable {
    let schemaVersion: Int
    let petID: UUID
    let personaVersion: Int
    let tonePreference: String

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version", petID = "pet_id"
        case personaVersion = "persona_version", tonePreference = "tone_preference"
    }
}

private struct ActivityBody: Encodable {
    let schemaVersion: Int
    let eventID: UUID
    let petID: UUID
    let sourceType: String
    let activityType: String
    let startedAt: Date
    let endedAt: Date
    let dedupKey: String
    let consentVersion: Int

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version", eventID = "event_id", petID = "pet_id"
        case sourceType = "source_type", activityType = "activity_type"
        case startedAt = "started_at", endedAt = "ended_at"
        case dedupKey = "dedup_key", consentVersion = "consent_version"
    }
}

private struct ConsentBody: Encodable {
    let schemaVersion: Int
    let consentVersion: Int
    let confirmed: Bool

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version", consentVersion = "consent_version", confirmed
    }
}

private struct MemoryBody: Encodable {
    let schemaVersion: Int
    let memoryID: UUID
    let petID: UUID
    let sourceType: String
    let sourceRef: UUID
    let content: String
    let consentVersion: Int
    let userConfirmed: Bool

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version", memoryID = "memory_id", petID = "pet_id"
        case sourceType = "source_type", sourceRef = "source_ref", content
        case consentVersion = "consent_version", userConfirmed = "user_confirmed"
    }
}

private struct IntentBody: Encodable {
    let schemaVersion: Int
    let eventID: UUID
    let personaVersion: Int
    let policyVersion: Int
    let consentVersion: Int

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version", eventID = "event_id"
        case personaVersion = "persona_version", policyVersion = "policy_version"
        case consentVersion = "consent_version"
    }
}

private struct MemoryEditBody: Encodable {
    let schemaVersion: Int
    let content: String
    let consentVersion: Int

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version", content
        case consentVersion = "consent_version"
    }
}

private struct WriteReply: Decodable {
    let created: Bool
    let objectID: UUID

    enum CodingKeys: String, CodingKey {
        case created, objectID = "object_id"
    }
}
private struct IdentityReply: Decodable {
    let created: Bool
    let objectID: UUID

    enum CodingKeys: String, CodingKey {
        case created, objectID = "object_id"
    }
}
private struct PersonaReply: Decodable {
    let changed: Bool
    let petID: UUID
    let personaVersion: Int

    enum CodingKeys: String, CodingKey {
        case changed, petID = "pet_id", personaVersion = "persona_version"
    }
}
private struct MemoryEditReply: Decodable {
    let changed: Bool
    let memoryID: UUID

    enum CodingKeys: String, CodingKey {
        case changed, memoryID = "memory_id"
    }
}
private struct DeleteReply: Decodable {
    let deleted: Bool
    let petID: UUID

    enum CodingKeys: String, CodingKey {
        case deleted, petID = "pet_id"
    }
}
private struct RevocationReply: Decodable {
    let deletedCount: Int
    let petID: UUID

    enum CodingKeys: String, CodingKey {
        case deletedCount = "deleted_count", petID = "pet_id"
    }
}

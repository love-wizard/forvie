import Foundation
import Security

enum CompanionAuthError: Error, Equatable {
    case invalidBaseURL
    case invalidIdentityToken
    case unconfirmedSync
    case invalidResponse
    case httpStatus(Int)
    case keychainStatus(OSStatus)
}

struct CompanionAppleChallenge: Decodable, Equatable {
    let challengeID: UUID
    let nonce: String

    enum CodingKeys: String, CodingKey {
        case challengeID = "challenge_id", nonce
    }
}

struct CompanionAccountSession: Codable, Equatable {
    let accountID: UUID
    let bearerToken: String
    let expiresAt: Date
    let baseURL: URL

    var isValid: Bool { expiresAt > Date() && !bearerToken.isEmpty }

    enum CodingKeys: String, CodingKey {
        case accountID = "account_id", bearerToken = "bearer_token"
        case expiresAt = "expires_at", baseURL = "base_url"
    }
}

struct CompanionCloudPetSnapshot: Decodable, Equatable {
    let schemaVersion: Int
    let syncConsentVersion: Int
    let identity: PetIdentity
    let persona: PetPersona?

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version"
        case syncConsentVersion = "sync_consent_version"
        case identity, persona
    }
}

struct CompanionCloudMemoryBundle: Decodable, Equatable {
    let schemaVersion: Int
    let petID: UUID
    let consentVersion: Int
    let activities: [ActivityEvent]
    let memories: [CloudMemorySnippet]

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version", petID = "pet_id"
        case consentVersion = "consent_version", activities, memories
    }
}

/// Transport only. The UI must obtain a challenge before starting Apple's
/// native authorization and must show a separate cloud-sync consent action.
struct CompanionAppleAuthClient {
    let baseURL: URL
    private let session: URLSession

    init(baseURL: URL, session: URLSession = .shared) throws {
        guard baseURL.scheme == "https", baseURL.host != nil,
              baseURL.user == nil, baseURL.password == nil,
              baseURL.query == nil, baseURL.fragment == nil else {
            throw CompanionAuthError.invalidBaseURL
        }
        self.baseURL = baseURL
        self.session = session
    }

    func fetchChallenge() async throws -> CompanionAppleChallenge {
        let response: CompanionAppleChallenge = try await send(
            "/v1/auth/apple/challenge", body: EmptyBody(), bearerToken: nil)
        guard !response.nonce.isEmpty else { throw CompanionAuthError.invalidResponse }
        return response
    }

    func exchange(identityToken: Data, challenge: CompanionAppleChallenge) async throws
        -> CompanionAccountSession {
        guard (1...8192).contains(identityToken.count),
              let token = String(data: identityToken, encoding: .utf8),
              !token.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw CompanionAuthError.invalidIdentityToken
        }
        let reply: SessionReply = try await send(
            "/v1/auth/apple/exchange",
            body: ExchangeBody(schemaVersion: 1, challengeID: challenge.challengeID,
                               identityToken: token), bearerToken: nil)
        guard let expiry = Self.parseDate(reply.expiresAt), expiry > Date(),
              !reply.bearerToken.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw CompanionAuthError.invalidResponse
        }
        return CompanionAccountSession(accountID: reply.accountID,
                                       bearerToken: reply.bearerToken,
                                       expiresAt: expiry, baseURL: baseURL)
    }

    func claimPet(_ petID: UUID, syncConsentVersion: Int,
                  confirmedByUser: Bool, account: CompanionAccountSession) async throws -> Bool {
        guard confirmedByUser else { throw CompanionAuthError.unconfirmedSync }
        guard syncConsentVersion > 0, account.isValid,
              account.baseURL == baseURL else { throw CompanionAuthError.invalidResponse }
        let reply: ClaimReply = try await send(
            "/v1/auth/pets/claim",
            body: ClaimBody(schemaVersion: 1, petID: petID,
                            syncConsentVersion: syncConsentVersion, confirmed: true),
            bearerToken: account.bearerToken)
        guard reply.petID == petID else { throw CompanionAuthError.invalidResponse }
        return reply.claimed
    }

    func deleteAccount(confirmedByUser: Bool,
                       account: CompanionAccountSession) async throws {
        guard confirmedByUser else { throw CompanionAuthError.unconfirmedSync }
        guard account.isValid, account.baseURL == baseURL else {
            throw CompanionAuthError.invalidResponse
        }
        let reply: AccountDeletionReply = try await send(
            "/v1/auth/account", method: "DELETE",
            body: AccountDeletionBody(schemaVersion: 1, confirmed: true),
            bearerToken: account.bearerToken)
        guard reply.deleted else { throw CompanionAuthError.invalidResponse }
    }

    func fetchCloudPet(account: CompanionAccountSession) async throws
        -> CompanionCloudPetSnapshot {
        guard account.isValid, account.baseURL == baseURL else {
            throw CompanionAuthError.invalidResponse
        }
        var request = URLRequest(url: baseURL.appendingPathComponent("v1/auth/pet"))
        request.httpMethod = "GET"
        request.timeoutInterval = 8
        request.setValue("Bearer \(account.bearerToken)", forHTTPHeaderField: "Authorization")
        request.setValue("no-store", forHTTPHeaderField: "Cache-Control")
        let (data, response) = try await session.data(for: request)
        guard let response = response as? HTTPURLResponse else {
            throw CompanionAuthError.invalidResponse
        }
        guard (200...299).contains(response.statusCode) else {
            throw CompanionAuthError.httpStatus(response.statusCode)
        }
        guard let pet = try? JSONDecoder().decode(CompanionCloudPetSnapshot.self,
                                                  from: data),
              pet.schemaVersion == 1, pet.syncConsentVersion > 0,
              pet.identity.species == "forest_spirit",
              pet.persona == nil || pet.persona?.petID == pet.identity.petID else {
            throw CompanionAuthError.invalidResponse
        }
        return pet
    }

    func fetchSharedMemories(account: CompanionAccountSession) async throws
        -> CompanionCloudMemoryBundle {
        guard account.isValid, account.baseURL == baseURL else {
            throw CompanionAuthError.invalidResponse
        }
        var request = URLRequest(url: baseURL.appendingPathComponent(
            "v1/auth/pet/memory-recovery"))
        request.httpMethod = "GET"
        request.timeoutInterval = 8
        request.setValue("Bearer \(account.bearerToken)", forHTTPHeaderField: "Authorization")
        request.setValue("no-store", forHTTPHeaderField: "Cache-Control")
        let (data, response) = try await session.data(for: request)
        guard let response = response as? HTTPURLResponse else {
            throw CompanionAuthError.invalidResponse
        }
        guard (200...299).contains(response.statusCode) else {
            throw CompanionAuthError.httpStatus(response.statusCode)
        }
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .custom { decoder in
            let value = try decoder.singleValueContainer().decode(String.self)
            guard let date = Self.parseDate(value) else {
                throw CompanionAuthError.invalidResponse
            }
            return date
        }
        guard let bundle = try? decoder.decode(CompanionCloudMemoryBundle.self,
                                               from: data),
              bundle.schemaVersion == 1, bundle.consentVersion > 0,
              bundle.activities.allSatisfy({ $0.petID == bundle.petID &&
                  $0.sourceType == .userReport }),
              bundle.memories.allSatisfy({ memory in
                  memory.petID == bundle.petID &&
                  memory.consentVersion == bundle.consentVersion &&
                  memory.userConfirmed &&
                  ["user_report", "fictional_event"].contains(memory.sourceType) &&
                  bundle.activities.contains(where: { $0.eventID == memory.sourceRef })
              }) else {
            throw CompanionAuthError.invalidResponse
        }
        return bundle
    }

    private func send<Body: Encodable, Reply: Decodable>(
        _ path: String, method: String = "POST", body: Body, bearerToken: String?
    ) async throws -> Reply {
        var request = URLRequest(url: baseURL.appendingPathComponent(String(path.dropFirst())))
        request.httpMethod = method
        request.timeoutInterval = 8
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("no-store", forHTTPHeaderField: "Cache-Control")
        if let bearerToken {
            request.setValue("Bearer \(bearerToken)", forHTTPHeaderField: "Authorization")
        }
        request.httpBody = try JSONEncoder().encode(body)
        let (data, response) = try await session.data(for: request)
        guard let response = response as? HTTPURLResponse else {
            throw CompanionAuthError.invalidResponse
        }
        guard (200...299).contains(response.statusCode) else {
            throw CompanionAuthError.httpStatus(response.statusCode)
        }
        do { return try JSONDecoder().decode(Reply.self, from: data) }
        catch { throw CompanionAuthError.invalidResponse }
    }

    private static func parseDate(_ value: String) -> Date? {
        let fractional = ISO8601DateFormatter()
        fractional.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        if let parsed = fractional.date(from: value) { return parsed }
        let standard = ISO8601DateFormatter()
        standard.formatOptions = [.withInternetDateTime]
        return standard.date(from: value)
    }
}

private struct EmptyBody: Encodable { }

private struct ExchangeBody: Encodable {
    let schemaVersion: Int
    let challengeID: UUID
    let identityToken: String

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version", challengeID = "challenge_id"
        case identityToken = "identity_token"
    }
}

private struct SessionReply: Decodable {
    let accountID: UUID
    let bearerToken: String
    let expiresAt: String

    enum CodingKeys: String, CodingKey {
        case accountID = "account_id", bearerToken = "bearer_token"
        case expiresAt = "expires_at"
    }
}

private struct ClaimBody: Encodable {
    let schemaVersion: Int
    let petID: UUID
    let syncConsentVersion: Int
    let confirmed: Bool

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version", petID = "pet_id"
        case syncConsentVersion = "sync_consent_version", confirmed
    }
}

private struct ClaimReply: Decodable {
    let claimed: Bool
    let petID: UUID

    enum CodingKeys: String, CodingKey {
        case claimed, petID = "pet_id"
    }
}

private struct AccountDeletionBody: Encodable {
    let schemaVersion: Int
    let confirmed: Bool

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version", confirmed
    }
}

private struct AccountDeletionReply: Decodable {
    let deleted: Bool
}

/// Only the Wildbound session is persisted. Apple's identity token remains in
/// memory for the one exchange request and is never written to preferences.
protocol CompanionKeychainAccess {
    func update(_ query: CFDictionary, data: Data) -> OSStatus
    func add(_ attributes: CFDictionary) -> OSStatus
    func read(_ query: CFDictionary) -> (OSStatus, Data?)
    func delete(_ query: CFDictionary) -> OSStatus
}

struct SystemCompanionKeychainAccess: CompanionKeychainAccess {
    func update(_ query: CFDictionary, data: Data) -> OSStatus {
        SecItemUpdate(query, [kSecValueData: data] as CFDictionary)
    }

    func add(_ attributes: CFDictionary) -> OSStatus {
        SecItemAdd(attributes, nil)
    }

    func read(_ query: CFDictionary) -> (OSStatus, Data?) {
        var result: CFTypeRef?
        let status = SecItemCopyMatching(query, &result)
        return (status, result as? Data)
    }

    func delete(_ query: CFDictionary) -> OSStatus {
        SecItemDelete(query)
    }
}

final class CompanionAccountKeychain {
    private let service: String
    private let access: any CompanionKeychainAccess

    init(service: String = "com.wildbound.lifelab.cloud-session",
         access: any CompanionKeychainAccess = SystemCompanionKeychainAccess()) {
        self.service = service
        self.access = access
    }

    func save(_ account: CompanionAccountSession) throws {
        guard account.isValid else { throw CompanionAuthError.invalidResponse }
        let data = try JSONEncoder().encode(account)
        let status = access.update(query as CFDictionary, data: data)
        if status == errSecSuccess { return }
        guard status == errSecItemNotFound else {
            throw CompanionAuthError.keychainStatus(status)
        }
        var attributes = query
        attributes[kSecValueData] = data
        attributes[kSecAttrAccessible] = kSecAttrAccessibleWhenUnlockedThisDeviceOnly
        let added = access.add(attributes as CFDictionary)
        guard added == errSecSuccess else {
            throw CompanionAuthError.keychainStatus(added)
        }
    }

    func load() throws -> CompanionAccountSession? {
        var request = query
        request[kSecReturnData] = true
        request[kSecMatchLimit] = kSecMatchLimitOne
        let (status, data) = access.read(request as CFDictionary)
        if status == errSecItemNotFound { return nil }
        guard status == errSecSuccess else {
            throw CompanionAuthError.keychainStatus(status)
        }
        guard let data else { throw CompanionAuthError.invalidResponse }
        guard let account = try? JSONDecoder().decode(CompanionAccountSession.self, from: data),
              account.isValid else {
            try delete()
            return nil
        }
        return account
    }

    func delete() throws {
        let status = access.delete(query as CFDictionary)
        guard status == errSecSuccess || status == errSecItemNotFound else {
            throw CompanionAuthError.keychainStatus(status)
        }
    }

    private var query: [CFString: Any] {
        [kSecClass: kSecClassGenericPassword,
         kSecAttrService: service,
         kSecAttrAccount: "wildbound-cloud"]
    }
}

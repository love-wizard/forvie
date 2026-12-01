import Foundation
import CryptoKit

struct B0PilotSummary: Codable, Equatable {
    let schemaVersion: Int
    let experimentAlias: String
    let cohortUTCDate: String?
    let generatedUTCDate: String
    let retainedVisitCount: Int
    let manualVoiceStops: Int
    let d1Returned: Bool?
    let d7Returned: Bool?
    let d30Returned: Bool?

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version"
        case experimentAlias = "experiment_alias"
        case cohortUTCDate = "cohort_utc_date"
        case generatedUTCDate = "generated_utc_date"
        case retainedVisitCount = "retained_visit_count"
        case manualVoiceStops = "manual_voice_stops"
        case d1Returned = "d1_returned"
        case d7Returned = "d7_returned"
        case d30Returned = "d30_returned"
    }

    func json() throws -> String {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        return String(decoding: try encoder.encode(self), as: UTF8.self)
    }
}

struct LocalVisitHistory: Codable, Equatable {
    static let schemaVersion = 1

    let version: Int
    let petID: UUID
    let cohortStartedAt: Date?
    var visits: [Visit]
    /// Absent in histories written before the voice feedback counter existed.
    var manualVoiceStops: Int? = nil
    /// Local-only, text-free B1 feedback. An optional field keeps old files readable.
    var memoryReferences: [MemoryReferenceRecord]? = nil
    /// Tap-to-ready timings for explicit companion requests; no response text.
    var companionRequests: [CompanionRequestRecord]? = nil
    /// Matured outcomes survive the 32-day removal of individual visits.
    var d1ReturnedSnapshot: Bool? = nil
    var d7ReturnedSnapshot: Bool? = nil
    var d30ReturnedSnapshot: Bool? = nil

    struct Visit: Codable, Equatable {
        let sessionID: UUID
        let enteredAt: Date

        enum CodingKeys: String, CodingKey {
            case sessionID = "session_id"
            case enteredAt = "entered_at"
        }
    }

    enum CodingKeys: String, CodingKey {
        case version = "schema_version"
        case petID = "pet_id"
        case cohortStartedAt = "cohort_started_at"
        case visits
        case manualVoiceStops = "manual_voice_stops"
        case memoryReferences = "memory_references"
        case companionRequests = "companion_requests"
        case d1ReturnedSnapshot = "d1_returned_snapshot"
        case d7ReturnedSnapshot = "d7_returned_snapshot"
        case d30ReturnedSnapshot = "d30_returned_snapshot"
    }

    func returned(in window: Range<TimeInterval>, asOf: Date) -> Bool? {
        guard let cohortStartedAt else { return nil }
        guard asOf.timeIntervalSince(cohortStartedAt) >= window.upperBound else { return nil }
        let snapshot: Bool?
        switch window.lowerBound {
        case 24 * 3600 where window.upperBound == 48 * 3600:
            snapshot = d1ReturnedSnapshot
        case 168 * 3600 where window.upperBound == 192 * 3600:
            snapshot = d7ReturnedSnapshot
        case 720 * 3600 where window.upperBound == 744 * 3600:
            snapshot = d30ReturnedSnapshot
        default:
            snapshot = nil
        }
        if let snapshot { return snapshot }
        if visits.contains(where: {
            let offset = $0.enteredAt.timeIntervalSince(cohortStartedAt)
            return window.contains(offset)
        }) { return true }
        // Legacy files may already have pruned the window. A missing visit then
        // cannot be treated as a measured failure.
        let hasCohortVisit = visits.contains {
            abs($0.enteredAt.timeIntervalSince(cohortStartedAt)) < 1
        }
        return hasCohortVisit ? false : nil
    }

    func pilotSummary(asOf now: Date) -> B0PilotSummary {
        let digest = SHA256.hash(data: Data("wildbound-b0-pilot-v1:\(petID.uuidString)".utf8))
        let alias = digest.prefix(16).map { String(format: "%02x", $0) }.joined()
        let formatter = ISO8601DateFormatter()
        formatter.formatOptions = [.withFullDate]
        formatter.timeZone = TimeZone(secondsFromGMT: 0)!
        return B0PilotSummary(
            schemaVersion: 2,
            experimentAlias: alias,
            cohortUTCDate: cohortStartedAt.map { formatter.string(from: $0) },
            generatedUTCDate: formatter.string(from: now),
            retainedVisitCount: visits.filter {
                $0.enteredAt >= now.addingTimeInterval(-32 * 24 * 3600)
            }.count,
            manualVoiceStops: manualVoiceStops ?? 0,
            d1Returned: returned(in: 24 * 3600 ..< 48 * 3600, asOf: now),
            d7Returned: returned(in: 168 * 3600 ..< 192 * 3600, asOf: now),
            d30Returned: returned(in: 720 * 3600 ..< 744 * 3600, asOf: now)
        )
    }
}

enum MemoryReferenceFeedbackReason: String, Codable {
    case wrongContent = "wrong_content"
    case wrongSource = "wrong_source"
}

struct MemoryReferenceRecord: Codable, Equatable {
    let exposureID: UUID
    let eventID: UUID
    let memoryID: UUID
    let shownAt: Date
    var feedback: MemoryReferenceFeedbackReason?

    enum CodingKeys: String, CodingKey {
        case exposureID = "exposure_id"
        case eventID = "event_id"
        case memoryID = "memory_id"
        case shownAt = "shown_at"
        case feedback
    }
}

enum CompanionRequestOutcome: String, Codable {
    case model
    case ruleFallback = "rule_fallback"
    case silent
    case unavailable
}

struct CompanionRequestRecord: Codable, Equatable {
    let requestID: UUID
    let startedAt: Date
    let readyAfterMs: Int
    let outcome: CompanionRequestOutcome

    enum CodingKeys: String, CodingKey {
        case requestID = "request_id"
        case startedAt = "started_at"
        case readyAfterMs = "ready_after_ms"
        case outcome
    }
}

enum LocalVisitStoreError: Error, Equatable {
    case corruptHistory
    case unsupportedSchema(Int)
    case petMismatch
}

/// Device-only B0 visit history; it never reads HealthKit or uploads events.
@MainActor
final class LocalVisitStore {
    private let directory: URL
    private let fileManager: FileManager
    private var fileURL: URL { directory.appendingPathComponent("visit-history.json") }

    init(directory: URL, fileManager: FileManager = .default) {
        self.directory = directory
        self.fileManager = fileManager
    }

    func history() throws -> LocalVisitHistory? {
        guard fileManager.fileExists(atPath: fileURL.path) else { return nil }
        do {
            let decoder = JSONDecoder()
            decoder.dateDecodingStrategy = .iso8601
            let history = try decoder.decode(LocalVisitHistory.self, from: Data(contentsOf: fileURL))
            guard history.version == LocalVisitHistory.schemaVersion else {
                throw LocalVisitStoreError.unsupportedSchema(history.version)
            }
            guard (history.manualVoiceStops ?? 0) >= 0 else {
                throw LocalVisitStoreError.corruptHistory
            }
            let exposureIDs = (history.memoryReferences ?? []).map(\.exposureID)
            guard Set(exposureIDs).count == exposureIDs.count else {
                throw LocalVisitStoreError.corruptHistory
            }
            let requestIDs = (history.companionRequests ?? []).map(\.requestID)
            guard Set(requestIDs).count == requestIDs.count,
                  (history.companionRequests ?? []).allSatisfy({ $0.readyAfterMs >= 0 }) else {
                throw LocalVisitStoreError.corruptHistory
            }
            return history
        } catch let error as LocalVisitStoreError {
            throw error
        } catch {
            throw LocalVisitStoreError.corruptHistory
        }
    }

    @discardableResult
    func record(petID: UUID, sessionID: UUID, at time: Date,
                isNewPet: Bool) throws -> Bool {
        var current = try history() ?? LocalVisitHistory(
            version: LocalVisitHistory.schemaVersion, petID: petID,
            cohortStartedAt: isNewPet ? time : nil, visits: []
        )
        guard current.petID == petID else { throw LocalVisitStoreError.petMismatch }
        guard !current.visits.contains(where: { $0.sessionID == sessionID }) else { return false }

        // B0 needs at most 30 days of visits. Keep the cohort anchor but not old session rows.
        let cutoff = time.addingTimeInterval(-32 * 24 * 60 * 60)
        current.visits.append(.init(sessionID: sessionID, enteredAt: time))
        if current.d1ReturnedSnapshot == nil {
            current.d1ReturnedSnapshot = current.returned(
                in: 24 * 3600 ..< 48 * 3600, asOf: time)
        }
        if current.d7ReturnedSnapshot == nil {
            current.d7ReturnedSnapshot = current.returned(
                in: 168 * 3600 ..< 192 * 3600, asOf: time)
        }
        if current.d30ReturnedSnapshot == nil {
            current.d30ReturnedSnapshot = current.returned(
                in: 720 * 3600 ..< 744 * 3600, asOf: time)
        }
        current.visits.removeAll { $0.enteredAt < cutoff }
        current.memoryReferences?.removeAll { $0.shownAt < cutoff }
        current.companionRequests?.removeAll { $0.startedAt < cutoff }
        try fileManager.createDirectory(at: directory, withIntermediateDirectories: true)
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        try encoder.encode(current).write(to: fileURL, options: .atomic)
        return true
    }

    func deleteHistory() throws {
        if fileManager.fileExists(atPath: fileURL.path) {
            try fileManager.removeItem(at: fileURL)
        }
    }

    @discardableResult
    func recordManualVoiceStop(petID: UUID) throws -> Bool {
        guard var current = try history() else { return false }
        guard current.petID == petID else { throw LocalVisitStoreError.petMismatch }
        let previous = current.manualVoiceStops ?? 0
        guard previous >= 0, previous < Int.max else {
            throw LocalVisitStoreError.corruptHistory
        }
        current.manualVoiceStops = previous + 1
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        try encoder.encode(current).write(to: fileURL, options: .atomic)
        return true
    }

    @discardableResult
    func recordMemoryReference(petID: UUID, eventID: UUID, memoryID: UUID,
                               exposureID: UUID, at time: Date) throws -> Bool {
        guard var current = try history() else { return false }
        guard current.petID == petID else { throw LocalVisitStoreError.petMismatch }
        if let old = current.memoryReferences?.first(where: { $0.exposureID == exposureID }) {
            guard old.eventID == eventID, old.memoryID == memoryID else {
                throw LocalVisitStoreError.corruptHistory
            }
            return false
        }
        let cutoff = time.addingTimeInterval(-32 * 24 * 60 * 60)
        current.memoryReferences = (current.memoryReferences ?? []).filter {
            $0.shownAt >= cutoff
        } + [MemoryReferenceRecord(exposureID: exposureID, eventID: eventID,
                                   memoryID: memoryID, shownAt: time, feedback: nil)]
        try write(current)
        return true
    }

    @discardableResult
    func recordMemoryFeedback(petID: UUID, exposureID: UUID,
                              reason: MemoryReferenceFeedbackReason) throws -> Bool {
        guard var current = try history() else { return false }
        guard current.petID == petID else { throw LocalVisitStoreError.petMismatch }
        guard let index = current.memoryReferences?.firstIndex(where: {
            $0.exposureID == exposureID
        }) else { return false }
        guard current.memoryReferences?[index].feedback != reason else { return false }
        current.memoryReferences?[index].feedback = reason
        try write(current)
        return true
    }

    @discardableResult
    func recordCompanionRequest(petID: UUID, requestID: UUID, startedAt: Date,
                                readyAfterMs: Int,
                                outcome: CompanionRequestOutcome,
                                asOf now: Date = Date()) throws -> Bool {
        guard readyAfterMs >= 0 else { throw LocalVisitStoreError.corruptHistory }
        guard var current = try history() else { return false }
        guard current.petID == petID else { throw LocalVisitStoreError.petMismatch }
        if let old = current.companionRequests?.first(where: { $0.requestID == requestID }) {
            // ISO-8601 storage has second precision; compare the persisted second.
            guard old.startedAt.timeIntervalSince1970.rounded(.down) ==
                    startedAt.timeIntervalSince1970.rounded(.down),
                  old.readyAfterMs == readyAfterMs,
                  old.outcome == outcome else { throw LocalVisitStoreError.corruptHistory }
            return false
        }
        let cutoff = now.addingTimeInterval(-32 * 24 * 60 * 60)
        guard startedAt >= cutoff else { return false }
        current.companionRequests = (current.companionRequests ?? []).filter {
            $0.startedAt >= cutoff
        } + [CompanionRequestRecord(requestID: requestID, startedAt: startedAt,
                                    readyAfterMs: readyAfterMs, outcome: outcome)]
        try write(current)
        return true
    }

    private func write(_ history: LocalVisitHistory) throws {
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        try encoder.encode(history).write(to: fileURL, options: .atomic)
    }
}

import Foundation

enum ActivitySourceType: String, Codable {
    case verifiedActivity = "verified_activity"
    case userReport = "user_report"
}

enum MemorySourceType: String, Codable {
    case verifiedActivity = "verified_activity"
    case userReport = "user_report"
    case fictionalEvent = "fictional_event"
}

struct PetIdentity: Codable, Equatable {
    enum Origin: String, Codable {
        case demo
        case hatch
    }

    let petID: UUID
    let species: String
    let assetVersion: String
    let identityOrigin: Origin
    let genomeVersion: Int?
    let appearanceSignature: String?

    enum CodingKeys: String, CodingKey {
        case petID = "pet_id"
        case species
        case assetVersion = "asset_version"
        case identityOrigin = "identity_origin"
        case genomeVersion = "genome_version"
        case appearanceSignature = "appearance_signature"
    }
}

struct ActivityEvent: Codable, Equatable {
    let eventID: UUID
    let petID: UUID
    let sourceType: ActivitySourceType
    let activityType: String
    let startedAt: Date
    let endedAt: Date
    let dedupKey: String
    let consentVersion: Int
    /// Additive v1 field: another source for the same real-world interval points at its first event.
    var linkedToEventID: UUID? = nil
    /// Present only when the user explicitly started and finished a companion outing.
    var accompaniedSessionID: UUID? = nil
    /// Fictional beats shown during this session; never treated as activity facts.
    var fictionalEncounters: [OutingEncounter]? = nil

    enum CodingKeys: String, CodingKey {
        case eventID = "event_id"
        case petID = "pet_id"
        case sourceType = "source_type"
        case activityType = "activity_type"
        case startedAt = "started_at"
        case endedAt = "ended_at"
        case dedupKey = "dedup_key"
        case consentVersion = "consent_version"
        case linkedToEventID = "linked_to_event_id"
        case accompaniedSessionID = "accompanied_session_id"
        case fictionalEncounters = "fictional_encounters"
    }
}

struct AccompaniedOuting: Codable, Equatable {
    let sessionID: UUID
    let petID: UUID
    let activityType: String
    let startedAt: Date
    var encounters: [OutingEncounter] = []

    enum CodingKeys: String, CodingKey {
        case sessionID = "session_id"
        case petID = "pet_id"
        case activityType = "activity_type"
        case startedAt = "started_at"
        case encounters
    }

    init(sessionID: UUID, petID: UUID, activityType: String, startedAt: Date,
         encounters: [OutingEncounter] = []) {
        self.sessionID = sessionID
        self.petID = petID
        self.activityType = activityType
        self.startedAt = startedAt
        self.encounters = encounters
    }

    init(from decoder: Decoder) throws {
        let values = try decoder.container(keyedBy: CodingKeys.self)
        sessionID = try values.decode(UUID.self, forKey: .sessionID)
        petID = try values.decode(UUID.self, forKey: .petID)
        activityType = try values.decode(String.self, forKey: .activityType)
        startedAt = try values.decode(Date.self, forKey: .startedAt)
        encounters = try values.decodeIfPresent([OutingEncounter].self, forKey: .encounters) ?? []
    }
}

struct GrowthEvent: Codable, Equatable {
    let eventID: UUID
    let petID: UUID
    let sourceActivityID: UUID
    let ruleVersion: Int
    let metric: String
    let amount: Int

    enum CodingKeys: String, CodingKey {
        case eventID = "event_id"
        case petID = "pet_id"
        case sourceActivityID = "source_activity_id"
        case ruleVersion = "rule_version"
        case metric
        case amount
    }
}

struct BasicMemory: Codable, Equatable {
    let memoryID: UUID
    let petID: UUID
    let sourceType: MemorySourceType
    let sourceRef: String
    let content: String
    let consentVersion: Int
    let createdAt: Date
    var editedAt: Date? = nil

    enum CodingKeys: String, CodingKey {
        case memoryID = "memory_id"
        case petID = "pet_id"
        case sourceType = "source_type"
        case sourceRef = "source_ref"
        case content
        case consentVersion = "consent_version"
        case createdAt = "created_at"
        case editedAt = "edited_at"
    }
}

extension BasicMemory: Identifiable {
    var id: UUID { memoryID }
}

enum CompanionTone: String, Codable, CaseIterable {
    case quiet
    case curious
    case warm

    var title: String {
        switch self {
        case .quiet: "Quiet"
        case .curious: "Curious"
        case .warm: "Warm"
        }
    }
}

enum CompanionInitiative: String, Codable, CaseIterable {
    case quiet
    case occasional
    case lively

    var title: String {
        switch self {
        case .quiet: "Quiet"
        case .occasional: "Occasional"
        case .lively: "Lively"
        }
    }
}

struct PetPersona: Codable, Equatable {
    let petID: UUID
    var version: Int
    var tonePreference: CompanionTone
    var initiativePreference: CompanionInitiative

    enum CodingKeys: String, CodingKey {
        case petID = "pet_id"
        case version = "persona_version"
        case tonePreference = "tone_preference"
        case initiativePreference = "initiative_preference"
    }

    init(petID: UUID, version: Int, tonePreference: CompanionTone,
         initiativePreference: CompanionInitiative = .quiet) {
        self.petID = petID
        self.version = version
        self.tonePreference = tonePreference
        self.initiativePreference = initiativePreference
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        petID = try container.decode(UUID.self, forKey: .petID)
        version = try container.decode(Int.self, forKey: .version)
        tonePreference = try container.decode(CompanionTone.self, forKey: .tonePreference)
        initiativePreference = try container.decodeIfPresent(
            CompanionInitiative.self, forKey: .initiativePreference) ?? .quiet
    }

    static func initial(for petID: UUID) -> PetPersona {
        PetPersona(petID: petID, version: 1, tonePreference: .quiet)
    }
}

struct PetSnapshot: Codable, Equatable {
    static let currentSchemaVersion = 1

    let schemaVersion: Int
    var identity: PetIdentity?
    var activityEvents: [ActivityEvent]
    var growthEvents: [GrowthEvent]
    var basicMemories: [BasicMemory]
    var activeOuting: AccompaniedOuting? = nil
    var persona: PetPersona? = nil

    enum CodingKeys: String, CodingKey {
        case schemaVersion = "schema_version"
        case identity
        case activityEvents = "activity_events"
        case growthEvents = "growth_events"
        case basicMemories = "basic_memories"
        case activeOuting = "active_outing"
        case persona
    }

    static var empty: PetSnapshot {
        PetSnapshot(schemaVersion: currentSchemaVersion, identity: nil,
                    activityEvents: [], growthEvents: [], basicMemories: [])
    }

    var distinctActivities: [ActivityEvent] {
        activityEvents.filter { $0.linkedToEventID == nil }
    }

    var distinctAccompaniedActivities: [ActivityEvent] {
        distinctActivities.filter { canonical in
            activityEvents.contains {
                ($0.linkedToEventID ?? $0.eventID) == canonical.eventID &&
                $0.accompaniedSessionID != nil
            }
        }
    }

    func canonicalActivity(for eventID: UUID) -> ActivityEvent? {
        guard let event = activityEvents.first(where: { $0.eventID == eventID }) else {
            return nil
        }
        let canonicalID = event.linkedToEventID ?? event.eventID
        return activityEvents.first { $0.eventID == canonicalID }
    }

    func fictionalEncounters(for eventID: UUID) -> [OutingEncounter] {
        guard let canonical = canonicalActivity(for: eventID) else { return [] }
        return activityEvents
            .filter { ($0.linkedToEventID ?? $0.eventID) == canonical.eventID }
            .flatMap { $0.fictionalEncounters ?? [] }
    }
}

enum LocalPetStoreError: Error, Equatable {
    case corruptSnapshot
    case unsupportedSchema(Int)
    case identityMissing
    case petMismatch
    case invalidActivity
    case invalidGrowth
    case invalidMemory
    case invalidOuting
    case companionDeleted
    case restoreConflict
    case unsupportedCloudIdentity
    case invalidCloudRecovery
}

/// Main-actor local B0 storage. This store never reads HealthKit or sends data to a server.
@MainActor
final class LocalPetStore {
    private let directory: URL
    private let fileManager: FileManager
    private let widgetPublisher: WidgetSnapshotPublisher
    private var cachedSnapshot: PetSnapshot?
    private var recoveredFromBackup = false

    init(directory: URL, fileManager: FileManager = .default,
         widgetPublisher: WidgetSnapshotPublisher? = nil) {
        self.directory = directory
        self.fileManager = fileManager
        self.widgetPublisher = widgetPublisher ?? WidgetSnapshotPublisher()
    }

    static func defaultDirectory(fileManager: FileManager = .default) -> URL {
        let directory = fileManager.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("Wildbound", isDirectory: true)
        #if DEBUG && targetEnvironment(simulator)
        if let testID = ProcessInfo.processInfo.environment["WILDBOUND_TEST_RUN_ID"],
           UUID(uuidString: testID) != nil {
            return directory.appendingPathComponent("UITests", isDirectory: true)
                .appendingPathComponent(testID, isDirectory: true)
        }
        #endif
        return directory
    }

    func snapshot() throws -> PetSnapshot {
        if isCompanionDeleted() {
            try finishDeletion()
            return .empty
        }
        if let cachedSnapshot { return cachedSnapshot }
        let primary = snapshotURL
        let backup = backupURL

        if fileManager.fileExists(atPath: primary.path) {
            do {
                let loaded = try decode(primary)
                cachedSnapshot = loaded
                return loaded
            } catch LocalPetStoreError.unsupportedSchema(let version) {
                throw LocalPetStoreError.unsupportedSchema(version)
            } catch {
                guard fileManager.fileExists(atPath: backup.path),
                      let recovered = try? decode(backup) else {
                    throw LocalPetStoreError.corruptSnapshot
                }
                recoveredFromBackup = true
                cachedSnapshot = recovered
                return recovered
            }
        }

        if fileManager.fileExists(atPath: backup.path) {
            guard let recovered = try? decode(backup) else {
                throw LocalPetStoreError.corruptSnapshot
            }
            recoveredFromBackup = true
            cachedSnapshot = recovered
            return recovered
        }

        let empty = PetSnapshot.empty
        cachedSnapshot = empty
        return empty
    }

    /// Creates an identity for the existing fixed-art demo; it is not a hatch or DNA issuance.
    @discardableResult
    func createDemoIdentity() throws -> PetIdentity {
        guard !isCompanionDeleted() else { throw LocalPetStoreError.companionDeleted }
        var current = try snapshot()
        if let identity = current.identity {
            if current.persona == nil {
                current.persona = .initial(for: identity.petID)
                try persist(current)
            }
            widgetPublisher.publishIfChanged(current)
            return identity
        }
        let identity = PetIdentity(petID: UUID(), species: "forest_spirit",
                                   assetVersion: WidgetSnapshot.forestSpiritAssetVersion,
                                   identityOrigin: .demo, genomeVersion: nil,
                                   appearanceSignature: nil)
        current.identity = identity
        current.persona = .initial(for: identity.petID)
        try persist(current)
        return identity
    }

    func canRestoreCloudPet(_ cloud: CompanionCloudPetSnapshot) throws -> Bool {
        guard cloud.identity.species == "forest_spirit",
              cloud.identity.assetVersion == WidgetSnapshot.forestSpiritAssetVersion,
              cloud.identity.identityOrigin == .demo,
              cloud.identity.genomeVersion == nil,
              cloud.identity.appearanceSignature == nil,
              cloud.persona == nil || (cloud.persona?.petID == cloud.identity.petID &&
                                      (cloud.persona?.version ?? 0) > 0) else {
            throw LocalPetStoreError.unsupportedCloudIdentity
        }
        guard !isCompanionDeleted(),
              try CompanionAccountDeletionStore(directory: directory,
                                                fileManager: fileManager).pending() == nil else {
            return false
        }
        let connection = CompanionCloudConnectionStore(directory: directory,
                                                        fileManager: fileManager)
        guard try connection.activeClaim() == nil,
              (try connection.pendingDeletions()).isEmpty else { return false }
        let current = try snapshot()
        guard current.activityEvents.isEmpty, current.growthEvents.isEmpty,
              current.basicMemories.isEmpty, current.activeOuting == nil else { return false }
        guard let local = current.identity else { return true }
        if local == cloud.identity {
            return current.persona == (cloud.persona ?? PetPersona.initial(for: local.petID))
        }
        return local.identityOrigin == .demo &&
            current.persona == PetPersona.initial(for: local.petID)
    }

    /// Restores only cloud identity and tone; activities and growth were never backed up.
    func restoreCloudPet(_ cloud: CompanionCloudPetSnapshot) throws {
        guard try canRestoreCloudPet(cloud) else {
            throw LocalPetStoreError.restoreConflict
        }
        if try snapshot().identity == cloud.identity {
            try LocalVisitStore(directory: directory, fileManager: fileManager).deleteHistory()
            return
        }
        var next = PetSnapshot.empty
        next.identity = cloud.identity
        next.persona = cloud.persona ?? .initial(for: cloud.identity.petID)
        try persist(next, preservePrevious: false)
        try LocalVisitStore(directory: directory, fileManager: fileManager).deleteHistory()
    }

    /// Imports only the self-reported source events needed by confirmed cloud
    /// memories. No bond or growth event is minted for recovered history.
    @discardableResult
    func importSharedCloudMemories(_ bundle: CompanionCloudMemoryBundle,
                                   confirmedByUser: Bool,
                                   importedAt: Date = Date()) throws -> Int {
        var current = try snapshot()
        guard confirmedByUser, current.identity?.petID == bundle.petID,
              bundle.schemaVersion == 1, bundle.consentVersion > 0,
              current.activeOuting == nil,
              Set(bundle.activities.map(\.eventID)) ==
                Set(bundle.memories.map(\.sourceRef)) else {
            throw LocalPetStoreError.invalidCloudRecovery
        }
        let originalActivityCount = current.activityEvents.count
        var seenEvents = Set<UUID>()
        for remote in bundle.activities {
            try validate(remote, in: current)
            let duration = remote.endedAt.timeIntervalSince(remote.startedAt)
            guard seenEvents.insert(remote.eventID).inserted,
                  remote.sourceType == .userReport,
                  ["walk", "run", "hike"].contains(remote.activityType),
                  (900...86400).contains(duration), remote.consentVersion > 0,
                  remote.linkedToEventID == nil,
                  remote.accompaniedSessionID == nil,
                  remote.fictionalEncounters == nil else {
                throw LocalPetStoreError.invalidCloudRecovery
            }
            if let existing = current.activityEvents.first(where: {
                $0.eventID == remote.eventID
            }) {
                var normalized = remote
                normalized.linkedToEventID = existing.linkedToEventID
                guard normalized == existing else {
                    throw LocalPetStoreError.restoreConflict
                }
                continue
            }
            guard !current.activityEvents.contains(where: {
                $0.dedupKey == remote.dedupKey
            }) else { throw LocalPetStoreError.restoreConflict }
            var saved = remote
            if let matching = current.activityEvents.first(where: {
                ActivityIntervalMatcher.isSameActivity($0, remote)
            }) {
                saved.linkedToEventID = matching.linkedToEventID ?? matching.eventID
            }
            current.activityEvents.append(saved)
        }
        var imported = 0
        var seenMemories = Set<UUID>()
        for remote in bundle.memories {
            guard seenMemories.insert(remote.memoryID).inserted,
                  remote.petID == bundle.petID,
                  remote.consentVersion == bundle.consentVersion,
                  remote.userConfirmed,
                  (1...160).contains(remote.content.count),
                  let source = MemorySourceType(rawValue: remote.sourceType),
                  source == .userReport || source == .fictionalEvent,
                  current.activityEvents.contains(where: {
                      $0.eventID == remote.sourceRef && $0.sourceType == .userReport
                  }) else { throw LocalPetStoreError.invalidCloudRecovery }
            if let existing = current.basicMemories.first(where: {
                $0.memoryID == remote.memoryID
            }) {
                guard existing.petID == remote.petID,
                      existing.sourceType == source,
                      existing.sourceRef == remote.sourceRef.uuidString,
                      existing.content == remote.content,
                      existing.consentVersion == remote.consentVersion else {
                    throw LocalPetStoreError.restoreConflict
                }
                continue
            }
            guard !current.basicMemories.contains(where: {
                $0.sourceType == source && $0.sourceRef == remote.sourceRef.uuidString
            }) else { throw LocalPetStoreError.restoreConflict }
            current.basicMemories.append(BasicMemory(
                memoryID: remote.memoryID, petID: remote.petID, sourceType: source,
                sourceRef: remote.sourceRef.uuidString, content: remote.content,
                consentVersion: remote.consentVersion, createdAt: importedAt))
            imported += 1
        }
        if imported > 0 || current.activityEvents.count != originalActivityCount {
            try persist(current, preservePrevious: false)
        }
        return imported
    }

    func isCompanionDeleted() -> Bool {
        fileManager.fileExists(atPath: deletionMarkerURL.path)
    }

    /// Write a tombstone before removing data. If deletion is interrupted, the
    /// next launch finishes it before an identity or backup can be read again.
    func deleteAllLocalData() throws {
        try fileManager.createDirectory(at: directory, withIntermediateDirectories: true)
        try Data().write(to: deletionMarkerURL, options: .atomic)
        try finishDeletion()
    }

    @discardableResult
    func startNewCompanion() throws -> PetIdentity {
        if isCompanionDeleted() {
            try finishDeletion()
            try fileManager.removeItem(at: deletionMarkerURL)
            cachedSnapshot = .empty
        }
        return try createDemoIdentity()
    }

    @discardableResult
    func setPersonaTone(_ tone: CompanionTone) throws -> Bool {
        var current = try snapshot()
        guard let identity = current.identity else { throw LocalPetStoreError.identityMissing }
        var persona = current.persona ?? .initial(for: identity.petID)
        guard persona.petID == identity.petID, persona.version > 0,
              persona.version < Int.max else {
            throw LocalPetStoreError.petMismatch
        }
        guard persona.tonePreference != tone else { return false }
        persona.version += 1
        persona.tonePreference = tone
        current.persona = persona
        try persist(current)
        return true
    }

    @discardableResult
    func resetPersona() throws -> Bool {
        try setPersonaTone(.quiet)
    }

    @discardableResult
    func setCompanionInitiative(_ initiative: CompanionInitiative) throws -> Bool {
        var current = try snapshot()
        guard let identity = current.identity else { throw LocalPetStoreError.identityMissing }
        var persona = current.persona ?? .initial(for: identity.petID)
        guard persona.petID == identity.petID, persona.version > 0,
              persona.version < Int.max else { throw LocalPetStoreError.petMismatch }
        guard persona.initiativePreference != initiative else { return false }
        persona.version += 1
        persona.initiativePreference = initiative
        current.persona = persona
        try persist(current)
        return true
    }

    /// Returns false when the same logical event has already been saved.
    @discardableResult
    func recordActivity(_ event: ActivityEvent) throws -> Bool {
        var current = try snapshot()
        try validate(event, in: current)
        guard event.linkedToEventID == nil, event.accompaniedSessionID == nil else {
            throw LocalPetStoreError.invalidActivity
        }
        if current.activityEvents.contains(where: {
            $0.eventID == event.eventID || $0.dedupKey == event.dedupKey
        }) { return false }

        current.activityEvents.append(event)
        try persist(current)
        return true
    }

    /// Saves a self-reported adventure and its small daily bond reward in one snapshot.
    /// The rule deliberately ignores distance and intensity; it is a B0 tuning candidate.
    @discardableResult
    func recordManualAdventure(_ event: ActivityEvent,
                               calendar: Calendar = .current) throws -> Bool {
        guard event.sourceType == .userReport, event.accompaniedSessionID == nil else {
            throw LocalPetStoreError.invalidActivity
        }
        return try recordAdventure(event, calendar: calendar, awardBond: true)
    }

    /// Accepts only normalized HealthKit workouts from the caller's explicit import flow.
    @discardableResult
    func recordHealthWorkout(_ event: ActivityEvent,
                             calendar: Calendar = .current,
                             now: Date = Date()) throws -> Bool {
        guard event.sourceType == .verifiedActivity,
              event.accompaniedSessionID == nil,
              event.dedupKey == "healthkit:\(event.eventID.uuidString)" else {
            throw LocalPetStoreError.invalidActivity
        }
        // Historical imports populate the journal without retroactive growth.
        return try recordAdventure(event, calendar: calendar,
                                   awardBond: calendar.isDate(event.endedAt, inSameDayAs: now))
    }

    @discardableResult
    func beginOuting(activityType: String, at time: Date = Date()) throws -> AccompaniedOuting {
        var current = try snapshot()
        guard let identity = current.identity else { throw LocalPetStoreError.identityMissing }
        guard ["walk", "run", "hike"].contains(activityType) else {
            throw LocalPetStoreError.invalidOuting
        }
        if let active = current.activeOuting {
            guard active.petID == identity.petID else { throw LocalPetStoreError.petMismatch }
            return active
        }
        let outing = AccompaniedOuting(sessionID: UUID(), petID: identity.petID,
                                        activityType: activityType, startedAt: time)
        current.activeOuting = outing
        try persist(current)
        return outing
    }

    @discardableResult
    func recordOutingEncounter(id: UUID, encounter: OutingEncounter,
                               at time: Date = Date()) throws -> Bool {
        var current = try snapshot()
        guard var outing = current.activeOuting, outing.sessionID == id,
              current.identity?.petID == outing.petID,
              encounter.elapsedSeconds >= 0, encounter.beatIndex >= 0,
              encounter.elapsedSeconds <= Int(time.timeIntervalSince(outing.startedAt)),
              encounter.elapsedSeconds < 24 * 60 * 60,
              !encounter.id.isEmpty else { throw LocalPetStoreError.invalidOuting }
        if let last = outing.encounters.last {
            guard encounter.beatIndex > last.beatIndex,
                  encounter.elapsedSeconds > last.elapsedSeconds else { return false }
        }
        outing.encounters.append(encounter)
        current.activeOuting = outing
        try persist(current)
        return true
    }

    @discardableResult
    func cancelOuting(id: UUID) throws -> Bool {
        var current = try snapshot()
        guard current.activeOuting?.sessionID == id else { return false }
        current.activeOuting = nil
        // A stale recovery copy must not restart a canceled outing.
        try persist(current, preservePrevious: false)
        return true
    }

    @discardableResult
    func finishOuting(id: UUID, at time: Date = Date(),
                      calendar: Calendar = .current) throws -> Bool {
        let current = try snapshot()
        if current.activeOuting == nil,
           current.activityEvents.contains(where: { $0.accompaniedSessionID == id }) {
            return false
        }
        guard let outing = current.activeOuting, outing.sessionID == id,
              current.identity?.petID == outing.petID,
              (15 * 60 ... 24 * 60 * 60).contains(time.timeIntervalSince(outing.startedAt)) else {
            throw LocalPetStoreError.invalidOuting
        }
        var event = ActivityEvent(
            eventID: id, petID: outing.petID, sourceType: .userReport,
            activityType: outing.activityType, startedAt: outing.startedAt, endedAt: time,
            dedupKey: "manual:\(id.uuidString)", consentVersion: 0,
            accompaniedSessionID: id
        )
        event.fictionalEncounters = outing.encounters
        return try recordAdventure(event, calendar: calendar, awardBond: true,
                                   clearingOuting: id)
    }

    private func recordAdventure(_ event: ActivityEvent,
                                 calendar: Calendar,
                                 awardBond: Bool,
                                 clearingOuting: UUID? = nil) throws -> Bool {
        var current = try snapshot()
        try validate(event, in: current)
        guard event.linkedToEventID == nil,
              event.accompaniedSessionID == clearingOuting,
              (clearingOuting == nil || current.activeOuting?.sessionID == clearingOuting),
              ["walk", "run", "hike"].contains(event.activityType),
              event.endedAt.timeIntervalSince(event.startedAt) >= 15 * 60 else {
            throw LocalPetStoreError.invalidActivity
        }
        if current.activityEvents.contains(where: {
            $0.eventID == event.eventID || $0.dedupKey == event.dedupKey
        }) {
            if clearingOuting != nil {
                current.activeOuting = nil
                try persist(current, preservePrevious: false)
            }
            return false
        }

        let matching = current.activityEvents.first {
            ActivityIntervalMatcher.isSameActivity($0, event)
        }
        var savedEvent = event
        savedEvent.linkedToEventID = matching?.linkedToEventID ?? matching?.eventID

        let alreadyRewardedToday = current.growthEvents.contains { growth in
            guard growth.metric == "bond", growth.ruleVersion == 1,
                  let source = current.activityEvents.first(where: {
                      $0.eventID == growth.sourceActivityID
                  }) else { return false }
            return calendar.isDate(source.endedAt, inSameDayAs: event.endedAt)
        }
        current.activityEvents.append(savedEvent)
        if clearingOuting != nil { current.activeOuting = nil }
        if awardBond && matching == nil && !alreadyRewardedToday {
            current.growthEvents.append(GrowthEvent(
                eventID: UUID(), petID: event.petID, sourceActivityID: event.eventID,
                ruleVersion: 1, metric: "bond", amount: 1
            ))
        }
        try persist(current, preservePrevious: clearingOuting == nil)
        return true
    }

    /// Growth amounts are supplied by a later deterministic rule engine, never by an LLM.
    @discardableResult
    func recordGrowth(_ event: GrowthEvent) throws -> Bool {
        var current = try snapshot()
        guard let identity = current.identity else { throw LocalPetStoreError.identityMissing }
        guard event.petID == identity.petID else { throw LocalPetStoreError.petMismatch }
        guard current.activityEvents.contains(where: { $0.eventID == event.sourceActivityID }),
              event.ruleVersion > 0, event.amount >= 0,
              !event.metric.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw LocalPetStoreError.invalidGrowth
        }
        if current.growthEvents.contains(where: {
            $0.eventID == event.eventID ||
            ($0.sourceActivityID == event.sourceActivityID &&
             $0.ruleVersion == event.ruleVersion && $0.metric == event.metric)
        }) { return false }
        current.growthEvents.append(event)
        try persist(current)
        return true
    }

    /// B0 stores only memories explicitly confirmed in the local journal.
    @discardableResult
    func recordMemory(_ memory: BasicMemory) throws -> Bool {
        var current = try snapshot()
        guard let identity = current.identity else { throw LocalPetStoreError.identityMissing }
        guard memory.petID == identity.petID else { throw LocalPetStoreError.petMismatch }
        guard !memory.content.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              memory.content.count <= 160,
              !memory.sourceRef.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              memory.consentVersion >= 0 else { throw LocalPetStoreError.invalidMemory }
        guard let sourceID = UUID(uuidString: memory.sourceRef),
              current.activityEvents.contains(where: { event in
                  event.eventID == sourceID &&
                  (memory.sourceType == .fictionalEvent ||
                   (memory.sourceType == .verifiedActivity && event.sourceType == .verifiedActivity) ||
                   (memory.sourceType == .userReport && event.sourceType == .userReport))
              }) else { throw LocalPetStoreError.invalidMemory }
        if current.basicMemories.contains(where: {
            $0.memoryID == memory.memoryID ||
            ($0.sourceType == memory.sourceType && $0.sourceRef == memory.sourceRef)
        }) {
            return false
        }
        current.basicMemories.append(memory)
        try persist(current)
        return true
    }

    @discardableResult
    func deleteMemory(id: UUID) throws -> Bool {
        var current = try snapshot()
        guard current.basicMemories.contains(where: { $0.memoryID == id }) else { return false }
        try CompanionCloudMemoryStore(directory: directory,
                                      fileManager: fileManager).prepareMemoryRemoval(id)
        let previousCount = current.basicMemories.count
        current.basicMemories.removeAll { $0.memoryID == id }
        guard current.basicMemories.count != previousCount else { return false }
        // A stale recovery copy must not restore a memory the user deleted.
        try persist(current, preservePrevious: false)
        return true
    }

    @discardableResult
    func updateMemory(id: UUID, content: String) throws -> Bool {
        var current = try snapshot()
        guard let identity = current.identity,
              let index = current.basicMemories.firstIndex(where: { $0.memoryID == id }),
              current.basicMemories[index].petID == identity.petID else {
            throw LocalPetStoreError.invalidMemory
        }
        let edited = content.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !edited.isEmpty, edited.count <= 160 else {
            throw LocalPetStoreError.invalidMemory
        }
        let original = current.basicMemories[index]
        guard original.content != edited else { return false }
        try CompanionCloudMemoryStore(directory: directory,
                                      fileManager: fileManager).prepareMemoryRemoval(id)
        current.basicMemories[index] = BasicMemory(
            memoryID: original.memoryID, petID: original.petID,
            sourceType: original.sourceType, sourceRef: original.sourceRef,
            content: edited, consentVersion: original.consentVersion,
            createdAt: original.createdAt, editedAt: Date()
        )
        // A recovery copy must not resurrect the text the user corrected.
        try persist(current, preservePrevious: false)
        return true
    }

    func exportMemories() throws -> String {
        let current = try snapshot()
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        let data = try encoder.encode(current.basicMemories)
        guard let text = String(data: data, encoding: .utf8) else {
            throw LocalPetStoreError.invalidMemory
        }
        return text
    }

    private var snapshotURL: URL { directory.appendingPathComponent("pet-snapshot.json") }
    private var backupURL: URL { directory.appendingPathComponent("pet-snapshot.backup.json") }
    private var deletionMarkerURL: URL {
        directory.appendingPathComponent("companion-deleted.marker")
    }

    private func finishDeletion() throws {
        try CompanionCloudConnectionStore(directory: directory,
                                          fileManager: fileManager).prepareLocalDeletion()
        for url in [snapshotURL, backupURL] where fileManager.fileExists(atPath: url.path) {
            try fileManager.removeItem(at: url)
        }
        try LocalVisitStore(directory: directory, fileManager: fileManager).deleteHistory()
        try widgetPublisher.clear()
        cachedSnapshot = .empty
        recoveredFromBackup = false
    }

    private func validate(_ event: ActivityEvent, in current: PetSnapshot) throws {
        guard let identity = current.identity else { throw LocalPetStoreError.identityMissing }
        guard event.petID == identity.petID else { throw LocalPetStoreError.petMismatch }
        guard event.startedAt <= event.endedAt,
              !event.activityType.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              !event.dedupKey.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              event.consentVersion >= 0 else { throw LocalPetStoreError.invalidActivity }
    }

    private func decode(_ url: URL) throws -> PetSnapshot {
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        let decoded = try decoder.decode(PetSnapshot.self, from: Data(contentsOf: url))
        guard decoded.schemaVersion == PetSnapshot.currentSchemaVersion else {
            throw LocalPetStoreError.unsupportedSchema(decoded.schemaVersion)
        }
        if let persona = decoded.persona,
           (decoded.identity?.petID != persona.petID || persona.version < 1) {
            throw LocalPetStoreError.corruptSnapshot
        }
        return decoded
    }

    private func persist(_ next: PetSnapshot, preservePrevious: Bool = true) throws {
        try fileManager.createDirectory(at: directory, withIntermediateDirectories: true)
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        let data = try encoder.encode(next)

        if !preservePrevious && fileManager.fileExists(atPath: backupURL.path) {
            try fileManager.removeItem(at: backupURL)
        } else if preservePrevious && !recoveredFromBackup &&
                    fileManager.fileExists(atPath: snapshotURL.path) {
            if fileManager.fileExists(atPath: backupURL.path) {
                try fileManager.removeItem(at: backupURL)
            }
            try fileManager.copyItem(at: snapshotURL, to: backupURL)
        }
        try data.write(to: snapshotURL, options: .atomic)
        if !preservePrevious {
            try data.write(to: backupURL, options: .atomic)
        }
        recoveredFromBackup = false
        cachedSnapshot = next
        widgetPublisher.publishIfChanged(next)
    }
}

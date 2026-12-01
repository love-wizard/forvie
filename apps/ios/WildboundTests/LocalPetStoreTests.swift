import Foundation
import XCTest
@testable import WildboundApp

@MainActor
final class LocalPetStoreTests: XCTestCase {
    private func temporaryDirectory() -> URL {
        FileManager.default.temporaryDirectory
            .appendingPathComponent("WildboundPetStoreTests-\(UUID().uuidString)", isDirectory: true)
    }

    private func activity(petID: UUID, source: ActivitySourceType = .userReport,
                          dedupKey: String = "manual:first") -> ActivityEvent {
        ActivityEvent(eventID: UUID(), petID: petID, sourceType: source,
                      activityType: "hike", startedAt: Date(timeIntervalSince1970: 100),
                      endedAt: Date(timeIntervalSince1970: 200), dedupKey: dedupKey,
                      consentVersion: 0)
    }

    func testDemoIdentityPersistsWithoutInventingGenome() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let first = LocalPetStore(directory: directory)
        let identity = try first.createDemoIdentity()
        XCTAssertEqual(identity.identityOrigin, .demo)
        XCTAssertNil(identity.genomeVersion)
        XCTAssertNil(identity.appearanceSignature)

        let reloaded = LocalPetStore(directory: directory)
        XCTAssertEqual(try reloaded.createDemoIdentity(), identity)
        XCTAssertEqual(try reloaded.snapshot().schemaVersion, 1)
        let data = try Data(contentsOf: directory.appendingPathComponent("pet-snapshot.json"))
        let json = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        XCTAssertEqual(json["schema_version"] as? Int, 1)
        let savedIdentity = try XCTUnwrap(json["identity"] as? [String: Any])
        XCTAssertEqual(savedIdentity["pet_id"] as? String, identity.petID.uuidString)
        XCTAssertEqual(savedIdentity["identity_origin"] as? String, "demo")
        XCTAssertEqual(try reloaded.snapshot().persona,
                       PetPersona.initial(for: identity.petID))
    }

    func testPersonaPreferencePersistsResetsAndMigratesLegacySnapshot() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let identity = try store.createDemoIdentity()
        XCTAssertEqual(try store.snapshot().persona?.tonePreference, .quiet)
        XCTAssertTrue(try store.setPersonaTone(.warm))
        XCTAssertFalse(try store.setPersonaTone(.warm))
        XCTAssertEqual(try LocalPetStore(directory: directory).snapshot().persona?.version, 2)
        XCTAssertTrue(try store.resetPersona())
        XCTAssertEqual(try LocalPetStore(directory: directory).snapshot().persona?.tonePreference, .quiet)
        XCTAssertEqual(try store.snapshot().persona?.version, 3)
        XCTAssertEqual(try store.snapshot().identity, identity)
        XCTAssertTrue(try store.setCompanionInitiative(.occasional))
        XCTAssertFalse(try store.setCompanionInitiative(.occasional))
        XCTAssertEqual(try LocalPetStore(directory: directory).snapshot().persona?.initiativePreference,
                       .occasional)
        XCTAssertEqual(try store.snapshot().persona?.version, 4)

        let primary = directory.appendingPathComponent("pet-snapshot.json")
        let data = try Data(contentsOf: primary)
        var json = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        json.removeValue(forKey: "persona")
        try JSONSerialization.data(withJSONObject: json).write(to: primary)
        let migrated = LocalPetStore(directory: directory)
        XCTAssertEqual(try migrated.createDemoIdentity(), identity)
        XCTAssertEqual(try migrated.snapshot().persona, .initial(for: identity.petID))
    }

    func testLegacyPersonaWithoutInitiativeDefaultsToQuiet() throws {
        let petID = UUID()
        let data = try JSONSerialization.data(withJSONObject: [
            "pet_id": petID.uuidString,
            "persona_version": 3,
            "tone_preference": "warm",
        ])
        let persona = try JSONDecoder().decode(PetPersona.self, from: data)
        XCTAssertEqual(persona.petID, petID)
        XCTAssertEqual(persona.version, 3)
        XCTAssertEqual(persona.tonePreference, .warm)
        XCTAssertEqual(persona.initiativePreference, .quiet)
    }

    func testDeleteAllDataPreventsBackupRecoveryUntilExplicitNewStart() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let widgetStore = WidgetSnapshotStore(directory: directory.appendingPathComponent("group"))
        let publisher = WidgetSnapshotPublisher(store: widgetStore, reload: { })
        let store = LocalPetStore(directory: directory, widgetPublisher: publisher)
        let old = try store.createDemoIdentity()
        let visitStore = LocalVisitStore(directory: directory)
        try visitStore.record(petID: old.petID, sessionID: UUID(),
                              at: Date(), isNewPet: true)
        let exposureID = UUID()
        try visitStore.recordMemoryReference(
            petID: old.petID, eventID: UUID(), memoryID: UUID(),
            exposureID: exposureID, at: Date())
        try visitStore.recordMemoryFeedback(
            petID: old.petID, exposureID: exposureID, reason: .wrongContent)
        XCTAssertNotNil(widgetStore.read())
        let primary = directory.appendingPathComponent("pet-snapshot.json")
        let backup = directory.appendingPathComponent("pet-snapshot.backup.json")
        let stale = try Data(contentsOf: primary)

        try store.deleteAllLocalData()
        XCTAssertTrue(store.isCompanionDeleted())
        XCTAssertFalse(FileManager.default.fileExists(atPath: primary.path))
        XCTAssertFalse(FileManager.default.fileExists(atPath: backup.path))
        XCTAssertNil(try visitStore.history())
        XCTAssertNil(widgetStore.read())
        XCTAssertThrowsError(try store.createDemoIdentity()) { error in
            XCTAssertEqual(error as? LocalPetStoreError, .companionDeleted)
        }

        // An interrupted cleanup must never read an old primary or backup.
        try stale.write(to: primary)
        try stale.write(to: backup)
        let relaunched = LocalPetStore(directory: directory, widgetPublisher: publisher)
        XCTAssertNil(try relaunched.snapshot().identity)
        XCTAssertFalse(FileManager.default.fileExists(atPath: primary.path))
        XCTAssertFalse(FileManager.default.fileExists(atPath: backup.path))
        let replacement = try relaunched.startNewCompanion()
        XCTAssertNotEqual(replacement.petID, old.petID)
        XCTAssertFalse(relaunched.isCompanionDeleted())
        XCTAssertEqual(try LocalPetStore(directory: directory).snapshot().identity,
                       replacement)
        XCTAssertNil(try visitStore.history())
    }

    func testActivitiesAndGrowthStayIdempotentAfterReload() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        let first = activity(petID: pet.petID)
        XCTAssertTrue(try store.recordActivity(first))
        XCTAssertFalse(try store.recordActivity(first))
        XCTAssertFalse(try store.recordActivity(activity(petID: pet.petID)))

        let growth = GrowthEvent(eventID: UUID(), petID: pet.petID,
                                 sourceActivityID: first.eventID, ruleVersion: 1,
                                 metric: "bond", amount: 2)
        XCTAssertTrue(try store.recordGrowth(growth))
        XCTAssertFalse(try store.recordGrowth(growth))
        let reloaded = LocalPetStore(directory: directory)
        XCTAssertEqual(try reloaded.snapshot().activityEvents, [first])
        XCTAssertEqual(try reloaded.snapshot().growthEvents, [growth])
        XCTAssertFalse(try reloaded.recordGrowth(growth))
    }

    func testInvalidSourceAndForeignPetCannotBeSaved() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        let report = activity(petID: pet.petID)
        XCTAssertTrue(try store.recordActivity(report))
        let falseVerifiedMemory = BasicMemory(memoryID: UUID(), petID: pet.petID,
                                             sourceType: .verifiedActivity,
                                             sourceRef: report.eventID.uuidString,
                                             content: "A mountain", consentVersion: 0,
                                             createdAt: Date())
        XCTAssertThrowsError(try store.recordMemory(falseVerifiedMemory)) { error in
            XCTAssertEqual(error as? LocalPetStoreError, .invalidMemory)
        }
        XCTAssertThrowsError(try store.recordActivity(activity(petID: UUID()))) { error in
            XCTAssertEqual(error as? LocalPetStoreError, .petMismatch)
        }
        XCTAssertTrue(try store.snapshot().basicMemories.isEmpty)
    }

    func testActivityMemoryRequiresMatchingSavedSourceAndBoundedText() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        let report = activity(petID: pet.petID)
        XCTAssertTrue(try store.recordActivity(report))
        let saved = BasicMemory(memoryID: UUID(), petID: pet.petID,
                                sourceType: .userReport,
                                sourceRef: report.eventID.uuidString,
                                content: "You reported a walk.", consentVersion: 0,
                                createdAt: Date())
        XCTAssertTrue(try store.recordMemory(saved))
        XCTAssertFalse(try store.recordMemory(saved))
        XCTAssertThrowsError(try store.recordMemory(BasicMemory(
            memoryID: UUID(), petID: pet.petID, sourceType: .userReport,
            sourceRef: UUID().uuidString, content: "Unsaved walk",
            consentVersion: 0, createdAt: Date()
        )))
        XCTAssertThrowsError(try store.recordMemory(BasicMemory(
            memoryID: UUID(), petID: pet.petID, sourceType: .fictionalEvent,
            sourceRef: report.eventID.uuidString,
            content: String(repeating: "x", count: 161),
            consentVersion: 0, createdAt: Date()
        )))
        let verified = ActivityEvent(eventID: UUID(), petID: pet.petID,
                                     sourceType: .verifiedActivity,
                                     activityType: "walk", startedAt: report.startedAt,
                                     endedAt: report.endedAt,
                                     dedupKey: "health:\(UUID().uuidString)",
                                     consentVersion: 1)
        XCTAssertTrue(try store.recordActivity(verified))
        let workoutMemory = BasicMemory(memoryID: UUID(), petID: pet.petID,
                                        sourceType: .verifiedActivity,
                                        sourceRef: verified.eventID.uuidString,
                                        content: "An Apple Health workout records a walk.",
                                        consentVersion: 1, createdAt: Date())
        XCTAssertTrue(try store.recordMemory(workoutMemory))
        XCTAssertEqual(try store.snapshot().basicMemories.count, 2)
    }

    func testCorruptPrimaryRecoversBackupWithoutChangingIdentity() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        XCTAssertTrue(try store.recordActivity(activity(petID: pet.petID)))
        let primary = directory.appendingPathComponent("pet-snapshot.json")
        try Data("broken".utf8).write(to: primary)

        let recovered = LocalPetStore(directory: directory)
        XCTAssertEqual(try recovered.snapshot().identity, pet)
        XCTAssertEqual(try recovered.snapshot().activityEvents.count, 0) // last valid backup
        XCTAssertTrue(try recovered.recordActivity(activity(petID: pet.petID)))
        XCTAssertEqual(try LocalPetStore(directory: directory).snapshot().identity, pet)
    }

    func testCorruptOnlyCopyFailsInsteadOfIssuingNewIdentity() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        _ = try store.createDemoIdentity()
        try Data("broken".utf8).write(to: directory.appendingPathComponent("pet-snapshot.json"))
        let reopened = LocalPetStore(directory: directory)
        XCTAssertThrowsError(try reopened.createDemoIdentity()) { error in
            XCTAssertEqual(error as? LocalPetStoreError, .corruptSnapshot)
        }
    }

    func testFutureSchemaIsRejectedWithoutFallingBackToOldIdentity() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        _ = try store.createDemoIdentity()
        let primary = directory.appendingPathComponent("pet-snapshot.json")
        let data = try Data(contentsOf: primary)
        var json = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        json["schema_version"] = 2
        try JSONSerialization.data(withJSONObject: json).write(to: primary)

        XCTAssertThrowsError(try LocalPetStore(directory: directory).snapshot()) { error in
            XCTAssertEqual(error as? LocalPetStoreError, .unsupportedSchema(2))
        }
    }

    func testManualAdventuresAreAtomicAndBondIsCappedPerDay() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = try XCTUnwrap(TimeZone(secondsFromGMT: 0))

        func manual(at end: TimeInterval) -> ActivityEvent {
            let id = UUID()
            return ActivityEvent(eventID: id, petID: pet.petID,
                                 sourceType: .userReport, activityType: "walk",
                                 startedAt: Date(timeIntervalSince1970: end - 1800),
                                 endedAt: Date(timeIntervalSince1970: end),
                                 dedupKey: "manual:\(id.uuidString)", consentVersion: 0)
        }

        let first = manual(at: 1_800_000_000)
        let second = manual(at: 1_800_007_200)
        let nextDay = manual(at: 1_800_086_400)
        XCTAssertTrue(try store.recordManualAdventure(first, calendar: calendar))
        XCTAssertFalse(try store.recordManualAdventure(first, calendar: calendar))
        XCTAssertTrue(try store.recordManualAdventure(second, calendar: calendar))
        XCTAssertTrue(try store.recordManualAdventure(nextDay, calendar: calendar))

        let reloaded = try LocalPetStore(directory: directory).snapshot()
        XCTAssertEqual(reloaded.activityEvents.count, 3)
        XCTAssertEqual(reloaded.growthEvents.count, 2)
        XCTAssertEqual(reloaded.growthEvents.reduce(0) { $0 + $1.amount }, 2)
        XCTAssertEqual(Set(reloaded.growthEvents.map(\.sourceActivityID)),
                       Set([first.eventID, nextDay.eventID]))
    }

    func testManualAdventureRejectsShortOrClaimedVerifiedActivity() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        let short = activity(petID: pet.petID)
        XCTAssertThrowsError(try store.recordManualAdventure(short))
        let claimedVerified = ActivityEvent(eventID: UUID(), petID: pet.petID,
                                            sourceType: .verifiedActivity,
                                            activityType: "hike",
                                            startedAt: Date(timeIntervalSince1970: 0),
                                            endedAt: Date(timeIntervalSince1970: 1800),
                                            dedupKey: "manual:invalid", consentVersion: 0)
        XCTAssertThrowsError(try store.recordManualAdventure(claimedVerified))
        XCTAssertTrue(try store.snapshot().activityEvents.isEmpty)
        XCTAssertTrue(try store.snapshot().growthEvents.isEmpty)
    }

    func testHealthWorkoutDeduplicatesAndSharesDailyBondCapWithManualEntry() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = try XCTUnwrap(TimeZone(secondsFromGMT: 0))
        let end = Date(timeIntervalSince1970: 1_800_000_000)
        let manualID = UUID()
        let manual = ActivityEvent(eventID: manualID, petID: pet.petID,
                                   sourceType: .userReport, activityType: "walk",
                                   startedAt: end.addingTimeInterval(-1800), endedAt: end,
                                   dedupKey: "manual:\(manualID.uuidString)", consentVersion: 0)
        XCTAssertTrue(try store.recordManualAdventure(manual, calendar: calendar))

        let sampleID = UUID()
        let workout = ActivityEvent(eventID: sampleID, petID: pet.petID,
                                    sourceType: .verifiedActivity, activityType: "hike",
                                    startedAt: end.addingTimeInterval(-3600), endedAt: end,
                                    dedupKey: "healthkit:\(sampleID.uuidString)", consentVersion: 1)
        XCTAssertTrue(try store.recordHealthWorkout(workout, calendar: calendar, now: end))
        XCTAssertFalse(try store.recordHealthWorkout(workout, calendar: calendar, now: end))
        XCTAssertEqual(try store.snapshot().activityEvents.count, 2)
        XCTAssertEqual(try store.snapshot().growthEvents.count, 1)
    }

    func testHistoricalHealthImportDoesNotGrantRetroactiveGrowth() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        let sampleID = UUID()
        let end = Date(timeIntervalSince1970: 1_800_000_000)
        let workout = ActivityEvent(eventID: sampleID, petID: pet.petID,
                                    sourceType: .verifiedActivity, activityType: "run",
                                    startedAt: end.addingTimeInterval(-1800), endedAt: end,
                                    dedupKey: "healthkit:\(sampleID.uuidString)", consentVersion: 1)
        XCTAssertTrue(try store.recordHealthWorkout(workout,
                                                     now: end.addingTimeInterval(86_400)))
        XCTAssertEqual(try store.snapshot().activityEvents.count, 1)
        XCTAssertTrue(try store.snapshot().growthEvents.isEmpty)
    }

    func testFictionalMemoryRequiresActivityAndDeduplicatesBySource() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        let event = activity(petID: pet.petID)
        let memory = BasicMemory(memoryID: UUID(), petID: pet.petID,
                                 sourceType: .fictionalEvent,
                                 sourceRef: event.eventID.uuidString,
                                 content: "An imagined lantern", consentVersion: 0,
                                 createdAt: Date())
        XCTAssertThrowsError(try store.recordMemory(memory))
        XCTAssertTrue(try store.recordActivity(event))
        XCTAssertTrue(try store.recordMemory(memory))
        let duplicate = BasicMemory(memoryID: UUID(), petID: pet.petID,
                                    sourceType: .fictionalEvent,
                                    sourceRef: event.eventID.uuidString,
                                    content: "Different text", consentVersion: 0,
                                    createdAt: Date())
        XCTAssertFalse(try store.recordMemory(duplicate))
        let saved = try XCTUnwrap(LocalPetStore(directory: directory).snapshot().basicMemories.first)
        XCTAssertEqual(saved.memoryID, memory.memoryID)
        XCTAssertEqual(saved.sourceType, .fictionalEvent)
        XCTAssertEqual(saved.sourceRef, event.eventID.uuidString)
        XCTAssertEqual(saved.content, memory.content)
        XCTAssertEqual(try LocalPetStore(directory: directory).snapshot().basicMemories.count, 1)
    }

    func testDeletedMemoryDoesNotReturnFromRecoveryBackup() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        let event = activity(petID: pet.petID)
        XCTAssertTrue(try store.recordActivity(event))
        let memory = BasicMemory(memoryID: UUID(), petID: pet.petID,
                                 sourceType: .fictionalEvent,
                                 sourceRef: event.eventID.uuidString,
                                 content: "An imagined lantern", consentVersion: 0,
                                 createdAt: Date())
        XCTAssertTrue(try store.recordMemory(memory))
        XCTAssertTrue(try store.deleteMemory(id: memory.memoryID))
        XCTAssertFalse(try store.deleteMemory(id: memory.memoryID))
        XCTAssertTrue(try LocalPetStore(directory: directory).snapshot().basicMemories.isEmpty)

        try Data("broken".utf8).write(to: directory.appendingPathComponent("pet-snapshot.json"))
        let recovered = try LocalPetStore(directory: directory).snapshot()
        XCTAssertEqual(recovered.identity, pet)
        XCTAssertTrue(recovered.basicMemories.isEmpty)
    }

    func testEditedMemoryReplacesBackupAndExportKeepsSource() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        let event = activity(petID: pet.petID)
        XCTAssertTrue(try store.recordActivity(event))
        let memory = BasicMemory(memoryID: UUID(), petID: pet.petID,
                                 sourceType: .fictionalEvent,
                                 sourceRef: event.eventID.uuidString,
                                 content: "An imagined lantern", consentVersion: 0,
                                 createdAt: Date(timeIntervalSince1970: 1_800_000_000))
        XCTAssertTrue(try store.recordMemory(memory))
        XCTAssertNil(try store.snapshot().basicMemories.first?.editedAt)
        XCTAssertTrue(try store.updateMemory(id: memory.memoryID,
                                             content: "  A paper butterfly  "))
        XCTAssertFalse(try store.updateMemory(id: memory.memoryID,
                                              content: "A paper butterfly"))
        XCTAssertThrowsError(try store.updateMemory(id: memory.memoryID,
                                                     content: String(repeating: "x", count: 161)))
        XCTAssertThrowsError(try store.updateMemory(id: UUID(), content: "Other"))
        let exported = try store.exportMemories()
        XCTAssertTrue(exported.contains("A paper butterfly"))
        XCTAssertTrue(exported.contains("fictional_event"))
        XCTAssertTrue(exported.contains(event.eventID.uuidString))
        XCTAssertFalse(exported.contains("An imagined lantern"))
        try Data("broken".utf8).write(to: directory.appendingPathComponent("pet-snapshot.json"))
        let restored = try XCTUnwrap(LocalPetStore(directory: directory).snapshot().basicMemories.first)
        XCTAssertEqual(restored.memoryID, memory.memoryID)
        XCTAssertEqual(restored.content, "A paper butterfly")
        XCTAssertEqual(restored.sourceType, .fictionalEvent)
        XCTAssertNotNil(restored.editedAt)
    }

    func testHealthImportLinksMatchingManualActivityWithoutRewardingTwice() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        let end = Date(timeIntervalSince1970: 1_800_000_000)
        let manualID = UUID()
        let manual = ActivityEvent(eventID: manualID, petID: pet.petID,
                                   sourceType: .userReport, activityType: "walk",
                                   startedAt: end.addingTimeInterval(-1800), endedAt: end,
                                   dedupKey: "manual:\(manualID.uuidString)", consentVersion: 0)
        XCTAssertTrue(try store.recordManualAdventure(manual))
        let healthID = UUID()
        let health = ActivityEvent(eventID: healthID, petID: pet.petID,
                                   sourceType: .verifiedActivity, activityType: "walk",
                                   startedAt: end.addingTimeInterval(-1740),
                                   endedAt: end.addingTimeInterval(60),
                                   dedupKey: "healthkit:\(healthID.uuidString)", consentVersion: 1)
        XCTAssertTrue(try store.recordHealthWorkout(health, now: end.addingTimeInterval(60)))
        XCTAssertFalse(try store.recordHealthWorkout(health, now: end.addingTimeInterval(60)))

        let reloaded = try LocalPetStore(directory: directory).snapshot()
        XCTAssertEqual(reloaded.activityEvents.count, 2)
        XCTAssertEqual(reloaded.distinctActivities.map(\.eventID), [manualID])
        XCTAssertEqual(reloaded.activityEvents[1].linkedToEventID, manualID)
        XCTAssertEqual(reloaded.canonicalActivity(for: healthID)?.eventID, manualID)
        XCTAssertEqual(reloaded.growthEvents.count, 1)
        XCTAssertEqual(reloaded.growthEvents[0].sourceActivityID, manualID)
    }

    func testManualReportLinksExistingHealthWorkoutAcrossTimeZoneChange() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        let end = Date(timeIntervalSince1970: 1_800_000_000)
        var utc = Calendar(identifier: .gregorian)
        utc.timeZone = try XCTUnwrap(TimeZone(secondsFromGMT: 0))
        var shanghai = Calendar(identifier: .gregorian)
        shanghai.timeZone = try XCTUnwrap(TimeZone(secondsFromGMT: 8 * 3600))
        let healthID = UUID()
        let health = ActivityEvent(eventID: healthID, petID: pet.petID,
                                   sourceType: .verifiedActivity, activityType: "hike",
                                   startedAt: end.addingTimeInterval(-3600), endedAt: end,
                                   dedupKey: "healthkit:\(healthID.uuidString)", consentVersion: 1)
        XCTAssertTrue(try store.recordHealthWorkout(health, calendar: utc, now: end))
        let reportID = UUID()
        let report = ActivityEvent(eventID: reportID, petID: pet.petID,
                                   sourceType: .userReport, activityType: "hike",
                                   startedAt: end.addingTimeInterval(-3540),
                                   endedAt: end.addingTimeInterval(60),
                                   dedupKey: "manual:\(reportID.uuidString)", consentVersion: 0)
        XCTAssertTrue(try store.recordManualAdventure(report, calendar: shanghai))
        let snapshot = try store.snapshot()
        XCTAssertEqual(snapshot.activityEvents[1].linkedToEventID, healthID)
        XCTAssertEqual(snapshot.distinctActivities.count, 1)
        XCTAssertEqual(snapshot.growthEvents.count, 1)
    }

    func testSeparateActivityIntervalsStayDistinct() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        let end = Date(timeIntervalSince1970: 1_800_000_000)
        func report(startOffset: TimeInterval, endOffset: TimeInterval,
                    kind: String = "walk") -> ActivityEvent {
            let id = UUID()
            return ActivityEvent(eventID: id, petID: pet.petID,
                                 sourceType: .userReport, activityType: kind,
                                 startedAt: end.addingTimeInterval(startOffset),
                                 endedAt: end.addingTimeInterval(endOffset),
                                 dedupKey: "manual:\(id.uuidString)", consentVersion: 0)
        }
        XCTAssertTrue(try store.recordManualAdventure(report(startOffset: -3600, endOffset: -1800)))
        XCTAssertTrue(try store.recordManualAdventure(report(startOffset: -1800, endOffset: 0)))
        XCTAssertTrue(try store.recordManualAdventure(report(startOffset: -1800, endOffset: 0,
                                                              kind: "run")))
        XCTAssertEqual(try store.snapshot().distinctActivities.count, 3)
        XCTAssertEqual(try store.snapshot().growthEvents.count, 1)
    }

    func testLegacyActivityWithoutLinkFieldStillLoads() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        let id = UUID()
        let event = ActivityEvent(eventID: id, petID: pet.petID,
                                  sourceType: .userReport, activityType: "walk",
                                  startedAt: Date(timeIntervalSince1970: 0),
                                  endedAt: Date(timeIntervalSince1970: 1800),
                                  dedupKey: "manual:\(id.uuidString)", consentVersion: 0)
        XCTAssertTrue(try store.recordManualAdventure(event))
        let primary = directory.appendingPathComponent("pet-snapshot.json")
        var json = try XCTUnwrap(JSONSerialization.jsonObject(
            with: Data(contentsOf: primary)) as? [String: Any])
        var events = try XCTUnwrap(json["activity_events"] as? [[String: Any]])
        events[0].removeValue(forKey: "linked_to_event_id")
        events[0].removeValue(forKey: "accompanied_session_id")
        json["activity_events"] = events
        json.removeValue(forKey: "active_outing")
        try JSONSerialization.data(withJSONObject: json).write(to: primary, options: .atomic)

        let reloaded = try LocalPetStore(directory: directory).snapshot()
        XCTAssertEqual(reloaded.activityEvents.count, 1)
        XCTAssertNil(reloaded.activityEvents[0].linkedToEventID)
        XCTAssertNil(reloaded.activityEvents[0].accompaniedSessionID)
        XCTAssertNil(reloaded.activeOuting)
        XCTAssertEqual(reloaded.distinctActivities.map(\.eventID), [id])
    }

    func testCompanionOutingPersistsAcrossRestartAndFinishesExactlyOnce() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        let outing = try store.beginOuting(activityType: "hike", at: start)
        XCTAssertEqual(try store.beginOuting(activityType: "run", at: start), outing)
        let reopened = LocalPetStore(directory: directory)
        XCTAssertEqual(try reopened.snapshot().activeOuting, outing)
        XCTAssertThrowsError(try reopened.finishOuting(
            id: outing.sessionID, at: start.addingTimeInterval(14 * 60)
        )) { error in
            XCTAssertEqual(error as? LocalPetStoreError, .invalidOuting)
        }
        XCTAssertEqual(try reopened.snapshot().activeOuting, outing)
        XCTAssertTrue(try reopened.finishOuting(
            id: outing.sessionID, at: start.addingTimeInterval(30 * 60)
        ))
        let completed = try LocalPetStore(directory: directory).snapshot()
        XCTAssertNil(completed.activeOuting)
        XCTAssertEqual(completed.identity, pet)
        XCTAssertEqual(completed.distinctActivities.count, 1)
        XCTAssertEqual(completed.distinctAccompaniedActivities.count, 1)
        XCTAssertEqual(completed.activityEvents[0].sourceType, .userReport)
        XCTAssertEqual(completed.activityEvents[0].accompaniedSessionID, outing.sessionID)
        XCTAssertEqual(completed.growthEvents.count, 1)
        XCTAssertFalse(try reopened.finishOuting(
            id: outing.sessionID, at: start.addingTimeInterval(30 * 60)
        ))
    }

    func testImaginedEncountersPersistOnceAndRemainSeparateFromActivityFacts() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        _ = try store.createDemoIdentity()
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        let outing = try store.beginOuting(activityType: "walk", at: start)
        let first = OutingEncounter(id: "quiet_companion", elapsedSeconds: 300, beatIndex: 5)
        XCTAssertTrue(try store.recordOutingEncounter(
            id: outing.sessionID, encounter: first, at: start.addingTimeInterval(300)))
        XCTAssertFalse(try store.recordOutingEncounter(
            id: outing.sessionID, encounter: first, at: start.addingTimeInterval(301)))
        let reopened = LocalPetStore(directory: directory)
        XCTAssertEqual(try reopened.snapshot().activeOuting?.encounters, [first])
        XCTAssertThrowsError(try reopened.recordOutingEncounter(
            id: outing.sessionID,
            encounter: OutingEncounter(id: "leaf_rustle", elapsedSeconds: 780, beatIndex: 13),
            at: start.addingTimeInterval(700)))
        XCTAssertTrue(try reopened.finishOuting(
            id: outing.sessionID, at: start.addingTimeInterval(1800)))
        let completed = try reopened.snapshot()
        XCTAssertNil(completed.activeOuting)
        XCTAssertEqual(completed.activityEvents[0].fictionalEncounters, [first])
        XCTAssertEqual(completed.activityEvents[0].sourceType, .userReport)
        XCTAssertEqual(completed.growthEvents.count, 1)
    }

    func testLegacyOutingWithoutEncounterFieldStillLoads() throws {
        let legacy = """
        {"session_id":"11111111-1111-1111-1111-111111111111",
         "pet_id":"22222222-2222-2222-2222-222222222222",
         "activity_type":"walk","started_at":0}
        """
        let decoded = try JSONDecoder().decode(AccompaniedOuting.self, from: Data(legacy.utf8))
        XCTAssertTrue(decoded.encounters.isEmpty)
    }

    func testCanceledAndOverlongOutingsDoNotCreateActivityOrGrowth() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        _ = try store.createDemoIdentity()
        XCTAssertThrowsError(try store.beginOuting(activityType: "ski"))
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        let outing = try store.beginOuting(activityType: "walk", at: start)
        XCTAssertThrowsError(try store.finishOuting(
            id: outing.sessionID, at: start.addingTimeInterval(25 * 3600)
        ))
        XCTAssertTrue(try store.cancelOuting(id: outing.sessionID))
        XCTAssertFalse(try store.cancelOuting(id: outing.sessionID))
        let reloaded = try LocalPetStore(directory: directory).snapshot()
        XCTAssertNil(reloaded.activeOuting)
        XCTAssertTrue(reloaded.activityEvents.isEmpty)
        XCTAssertTrue(reloaded.growthEvents.isEmpty)
    }

    func testAccompaniedOutingLinksManualReportWithoutDoubleReward() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalPetStore(directory: directory)
        let pet = try store.createDemoIdentity()
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        let outing = try store.beginOuting(activityType: "walk", at: start)
        let encounter = OutingEncounter(id: "quiet_companion", elapsedSeconds: 300,
                                         beatIndex: 5)
        XCTAssertTrue(try store.recordOutingEncounter(
            id: outing.sessionID, encounter: encounter, at: start.addingTimeInterval(300)))
        let manualID = UUID()
        let manual = ActivityEvent(eventID: manualID, petID: pet.petID,
                                   sourceType: .userReport, activityType: "walk",
                                   startedAt: start.addingTimeInterval(30),
                                   endedAt: start.addingTimeInterval(1800),
                                   dedupKey: "manual:\(manualID.uuidString)", consentVersion: 0)
        XCTAssertTrue(try store.recordManualAdventure(manual))
        XCTAssertTrue(try store.finishOuting(
            id: outing.sessionID, at: start.addingTimeInterval(1830)
        ))
        let snapshot = try store.snapshot()
        XCTAssertEqual(snapshot.activityEvents.count, 2)
        XCTAssertEqual(snapshot.distinctActivities.count, 1)
        XCTAssertEqual(snapshot.distinctAccompaniedActivities.map(\.eventID), [manualID])
        XCTAssertEqual(snapshot.activityEvents[1].linkedToEventID, manualID)
        XCTAssertEqual(snapshot.activityEvents[1].accompaniedSessionID, outing.sessionID)
        XCTAssertEqual(snapshot.fictionalEncounters(for: manualID), [encounter])
        XCTAssertEqual(snapshot.growthEvents.count, 1)
        var forged = manual
        forged.accompaniedSessionID = UUID()
        XCTAssertThrowsError(try store.recordManualAdventure(forged))
    }
}

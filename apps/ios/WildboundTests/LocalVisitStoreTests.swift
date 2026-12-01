import Foundation
import XCTest
@testable import WildboundApp

@MainActor
final class LocalVisitStoreTests: XCTestCase {
    private func temporaryDirectory() -> URL {
        FileManager.default.temporaryDirectory
            .appendingPathComponent("WildboundVisitTests-\(UUID().uuidString)", isDirectory: true)
    }

    func testNewPetStartsCohortAndSameForegroundSessionIsIdempotent() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalVisitStore(directory: directory)
        let petID = UUID()
        let sessionID = UUID()
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        XCTAssertTrue(try store.record(petID: petID, sessionID: sessionID,
                                       at: start, isNewPet: true))
        XCTAssertFalse(try store.record(petID: petID, sessionID: sessionID,
                                        at: start.addingTimeInterval(30), isNewPet: false))
        XCTAssertTrue(try store.record(petID: petID, sessionID: UUID(),
                                       at: start.addingTimeInterval(7 * 24 * 60 * 60 + 12 * 3600),
                                       isNewPet: false))
        let history = try XCTUnwrap(LocalVisitStore(directory: directory).history())
        XCTAssertEqual(history.cohortStartedAt, start)
        XCTAssertEqual(history.visits.count, 2)
        XCTAssertNil(history.returned(in: 168 * 3600 ..< 192 * 3600,
                                      asOf: start.addingTimeInterval(180 * 3600)))
        let observedAt = start.addingTimeInterval(9 * 24 * 3600)
        XCTAssertEqual(history.returned(in: 168 * 3600 ..< 192 * 3600,
                                        asOf: observedAt), true)
        XCTAssertEqual(history.returned(in: 24 * 3600 ..< 48 * 3600,
                                        asOf: observedAt), false)
    }

    func testExistingDemoDoesNotInventFirstUseOrOverwriteOtherPet() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalVisitStore(directory: directory)
        let petID = UUID()
        XCTAssertTrue(try store.record(petID: petID, sessionID: UUID(),
                                       at: Date(timeIntervalSince1970: 1000), isNewPet: false))
        XCTAssertNil(try store.history()?.cohortStartedAt)
        XCTAssertNil(try store.history()?.returned(in: 0 ..< 3600, asOf: Date()))
        XCTAssertThrowsError(try store.record(petID: UUID(), sessionID: UUID(),
                                              at: Date(), isNewPet: true)) { error in
            XCTAssertEqual(error as? LocalVisitStoreError, .petMismatch)
        }
        XCTAssertEqual(try store.history()?.petID, petID)
    }

    func testRetentionDeleteAndCorruptionDoNotRewritePetData() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let petStore = LocalPetStore(directory: directory)
        let pet = try petStore.createDemoIdentity()
        let visitStore = LocalVisitStore(directory: directory)
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        XCTAssertTrue(try visitStore.record(petID: pet.petID, sessionID: UUID(),
                                            at: start, isNewPet: true))
        XCTAssertTrue(try visitStore.record(petID: pet.petID, sessionID: UUID(),
                                            at: start.addingTimeInterval(33 * 24 * 3600),
                                            isNewPet: false))
        XCTAssertEqual(try visitStore.history()?.visits.count, 1)
        XCTAssertEqual(try visitStore.history()?.cohortStartedAt, start)

        let historyFile = directory.appendingPathComponent("visit-history.json")
        try Data("invalid".utf8).write(to: historyFile)
        XCTAssertThrowsError(try visitStore.record(petID: pet.petID, sessionID: UUID(),
                                                   at: Date(), isNewPet: false)) { error in
            XCTAssertEqual(error as? LocalVisitStoreError, .corruptHistory)
        }
        XCTAssertEqual(try LocalPetStore(directory: directory).snapshot().identity, pet)
        try visitStore.deleteHistory()
        XCTAssertNil(try visitStore.history())
        XCTAssertEqual(try LocalPetStore(directory: directory).snapshot().identity, pet)
    }

    func testMaturedReturnWindowsSurviveVisitPruning() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalVisitStore(directory: directory)
        let petID = UUID()
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        try store.record(petID: petID, sessionID: UUID(), at: start, isNewPet: true)
        try store.record(petID: petID, sessionID: UUID(),
                         at: start.addingTimeInterval(25 * 3600), isNewPet: false)
        let late = start.addingTimeInterval(34 * 24 * 3600)
        try store.record(petID: petID, sessionID: UUID(), at: late, isNewPet: false)

        let history = try XCTUnwrap(LocalVisitStore(directory: directory).history())
        XCTAssertEqual(history.visits.count, 1)
        XCTAssertEqual(history.d1ReturnedSnapshot, true)
        XCTAssertEqual(history.d7ReturnedSnapshot, false)
        XCTAssertEqual(history.d30ReturnedSnapshot, false)
        let summary = history.pilotSummary(asOf: late)
        XCTAssertEqual(summary.d1Returned, true)
        XCTAssertEqual(summary.d7Returned, false)
        XCTAssertEqual(summary.d30Returned, false)
        XCTAssertEqual(summary.retainedVisitCount, 1)
    }

    func testLegacyPrunedWindowIsUnknownRatherThanFalse() throws {
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        let history = LocalVisitHistory(
            version: 1, petID: UUID(), cohortStartedAt: start,
            visits: [.init(sessionID: UUID(),
                           enteredAt: start.addingTimeInterval(33 * 24 * 3600))])
        let summary = history.pilotSummary(asOf: start.addingTimeInterval(34 * 24 * 3600))
        XCTAssertNil(summary.d1Returned)
        XCTAssertNil(summary.d7Returned)
        XCTAssertNil(summary.d30Returned)
    }

    func testPilotSummaryUsesMatureWindowsAndSharesNoRawVisitIDs() throws {
        let petID = UUID()
        let sessionID = UUID()
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        let history = LocalVisitHistory(
            version: 1, petID: petID, cohortStartedAt: start,
            visits: [
                .init(sessionID: sessionID, enteredAt: start),
                .init(sessionID: UUID(), enteredAt: start.addingTimeInterval(25 * 3600)),
                .init(sessionID: UUID(), enteredAt: start.addingTimeInterval(170 * 3600)),
            ])
        let early = history.pilotSummary(asOf: start.addingTimeInterval(180 * 3600))
        XCTAssertEqual(early.d1Returned, true)
        XCTAssertNil(early.d7Returned)
        XCTAssertNil(early.d30Returned)

        let mature = history.pilotSummary(asOf: start.addingTimeInterval(32 * 24 * 3600))
        XCTAssertEqual(mature.d7Returned, true)
        XCTAssertEqual(mature.d30Returned, false)
        XCTAssertEqual(mature.retainedVisitCount, 3)
        XCTAssertEqual(mature.manualVoiceStops, 0)
        XCTAssertEqual(mature.schemaVersion, 2)
        XCTAssertEqual(mature.experimentAlias, early.experimentAlias)
        let json = try mature.json()
        XCTAssertFalse(json.contains(petID.uuidString))
        XCTAssertFalse(json.contains(sessionID.uuidString))
        XCTAssertFalse(json.contains("entered_at"))
        XCTAssertFalse(json.contains("memory"))
        XCTAssertTrue(json.contains("\"d7_returned\" : true"))

        let legacy = LocalVisitHistory(version: 1, petID: petID,
                                       cohortStartedAt: nil, visits: history.visits)
        let unknown = legacy.pilotSummary(asOf: start.addingTimeInterval(32 * 24 * 3600))
        XCTAssertNil(unknown.cohortUTCDate)
        XCTAssertNil(unknown.d1Returned)
        XCTAssertNil(unknown.d7Returned)
    }

    func testManualVoiceStopsStayLocalRespectDeletionAndMigrateOldHistory() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalVisitStore(directory: directory)
        let petID = UUID()
        XCTAssertFalse(try store.recordManualVoiceStop(petID: petID))
        XCTAssertNil(try store.history())

        try store.record(petID: petID, sessionID: UUID(),
                         at: Date(timeIntervalSince1970: 1_800_000_000), isNewPet: true)
        let file = directory.appendingPathComponent("visit-history.json")
        var json = try XCTUnwrap(JSONSerialization.jsonObject(
            with: Data(contentsOf: file)) as? [String: Any])
        XCTAssertNil(json["manual_voice_stops"])
        XCTAssertTrue(try store.recordManualVoiceStop(petID: petID))
        XCTAssertTrue(try store.recordManualVoiceStop(petID: petID))
        XCTAssertEqual(try store.history()?.manualVoiceStops, 2)
        XCTAssertEqual(try store.history()?.pilotSummary(asOf: Date()).manualVoiceStops, 2)
        XCTAssertThrowsError(try store.recordManualVoiceStop(petID: UUID())) { error in
            XCTAssertEqual(error as? LocalVisitStoreError, .petMismatch)
        }
        let summary = try XCTUnwrap(store.history()?.pilotSummary(asOf: Date()).json())
        XCTAssertTrue(summary.contains("\"manual_voice_stops\" : 2"))
        XCTAssertFalse(summary.contains(petID.uuidString))

        json = try XCTUnwrap(JSONSerialization.jsonObject(
            with: Data(contentsOf: file)) as? [String: Any])
        json["manual_voice_stops"] = -1
        try JSONSerialization.data(withJSONObject: json).write(to: file)
        XCTAssertThrowsError(try store.history()) { error in
            XCTAssertEqual(error as? LocalVisitStoreError, .corruptHistory)
        }
        try store.deleteHistory()
        XCTAssertFalse(try store.recordManualVoiceStop(petID: petID))
    }

    func testMemoryFeedbackRequiresDisplayedReferenceAndStaysTextFree() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalVisitStore(directory: directory)
        let petID = UUID()
        let eventID = UUID()
        let memoryID = UUID()
        let exposureID = UUID()
        let start = Date(timeIntervalSince1970: 1_800_000_000)

        XCTAssertFalse(try store.recordMemoryReference(
            petID: petID, eventID: eventID, memoryID: memoryID,
            exposureID: exposureID, at: start))
        XCTAssertFalse(try store.recordMemoryFeedback(
            petID: petID, exposureID: exposureID, reason: .wrongContent))
        try store.record(petID: petID, sessionID: UUID(), at: start, isNewPet: true)
        XCTAssertFalse(try store.recordMemoryFeedback(
            petID: petID, exposureID: exposureID, reason: .wrongContent))
        XCTAssertTrue(try store.recordMemoryReference(
            petID: petID, eventID: eventID, memoryID: memoryID,
            exposureID: exposureID, at: start))
        XCTAssertFalse(try store.recordMemoryReference(
            petID: petID, eventID: eventID, memoryID: memoryID,
            exposureID: exposureID, at: start))
        XCTAssertThrowsError(try store.recordMemoryReference(
            petID: petID, eventID: eventID, memoryID: UUID(),
            exposureID: exposureID, at: start)) { error in
            XCTAssertEqual(error as? LocalVisitStoreError, .corruptHistory)
        }
        XCTAssertTrue(try store.recordMemoryFeedback(
            petID: petID, exposureID: exposureID, reason: .wrongContent))
        XCTAssertFalse(try store.recordMemoryFeedback(
            petID: petID, exposureID: exposureID, reason: .wrongContent))
        XCTAssertTrue(try store.recordMemoryFeedback(
            petID: petID, exposureID: exposureID, reason: .wrongSource))
        XCTAssertEqual(try store.history()?.memoryReferences?.first?.feedback, .wrongSource)
        XCTAssertThrowsError(try store.recordMemoryFeedback(
            petID: UUID(), exposureID: exposureID, reason: .wrongContent)) { error in
            XCTAssertEqual(error as? LocalVisitStoreError, .petMismatch)
        }

        let raw = try String(contentsOf: directory.appendingPathComponent("visit-history.json"),
                             encoding: .utf8)
        XCTAssertTrue(raw.contains("wrong_source"))
        XCTAssertFalse(raw.contains("memory_content"))
        let export = try XCTUnwrap(store.history()?.pilotSummary(asOf: start).json())
        XCTAssertFalse(export.contains(memoryID.uuidString))
        XCTAssertFalse(export.contains(exposureID.uuidString))
        XCTAssertFalse(export.contains("wrong_source"))
        try store.deleteHistory()
        XCTAssertNil(try store.history())
    }

    func testMemoryReferenceFeedbackPrunesOldExposures() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalVisitStore(directory: directory)
        let petID = UUID()
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        try store.record(petID: petID, sessionID: UUID(), at: start, isNewPet: true)
        let oldExposure = UUID()
        try store.recordMemoryReference(petID: petID, eventID: UUID(), memoryID: UUID(),
                                        exposureID: oldExposure, at: start)
        let recentExposure = UUID()
        try store.recordMemoryReference(
            petID: petID, eventID: UUID(), memoryID: UUID(), exposureID: recentExposure,
            at: start.addingTimeInterval(33 * 24 * 3600))
        XCTAssertEqual(try store.history()?.memoryReferences?.map(\.exposureID),
                       [recentExposure])
        XCTAssertFalse(try store.recordMemoryFeedback(
            petID: petID, exposureID: oldExposure, reason: .wrongContent))
    }

    func testCompanionRequestTimingsStayLocalValidateAndPrune() throws {
        let directory = temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = LocalVisitStore(directory: directory)
        let petID = UUID()
        let oldID = UUID()
        let recentID = UUID()
        let start = Date(timeIntervalSince1970: 1_800_000_000.25)
        XCTAssertFalse(try store.recordCompanionRequest(
            petID: petID, requestID: oldID, startedAt: start,
            readyAfterMs: 450, outcome: .model, asOf: start))
        XCTAssertNil(try store.history())

        try store.record(petID: petID, sessionID: UUID(), at: start, isNewPet: true)
        XCTAssertTrue(try store.recordCompanionRequest(
            petID: petID, requestID: oldID, startedAt: start,
            readyAfterMs: 450, outcome: .model, asOf: start))
        XCTAssertFalse(try store.recordCompanionRequest(
            petID: petID, requestID: oldID, startedAt: start,
            readyAfterMs: 450, outcome: .model, asOf: start))
        XCTAssertThrowsError(try store.recordCompanionRequest(
            petID: petID, requestID: oldID, startedAt: start,
            readyAfterMs: 450, outcome: .ruleFallback, asOf: start)) { error in
            XCTAssertEqual(error as? LocalVisitStoreError, .corruptHistory)
        }
        XCTAssertThrowsError(try store.recordCompanionRequest(
            petID: UUID(), requestID: UUID(), startedAt: start,
            readyAfterMs: 10, outcome: .silent, asOf: start)) { error in
            XCTAssertEqual(error as? LocalVisitStoreError, .petMismatch)
        }
        XCTAssertThrowsError(try store.recordCompanionRequest(
            petID: petID, requestID: UUID(), startedAt: start,
            readyAfterMs: -1, outcome: .unavailable, asOf: start)) { error in
            XCTAssertEqual(error as? LocalVisitStoreError, .corruptHistory)
        }

        let later = start.addingTimeInterval(33 * 24 * 3600)
        XCTAssertTrue(try store.recordCompanionRequest(
            petID: petID, requestID: recentID, startedAt: later,
            readyAfterMs: 1234, outcome: .ruleFallback, asOf: later))
        XCTAssertEqual(try store.history()?.companionRequests?.map(\.requestID), [recentID])
        let raw = try String(contentsOf: directory.appendingPathComponent("visit-history.json"),
                             encoding: .utf8)
        XCTAssertTrue(raw.contains("\"ready_after_ms\" : 1234"))
        XCTAssertTrue(raw.contains("rule_fallback"))
        let export = try XCTUnwrap(store.history()?.pilotSummary(asOf: later).json())
        XCTAssertFalse(export.contains(recentID.uuidString))
        XCTAssertFalse(export.contains("1234"))
        XCTAssertFalse(export.contains("companion_requests"))
        try store.deleteHistory()
        XCTAssertNil(try store.history())
    }
}

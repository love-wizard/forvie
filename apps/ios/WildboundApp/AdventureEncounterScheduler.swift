import CryptoKit
import Foundation

struct OutingEncounter: Codable, Equatable {
    let id: String
    let elapsedSeconds: Int
    let beatIndex: Int

    enum CodingKeys: String, CodingKey {
        case id
        case elapsedSeconds = "elapsed_seconds"
        case beatIndex = "beat_index"
    }
}

struct AdventureEncounterEvent: Codable, Equatable {
    let id: String
    let weight: Int
    let activities: [String]
    let motion: String
    let minElapsed: Int
    let cooldown: Int
    let lineZh: String
    let lineEn: String
    let fictionZh: String
    let fictionEn: String

    enum CodingKeys: String, CodingKey {
        case id, weight, activities, motion, cooldown
        case minElapsed = "min_elapsed"
        case lineZh = "line_zh"
        case lineEn = "line_en"
        case fictionZh = "fiction_zh"
        case fictionEn = "fiction_en"
    }

    func line(for locale: Locale) -> String {
        locale.language.languageCode?.identifier == "zh" ? lineZh : lineEn
    }

    func fiction(for locale: Locale) -> String {
        locale.language.languageCode?.identifier == "zh" ? fictionZh : fictionEn
    }
}

struct AdventureEncounterCatalog: Codable {
    struct Rules: Codable {
        let firstEventAfter: Int
        let minInterval: Int
        let maxEventsPerHour: Int
        let globalCooldown: Int
        let quietWhileRunning: Bool
        let noRepeatWithin: Int

        enum CodingKeys: String, CodingKey {
            case firstEventAfter = "first_event_after"
            case minInterval = "min_interval"
            case maxEventsPerHour = "max_events_per_hour"
            case globalCooldown = "global_cooldown"
            case quietWhileRunning = "quiet_while_running"
            case noRepeatWithin = "no_repeat_within"
        }
    }

    let version: String
    let scheduler: Rules
    let events: [AdventureEncounterEvent]
}

struct AdventureEncounterScheduler {
    let catalog: AdventureEncounterCatalog

    static func bundled() throws -> Self {
        guard let url = Bundle.main.url(forResource: "AdventureBehavior", withExtension: "json") else {
            throw CocoaError(.fileNoSuchFile)
        }
        return Self(catalog: try JSONDecoder().decode(AdventureEncounterCatalog.self,
                                                       from: Data(contentsOf: url)))
    }

    func event(id: String) -> AdventureEncounterEvent? {
        catalog.events.first { $0.id == id }
    }

    /// Matches script/adventure-event-scheduler.py. Evaluate only in the foreground;
    /// callers persist the choice before displaying it, so relaunch cannot replay it.
    func choose(sessionID: UUID, petID: UUID, activity: String, elapsed: Int,
                beatIndex: Int, history: [OutingEncounter], phase: String = "moving",
                foreground: Bool = true, safeToInterrupt: Bool = true) -> AdventureEncounterEvent? {
        let rules = catalog.scheduler
        guard ["moving", "paused"].contains(phase), foreground, safeToInterrupt,
              ["walk", "run", "hike"].contains(activity),
              elapsed >= rules.firstEventAfter, beatIndex >= 0,
              history.allSatisfy({ $0.elapsedSeconds <= elapsed }) else { return nil }
        if activity == "run" && phase == "moving" && rules.quietWhileRunning { return nil }
        if let last = history.last,
           elapsed - last.elapsedSeconds < max(rules.minInterval, rules.globalCooldown) {
            return nil
        }
        if history.filter({ elapsed - $0.elapsedSeconds < 3600 }).count >= rules.maxEventsPerHour {
            return nil
        }
        let recent = Set(history.suffix(rules.noRepeatWithin).map(\.id))
        let candidates = catalog.events.filter { event in
            guard event.activities.contains(activity), elapsed >= event.minElapsed,
                  !recent.contains(event.id) else { return false }
            if let previous = history.last(where: { $0.id == event.id }),
               elapsed - previous.elapsedSeconds < event.cooldown { return false }
            return true
        }
        let totalWeight = candidates.reduce(0) { $0 + $1.weight }
        guard totalWeight > 0 else { return nil }
        let seed = [sessionID.uuidString.lowercased(), petID.uuidString.lowercased(),
                    catalog.version, String(beatIndex)].joined(separator: "|")
        let hash = SHA256.hash(data: Data(seed.utf8))
        let firstEight = hash.prefix(8).reduce(UInt64(0)) { ($0 << 8) | UInt64($1) }
        var draw = Int(firstEight % UInt64(totalWeight))
        for event in candidates {
            draw -= event.weight
            if draw < 0 { return event }
        }
        return nil
    }
}

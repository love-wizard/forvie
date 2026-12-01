import Foundation

/// Rule-written B0 recap. The activity fact and imagined scene are never merged.
struct AdventureStory {
    let fact: String
    let fiction: String
    let spokenLine: String
    let clue: String
    let continuity: String?

    static func make(for event: ActivityEvent) -> AdventureStory {
        let minutes = Int(event.endedAt.timeIntervalSince(event.startedAt) / 60)
        let kind: String
        switch event.activityType {
        case "run": kind = "run"
        case "hike": kind = "hike"
        default: kind = "walk"
        }
        let source = event.sourceType == .verifiedActivity
            ? "An Apple Health workout records a \(minutes)-minute \(kind)."
            : "You reported a \(minutes)-minute \(kind)."

        // UUID bytes are stable across launches; Swift's randomized Hashable is not.
        let variant = event.eventID.uuidString.utf8.reduce(0) { $0 + Int($1) } % 2
        let scene: String
        let spokenLine: String
        let clue: String
        switch (kind, variant) {
        case ("run", 0):
            scene = "In an imagined forest, your companion raced a trail of floating sparks."
            spokenLine = "Imagine this with me. I raced floating sparks in our story forest."
            clue = "floating sparks"
        case ("run", _):
            scene = "In an imagined forest, your companion found a ribbon of starlight."
            spokenLine = "Imagine this with me. I found a ribbon of starlight in our story forest."
            clue = "a ribbon of starlight"
        case ("hike", 0):
            scene = "In an imagined forest, your companion discovered a tiny lantern beneath a leaf."
            spokenLine = "Imagine this with me. I found a tiny lantern beneath a leaf in our story forest."
            clue = "a tiny lantern"
        case ("hike", _):
            scene = "In an imagined forest, your companion followed a trail of silver moss."
            spokenLine = "Imagine this with me. I followed silver moss through our story forest."
            clue = "silver moss"
        case (_, 0):
            scene = "In an imagined forest, your companion met a paper butterfly."
            spokenLine = "Imagine this with me. I met a paper butterfly in our story forest."
            clue = "a paper butterfly"
        default:
            scene = "In an imagined forest, your companion found a glowing acorn."
            spokenLine = "Imagine this with me. I found a glowing acorn in our story forest."
            clue = "a glowing acorn"
        }
        return AdventureStory(fact: source, fiction: scene, spokenLine: spokenLine,
                              clue: clue, continuity: nil)
    }

    /// A saved fictional scene may be referenced only after a later, distinct activity.
    static func make(for event: ActivityEvent, activities: [ActivityEvent],
                     memories: [BasicMemory]) -> AdventureStory {
        let current = make(for: event)
        let currentCanonicalID = event.linkedToEventID ?? event.eventID
        let prior = memories.compactMap { memory -> (ActivityEvent, AdventureStory)? in
            guard memory.petID == event.petID,
                  memory.sourceType == .fictionalEvent,
                  memory.createdAt < event.startedAt,
                  let sourceID = UUID(uuidString: memory.sourceRef),
                  let source = activities.first(where: { $0.eventID == sourceID }),
                  source.petID == event.petID,
                  source.endedAt < event.startedAt,
                  (source.linkedToEventID ?? source.eventID) != currentCanonicalID else {
                return nil
            }
            let savedStory = make(for: source)
            // A modified or unrecognized memory must not be turned into a claimed clue.
            guard memory.content == savedStory.fiction else { return nil }
            return (source, savedStory)
        }.max { $0.0.endedAt < $1.0.endedAt }
        guard let previous = prior?.1 else { return current }
        return AdventureStory(
            fact: current.fact, fiction: current.fiction,
            spokenLine: "Imagine this with me. I remember \(previous.clue) from our last story forest.",
            clue: current.clue,
            continuity: "From our last imagined forest story, I still remember \(previous.clue)."
        )
    }
}

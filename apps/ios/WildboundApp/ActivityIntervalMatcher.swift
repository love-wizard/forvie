import Foundation

/// Conservative B0 grouping. Different sources remain in the ledger with their own IDs.
enum ActivityIntervalMatcher {
    static func isSameActivity(_ left: ActivityEvent, _ right: ActivityEvent) -> Bool {
        guard left.petID == right.petID,
              left.activityType == right.activityType,
              left.eventID != right.eventID else { return false }

        let leftDuration = left.endedAt.timeIntervalSince(left.startedAt)
        let rightDuration = right.endedAt.timeIntervalSince(right.startedAt)
        guard leftDuration >= 15 * 60, rightDuration >= 15 * 60,
              abs(left.startedAt.timeIntervalSince(right.startedAt)) <= 10 * 60,
              abs(left.endedAt.timeIntervalSince(right.endedAt)) <= 10 * 60 else {
            return false
        }

        let overlap = min(left.endedAt, right.endedAt)
            .timeIntervalSince(max(left.startedAt, right.startedAt))
        return overlap >= 0.8 * min(leftDuration, rightDuration)
    }
}

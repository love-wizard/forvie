import Foundation
import HealthKit

struct WorkoutSummary: Equatable {
    let sampleID: UUID
    let activityType: String
    let startedAt: Date
    let endedAt: Date
}

enum WorkoutNormalizer {
    static func event(from workout: WorkoutSummary, petID: UUID) -> ActivityEvent? {
        guard ["walk", "run", "hike"].contains(workout.activityType),
              workout.endedAt.timeIntervalSince(workout.startedAt) >= 15 * 60 else {
            return nil
        }
        return ActivityEvent(
            eventID: workout.sampleID, petID: petID,
            sourceType: .verifiedActivity, activityType: workout.activityType,
            startedAt: workout.startedAt, endedAt: workout.endedAt,
            dedupKey: "healthkit:\(workout.sampleID.uuidString)", consentVersion: 1
        )
    }
}

enum HealthWorkoutError: Error {
    case unavailable
}

/// Read-only HealthKit adapter. No raw workout or location is sent to a server.
final class HealthWorkoutSource {
    private let store = HKHealthStore()

    func requestAndFetchRecentWorkouts(now: Date = Date()) async throws -> [WorkoutSummary] {
        guard HKHealthStore.isHealthDataAvailable() else { throw HealthWorkoutError.unavailable }
        try await store.requestAuthorization(
            toShare: Set<HKSampleType>(),
            read: Set<HKObjectType>([HKObjectType.workoutType()])
        )
        let since = Calendar.current.date(byAdding: .day, value: -30, to: now) ?? now
        let predicate = HKQuery.predicateForSamples(withStart: since, end: now,
                                                     options: [.strictStartDate])
        let samples: [HKSample] = try await withCheckedThrowingContinuation { continuation in
            let query = HKSampleQuery(sampleType: HKObjectType.workoutType(),
                                      predicate: predicate,
                                      limit: HKObjectQueryNoLimit,
                                      sortDescriptors: nil) { _, samples, error in
                if let error {
                    continuation.resume(throwing: error)
                } else {
                    continuation.resume(returning: samples ?? [])
                }
            }
            store.execute(query)
        }
        return samples.compactMap { sample in
            guard let workout = sample as? HKWorkout else { return nil }
            let type: String
            switch workout.workoutActivityType {
            case .walking: type = "walk"
            case .running: type = "run"
            case .hiking: type = "hike"
            default: return nil
            }
            return WorkoutSummary(sampleID: workout.uuid, activityType: type,
                                  startedAt: workout.startDate, endedAt: workout.endDate)
        }
    }
}

import Foundation
import WidgetKit

/// Publishes after the private pet snapshot commits; widget failure never rolls back pet data.
@MainActor
final class WidgetSnapshotPublisher {
    private let store: WidgetSnapshotStore?
    private let now: () -> Date
    private let reload: () -> Void

    init(store: WidgetSnapshotStore? = WidgetSnapshotStore.shared(),
         now: @escaping () -> Date = Date.init,
         reload: @escaping () -> Void = {
             WidgetCenter.shared.reloadTimelines(ofKind: WidgetSnapshot.widgetKind)
         }) {
        self.store = store
        self.now = now
        self.reload = reload
    }

    func publishIfChanged(_ pet: PetSnapshot) {
        guard let identity = pet.identity, let store else { return }
        let latestActivity = pet.activityEvents.max(by: { $0.endedAt < $1.endedAt })
        let recent = latestActivity.map {
            now().timeIntervalSince($0.endedAt) < 24 * 60 * 60 && $0.endedAt <= now()
        } ?? false
        let next = WidgetSnapshot(
            petID: identity.petID,
            assetVersion: identity.assetVersion,
            poseID: recent ? "curious" : "resting",
            stateVersion: 1 + pet.activityEvents.count + pet.growthEvents.count,
            snapshotTime: now()
        )
        if let existing = store.read(),
           existing.petID == next.petID,
           existing.assetVersion == next.assetVersion,
           existing.poseID == next.poseID,
           existing.stateVersion == next.stateVersion,
           !existing.isStale(at: next.snapshotTime) { return }
        do {
            try store.write(next)
            reload()
        } catch {
            // The main pet snapshot is authoritative and already persisted.
        }
    }

    func clear() throws {
        guard let store else { return }
        if try store.delete() { reload() }
    }
}

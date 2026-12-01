import Foundation

/// The only data the widget can read. No activity, memory, health or location payload crosses over.
struct WidgetSnapshot: Codable, Equatable {
    static let appGroupID = "group.com.wildbound.lifelab"
    static let widgetKind = "com.wildbound.lifelab.companion"
    static let forestSpiritAssetVersion = "forest-spirit-mobile-nearest-color-v2"
    static let openURL = URL(string: "wildbound://companion")!
    static let fileName = "companion-widget.json"

    let petID: UUID
    let assetVersion: String
    let poseID: String
    let stateVersion: Int
    let snapshotTime: Date

    enum CodingKeys: String, CodingKey {
        case petID = "pet_id"
        case assetVersion = "asset_version"
        case poseID = "pose_id"
        case stateVersion = "state_version"
        case snapshotTime = "snapshot_time"
    }

    var isValid: Bool {
        stateVersion > 0 && !assetVersion.isEmpty &&
        ["resting", "curious"].contains(poseID)
    }

    var usesForestSpiritIllustration: Bool {
        assetVersion == Self.forestSpiritAssetVersion
    }

    func isStale(at now: Date = Date()) -> Bool {
        snapshotTime > now.addingTimeInterval(5 * 60) ||
        now.timeIntervalSince(snapshotTime) >= 24 * 60 * 60
    }
}

struct WidgetSnapshotStore {
    let directory: URL

    static func shared(fileManager: FileManager = .default) -> WidgetSnapshotStore? {
        guard let directory = fileManager.containerURL(
            forSecurityApplicationGroupIdentifier: WidgetSnapshot.appGroupID
        ) else { return nil }
        return WidgetSnapshotStore(directory: directory)
    }

    func read() -> WidgetSnapshot? {
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        guard let data = try? Data(contentsOf: fileURL),
              let snapshot = try? decoder.decode(WidgetSnapshot.self, from: data),
              snapshot.isValid else { return nil }
        return snapshot
    }

    func write(_ snapshot: WidgetSnapshot) throws {
        guard snapshot.isValid else { throw WidgetSnapshotError.invalidSnapshot }
        try FileManager.default.createDirectory(at: directory,
                                                withIntermediateDirectories: true)
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        encoder.outputFormatting = [.sortedKeys]
        try encoder.encode(snapshot).write(to: fileURL, options: .atomic)
    }

    @discardableResult
    func delete() throws -> Bool {
        guard FileManager.default.fileExists(atPath: fileURL.path) else { return false }
        try FileManager.default.removeItem(at: fileURL)
        return true
    }

    private var fileURL: URL { directory.appendingPathComponent(WidgetSnapshot.fileName) }
}

enum WidgetSnapshotError: Error {
    case invalidSnapshot
}

import Foundation

enum AppCapabilities {
    /// The limited playtest build is signed without HealthKit. The full app
    /// keeps its explicit import action once the capability profile is ready.
    static func healthImportAvailable(info: [String: Any] = Bundle.main.infoDictionary ?? [:])
        -> Bool {
        (info["WildboundHealthImportEnabled"] as? Bool) ?? true
    }
}

import AVFoundation
import Combine
import Foundation
import UIKit

@MainActor
protocol PetVoicePlaying: AnyObject {
    var isSpeaking: Bool { get }
    func play(_ line: String)
    func stop()
}

/// Explicit, short system-voice playback for an on-screen fictional line.
@MainActor
final class PetVoicePlayer: NSObject, ObservableObject, AVSpeechSynthesizerDelegate,
                            PetVoicePlaying {
    @Published private(set) var isSpeaking = false
    private let synthesizer = AVSpeechSynthesizer()
    private var activeUtterance: AVSpeechUtterance?
    private var observers: [NSObjectProtocol] = []

    override init() {
        super.init()
        synthesizer.delegate = self
        synthesizer.usesApplicationAudioSession = true
        observers.append(NotificationCenter.default.addObserver(
            forName: AVAudioSession.interruptionNotification, object: nil, queue: .main
        ) { [weak self] notification in
            guard let rawType = notification.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt,
                  AVAudioSession.InterruptionType(rawValue: rawType) == .began else { return }
            Task { @MainActor [weak self] in self?.stop() }
        })
        observers.append(NotificationCenter.default.addObserver(
            forName: UIApplication.didEnterBackgroundNotification, object: nil, queue: .main
        ) { [weak self] _ in
            Task { @MainActor [weak self] in self?.stop() }
        })
    }

    deinit {
        for observer in observers { NotificationCenter.default.removeObserver(observer) }
    }

    func play(_ line: String) {
        guard !line.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return }
        stop()
        let utterance = AVSpeechUtterance(string: line)
        utterance.voice = AVSpeechSynthesisVoice(language: Self.speechLanguage(
            for: line, preferredLanguage: Locale.preferredLanguages.first ?? "en"))
        utterance.rate = AVSpeechUtteranceDefaultSpeechRate * 0.90
        utterance.pitchMultiplier = 1.08
        utterance.volume = 0.82
        activeUtterance = utterance
        isSpeaking = true
        synthesizer.speak(utterance)
    }

    static func speechLanguage(for line: String, preferredLanguage: String) -> String {
        let containsChinese = line.unicodeScalars.contains { scalar in
            (0x3400...0x9FFF).contains(Int(scalar.value))
        }
        guard containsChinese else { return "en-US" }
        let preferred = preferredLanguage.lowercased()
        return preferred.contains("hant") || preferred.contains("-tw") ||
            preferred.contains("-hk") ? "zh-TW" : "zh-CN"
    }

    func stop() {
        activeUtterance = nil
        isSpeaking = false
        _ = synthesizer.stopSpeaking(at: .immediate)
    }

    nonisolated func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer,
                                       didFinish utterance: AVSpeechUtterance) {
        finish(utterance)
    }

    nonisolated func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer,
                                       didCancel utterance: AVSpeechUtterance) {
        finish(utterance)
    }

    private nonisolated func finish(_ utterance: AVSpeechUtterance) {
        Task { @MainActor [weak self] in
            guard let self, self.activeUtterance === utterance else { return }
            self.activeUtterance = nil
            self.isSpeaking = false
        }
    }
}

struct PetTapVoicePrompt {
    private enum Language {
        case english, simplifiedChinese, traditionalChinese
    }
    private let language: Language
    private var nextIndex = 0
    private var lastStartedAt: Date?

    init(preferredLanguage: String = Locale.preferredLanguages.first ?? "en") {
        let preferred = preferredLanguage.lowercased()
        if preferred.hasPrefix("zh") {
            language = preferred.contains("hant") || preferred.contains("-tw") ||
                preferred.contains("-hk") ? .traditionalChinese : .simplifiedChinese
        } else {
            language = .english
        }
    }

    var captionHeading: String {
        switch language {
        case .english: return "IMAGINED COMPANION LINE"
        case .simplifiedChinese: return "想象中的伙伴台词"
        case .traditionalChinese: return "想像中的夥伴台詞"
        }
    }

    mutating func nextLine(for zone: PetTouchZone = .body, at time: Date) -> String? {
        if let lastStartedAt, time.timeIntervalSince(lastStartedAt) < 4 { return nil }
        let line: String
        switch zone {
        case .head:
            switch language {
            case .english: line = "What is it?"
            case .simplifiedChinese: line = "怎么啦？"
            case .traditionalChinese: line = "怎麼啦？"
            }
        case .earTip:
            switch language {
            case .english: line = "I'm listening."
            case .simplifiedChinese: line = "我在听呢。"
            case .traditionalChinese: line = "我在聽呢。"
            }
        case .tailTip:
            switch language {
            case .english: line = "That tickles!"
            case .simplifiedChinese: line = "好痒呀！"
            case .traditionalChinese: line = "好癢呀！"
            }
        case .pawTip:
            switch language {
            case .english: line = "Here, take my paw."
            case .simplifiedChinese: line = "给你爪爪。"
            case .traditionalChinese: line = "給你爪爪。"
            }
        case .back:
            return nil // The authored purr supplies this reaction's sound.
        case .body:
            switch language {
            case .english:
                line = ["Hello, friend.", "I'm glad you're here.",
                        "Let's explore together."][nextIndex]
            case .simplifiedChinese:
                line = ["你好呀，朋友。", "见到你真开心。", "我们一起去探索吧。"][nextIndex]
            case .traditionalChinese:
                line = ["你好呀，朋友。", "見到你真開心。", "我們一起去探索吧。"][nextIndex]
            }
            nextIndex = (nextIndex + 1) % 3
        }
        lastStartedAt = time
        return line
    }
}

@MainActor
final class PetTapVoiceCoordinator: ObservableObject {
    @Published private(set) var caption: String?
    var captionHeading: String { prompt.captionHeading }
    private let player: any PetVoicePlaying
    private var prompt: PetTapVoicePrompt
    private var captionTask: Task<Void, Never>?

    init() {
        self.player = PetVoicePlayer()
        self.prompt = PetTapVoicePrompt()
    }

    init(player: any PetVoicePlaying, preferredLanguage: String = "en") {
        self.player = player
        self.prompt = PetTapVoicePrompt(preferredLanguage: preferredLanguage)
    }

    @discardableResult
    func handleTap(in zone: PetTouchZone = .body, soundEnabled: Bool,
                   at time: Date = Date()) -> Bool {
        if player.isSpeaking {
            stop()
            return true
        }
        guard soundEnabled, let line = prompt.nextLine(for: zone, at: time) else {
            return false
        }
        captionTask?.cancel()
        caption = line
        player.play(line)
        captionTask = Task { [weak self] in
            try? await Task.sleep(for: .seconds(4))
            guard !Task.isCancelled else { return }
            self?.caption = nil
        }
        return false
    }

    func stop() {
        captionTask?.cancel()
        captionTask = nil
        caption = nil
        player.stop()
    }
}

import AVFoundation
import CoreHaptics
import UIKit

enum PetHapticMoment {
    case pet
    case lift
    case land
    case poke
    case purr

    struct Cue {
        enum Kind { case transient, continuous }
        let kind: Kind
        let time: TimeInterval
        let duration: TimeInterval
        let intensity: Float
        let sharpness: Float
    }

    var cues: [Cue] {
        switch self {
        case .pet:
            return [Cue(kind: .transient, time: 0, duration: 0,
                        intensity: 0.20, sharpness: 0.12)]
        case .lift:
            return [Cue(kind: .continuous, time: 0, duration: 0.28,
                        intensity: 0.24, sharpness: 0.16),
                    Cue(kind: .transient, time: 0.18, duration: 0,
                        intensity: 0.36, sharpness: 0.24)]
        case .land:
            return [Cue(kind: .transient, time: 0, duration: 0,
                        intensity: 0.52, sharpness: 0.32),
                    Cue(kind: .transient, time: 0.09, duration: 0,
                        intensity: 0.22, sharpness: 0.10)]
        case .poke:
            return [Cue(kind: .transient, time: 0, duration: 0,
                        intensity: 0.17, sharpness: 0.22)]
        case .purr:
            return [Cue(kind: .continuous, time: 0, duration: 0.62,
                        intensity: 0.13, sharpness: 0.04),
                    Cue(kind: .continuous, time: 0.70, duration: 0.58,
                        intensity: 0.11, sharpness: 0.03)]
        }
    }
}

final class SensoryFeedback {
    static let shared = SensoryFeedback()

    var soundEnabled = true
    var hapticsEnabled = true

    private var lastPetFeedback: TimeInterval = 0
    private var player: AVAudioPlayer?
    private let audioQueue = DispatchQueue(label: "com.wildbound.pet-audio", qos: .userInitiated)
    private let hapticQueue = DispatchQueue(label: "com.wildbound.haptics", qos: .userInitiated)
    private var hapticEngine: CHHapticEngine?
    private let supportsCoreHaptics = CHHapticEngine.capabilitiesForHardware().supportsHaptics

    private init() {
        audioQueue.async {
            try? AVAudioSession.sharedInstance().setCategory(.ambient, options: [.mixWithOthers])
        }
        if supportsCoreHaptics {
            hapticQueue.async { [weak self] in self?.prepareEngine() }
        }
    }

    func pet() {
        let now = Date.timeIntervalSinceReferenceDate
        guard now - lastPetFeedback > 0.22 else { return }
        lastPetFeedback = now
        haptic(.pet, fallback: .soft)
    }

    func lift() {
        haptic(.lift, fallback: .light)
        play("lift")
    }

    func land() {
        haptic(.land, fallback: .medium)
        play("land")
    }

    func poke() {
        haptic(.poke, fallback: .soft)
        play("poke")
    }

    func purr() {
        haptic(.purr, fallback: .soft)
        play("purr")
    }

    private func haptic(_ moment: PetHapticMoment,
                        fallback: UIImpactFeedbackGenerator.FeedbackStyle) {
        guard hapticsEnabled else { return }
        guard supportsCoreHaptics else {
            UIImpactFeedbackGenerator(style: fallback).impactOccurred()
            return
        }
        hapticQueue.async { [weak self] in
            self?.emit(moment, fallback: fallback)
        }
    }

    private func prepareEngine() {
        guard hapticEngine == nil else { return }
        do {
            let engine = try CHHapticEngine()
            engine.isAutoShutdownEnabled = true
            engine.resetHandler = { [weak self] in
                self?.hapticQueue.async { [weak self] in
                    self?.hapticEngine = nil
                    self?.prepareEngine()
                }
            }
            hapticEngine = engine
            try engine.start()
        } catch {
            hapticEngine = nil
        }
    }

    private func emit(_ moment: PetHapticMoment,
                      fallback: UIImpactFeedbackGenerator.FeedbackStyle) {
        prepareEngine()
        do {
            guard let hapticEngine else { throw HapticUnavailable() }
            try hapticEngine.start()
            let events = moment.cues.map { cue in
                CHHapticEvent(
                    eventType: cue.kind == .transient ? .hapticTransient : .hapticContinuous,
                    parameters: [
                        CHHapticEventParameter(parameterID: .hapticIntensity, value: cue.intensity),
                        CHHapticEventParameter(parameterID: .hapticSharpness, value: cue.sharpness),
                    ],
                    relativeTime: cue.time,
                    duration: cue.duration
                )
            }
            let pattern = try CHHapticPattern(events: events, parameters: [])
            try hapticEngine.makePlayer(with: pattern).start(atTime: CHHapticTimeImmediate)
        } catch {
            DispatchQueue.main.async {
                UIImpactFeedbackGenerator(style: fallback).impactOccurred()
            }
        }
    }

    private struct HapticUnavailable: Error {}

    private func play(_ name: String) {
        guard soundEnabled, let url = Bundle.main.url(forResource: name, withExtension: "wav") else { return }
        audioQueue.async { [weak self] in
            guard let self else { return }
            do {
                let next = try AVAudioPlayer(contentsOf: url)
                next.volume = 0.22
                self.player?.stop()
                self.player = next
                next.play()
            } catch {
                // Sound is optional; audio startup must not delay a gesture.
            }
        }
    }
}

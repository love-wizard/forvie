import AVFoundation
import UIKit
import XCTest
@testable import WildboundApp

@MainActor
final class PetVoicePlayerTests: XCTestCase {
    private final class VoiceSpy: PetVoicePlaying {
        var isSpeaking = false
        var lines: [String] = []
        var stops = 0

        func play(_ line: String) {
            lines.append(line)
            isSpeaking = true
        }

        func stop() {
            stops += 1
            isSpeaking = false
        }
    }

    func testPetTapRespectsSoundStopAndCooldown() {
        let spy = VoiceSpy()
        let coordinator = PetTapVoiceCoordinator(player: spy)
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        XCTAssertFalse(coordinator.handleTap(soundEnabled: false, at: start))
        XCTAssertTrue(spy.lines.isEmpty)
        XCTAssertNil(coordinator.caption)
        XCTAssertFalse(coordinator.handleTap(soundEnabled: true, at: start))
        XCTAssertEqual(spy.lines, ["Hello, friend."])
        XCTAssertEqual(coordinator.caption, "Hello, friend.")
        XCTAssertTrue(coordinator.handleTap(soundEnabled: true,
                                            at: start.addingTimeInterval(1)))
        XCTAssertEqual(spy.stops, 1)
        XCTAssertNil(coordinator.caption)
        XCTAssertFalse(coordinator.handleTap(soundEnabled: true,
                                             at: start.addingTimeInterval(2)))
        XCTAssertEqual(spy.lines.count, 1)
        XCTAssertNil(coordinator.caption)
        coordinator.handleTap(soundEnabled: true, at: start.addingTimeInterval(4))
        XCTAssertEqual(spy.lines.last, "I'm glad you're here.")
        XCTAssertEqual(coordinator.caption, "I'm glad you're here.")
        coordinator.stop()
        XCTAssertEqual(spy.stops, 2)
        XCTAssertNil(coordinator.caption)
    }

    func testTapLinesRotateAndThrottleRapidPlayback() {
        var prompt = PetTapVoicePrompt(preferredLanguage: "en")
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        XCTAssertEqual(prompt.nextLine(at: start), "Hello, friend.")
        XCTAssertNil(prompt.nextLine(at: start.addingTimeInterval(1)))
        XCTAssertEqual(prompt.nextLine(at: start.addingTimeInterval(4)),
                       "I'm glad you're here.")
        XCTAssertEqual(prompt.nextLine(at: start.addingTimeInterval(8)),
                       "Let's explore together.")
        XCTAssertEqual(prompt.nextLine(at: start.addingTimeInterval(12)),
                       "Hello, friend.")
    }

    func testTouchZoneVoiceMatchesReactionAndSharesCooldown() {
        let spy = VoiceSpy()
        let coordinator = PetTapVoiceCoordinator(player: spy)
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        coordinator.handleTap(in: .earTip, soundEnabled: true, at: start)
        XCTAssertEqual(coordinator.caption, "I'm listening.")
        XCTAssertEqual(spy.lines, ["I'm listening."])
        spy.isSpeaking = false
        coordinator.handleTap(in: .tailTip, soundEnabled: true,
                              at: start.addingTimeInterval(1))
        XCTAssertEqual(spy.lines, ["I'm listening."])
        coordinator.handleTap(in: .tailTip, soundEnabled: true,
                              at: start.addingTimeInterval(4))
        XCTAssertEqual(coordinator.caption, "That tickles!")
        spy.isSpeaking = false
        coordinator.handleTap(in: .body, soundEnabled: true,
                              at: start.addingTimeInterval(8))
        XCTAssertEqual(coordinator.caption, "Hello, friend.")
    }

    func testBackPurrDoesNotPlayACompetingSpokenLine() {
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        var prompt = PetTapVoicePrompt(preferredLanguage: "en")
        XCTAssertNil(prompt.nextLine(for: .back, at: start))
        XCTAssertEqual(prompt.nextLine(for: .body, at: start), "Hello, friend.")
    }

    func testPawTouchHasItsOwnLine() {
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        var english = PetTapVoicePrompt(preferredLanguage: "en")
        XCTAssertEqual(english.nextLine(for: .pawTip, at: start), "Here, take my paw.")
        var simplified = PetTapVoicePrompt(preferredLanguage: "zh-Hans-CN")
        XCTAssertEqual(simplified.nextLine(for: .pawTip, at: start), "给你爪爪。")
        var traditional = PetTapVoicePrompt(preferredLanguage: "zh-Hant-TW")
        XCTAssertEqual(traditional.nextLine(for: .pawTip, at: start), "給你爪爪。")
    }

    func testChineseTapLinesUseMatchingCaptionAndSystemVoice() {
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        var simplified = PetTapVoicePrompt(preferredLanguage: "zh-Hans-CN")
        XCTAssertEqual(simplified.captionHeading, "想象中的伙伴台词")
        XCTAssertEqual(simplified.nextLine(at: start), "你好呀，朋友。")
        XCTAssertEqual(simplified.nextLine(for: .earTip,
                                           at: start.addingTimeInterval(4)), "我在听呢。")
        XCTAssertEqual(simplified.nextLine(for: .tailTip,
                                           at: start.addingTimeInterval(8)), "好痒呀！")
        XCTAssertEqual(simplified.nextLine(for: .head,
                                           at: start.addingTimeInterval(12)), "怎么啦？")
        XCTAssertEqual(PetVoicePlayer.speechLanguage(for: "你好呀，朋友。",
                                                     preferredLanguage: "zh-Hans-CN"), "zh-CN")

        var traditional = PetTapVoicePrompt(preferredLanguage: "zh-Hant-TW")
        XCTAssertEqual(traditional.captionHeading, "想像中的夥伴台詞")
        XCTAssertEqual(traditional.nextLine(at: start), "你好呀，朋友。")
        XCTAssertEqual(traditional.nextLine(at: start.addingTimeInterval(4)),
                       "見到你真開心。")
        XCTAssertEqual(PetVoicePlayer.speechLanguage(for: "見到你真開心。",
                                                     preferredLanguage: "zh-Hant-TW"), "zh-TW")
        XCTAssertEqual(PetVoicePlayer.speechLanguage(for: "Imagine this with me.",
                                                     preferredLanguage: "zh-Hant-TW"), "en-US")
    }

    func testChineseCoordinatorStillRespectsSoundAndManualStop() {
        let spy = VoiceSpy()
        let coordinator = PetTapVoiceCoordinator(player: spy,
                                                 preferredLanguage: "zh-Hans-CN")
        let start = Date(timeIntervalSince1970: 1_800_000_000)
        coordinator.handleTap(soundEnabled: false, at: start)
        XCTAssertTrue(spy.lines.isEmpty)
        coordinator.handleTap(soundEnabled: true, at: start)
        XCTAssertEqual(spy.lines, ["你好呀，朋友。"])
        XCTAssertEqual(coordinator.caption, "你好呀，朋友。")
        XCTAssertEqual(coordinator.captionHeading, "想象中的伙伴台词")
        coordinator.handleTap(soundEnabled: true, at: start.addingTimeInterval(1))
        XCTAssertNil(coordinator.caption)
        XCTAssertEqual(spy.stops, 1)
    }

    func testManualStopAndRapidReplayLeaveOnlyCurrentLineActive() {
        let player = PetVoicePlayer()
        player.play("First imagined line.")
        XCTAssertTrue(player.isSpeaking)
        player.play("Second imagined line.")
        XCTAssertTrue(player.isSpeaking)
        player.stop()
        XCTAssertFalse(player.isSpeaking)
        player.stop()
        XCTAssertFalse(player.isSpeaking)
        player.play("Third imagined line.")
        XCTAssertTrue(player.isSpeaking)
        player.stop()
    }

    func testInterruptionAndBackgroundStopPlayback() async {
        let player = PetVoicePlayer()
        player.play("Imagine this with me.")
        XCTAssertTrue(player.isSpeaking)

        NotificationCenter.default.post(
            name: AVAudioSession.interruptionNotification, object: nil,
            userInfo: [AVAudioSessionInterruptionTypeKey:
                AVAudioSession.InterruptionType.began.rawValue]
        )
        await Task.yield()
        XCTAssertFalse(player.isSpeaking)

        player.play("Imagine this with me again.")
        XCTAssertTrue(player.isSpeaking)
        NotificationCenter.default.post(name: UIApplication.didEnterBackgroundNotification,
                                        object: nil)
        await Task.yield()
        XCTAssertFalse(player.isSpeaking)
    }
}

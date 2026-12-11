import XCTest
import UIKit

final class LifeLabUITests: XCTestCase {
    func testMouthPanelSmileClearsWhenHeadStrokeIsInterrupted() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritMouthPanelReactionPreview", "-disableAmbientPetMotion"]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Mouth panel preview ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.51, dy: 0.45))
            .press(forDuration: 0.1,
                   thenDragTo: pet.coordinate(withNormalizedOffset: CGVector(dx: 0.51, dy: 0.54)))
        expectation(for: NSPredicate(format: "value == %@", "Petting face and smile held"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 3)
        let held = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        held.name = "Mouth reaction before interruption"
        held.lifetime = .keepAlways
        add(held)

        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.55))
            .press(forDuration: 0.1)
        Thread.sleep(forTimeInterval: 0.35)
        let interrupted = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        interrupted.name = "Mouth reaction after body touch interruption"
        interrupted.lifetime = .keepAlways
        add(interrupted)
        XCTAssertNotEqual(pet.value as? String, "Petting face and smile held")
    }

    func testMouthPanelSmileFollowsHeadStrokeAndRecovers() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritMouthPanelReactionPreview", "-disableAmbientPetMotion"]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Mouth panel preview ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        let neutral = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        neutral.name = "Mouth reaction neutral phone frame"
        neutral.lifetime = .keepAlways
        add(neutral)
        let head = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.51, dy: 0.45))
        let chest = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.51, dy: 0.54))
        head.press(forDuration: 0.1, thenDragTo: chest)
        expectation(for: NSPredicate(format: "value == %@", "Petting face and smile held"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 3)
        let held = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        held.name = "Mouth reaction closed-eye smile phone frame"
        held.lifetime = .keepAlways
        add(held)
        expectation(for: NSPredicate(format: "value == %@", "Petting face and smile recovered"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 4)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Mouth reaction recovered phone frame"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testMouthPanelSmileAndBlinkRestoreTogether() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritMouthPanelPreview", "-forestSpiritBlinkPreview"]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Blink preview ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        let mouth = app.buttons["previewForestSpiritMouthPanel"]
        XCTAssertTrue(mouth.waitForExistence(timeout: 5))
        mouth.tap()
        XCTAssertEqual(pet.value as? String, "Mouth panel neutral visible")
        mouth.tap()
        XCTAssertEqual(pet.value as? String, "Mouth panel smile visible")
        let blink = app.buttons["previewForestSpiritBlink"]
        XCTAssertTrue(blink.waitForExistence(timeout: 5))
        blink.tap()
        expectation(for: NSPredicate(format: "value == %@", "Blink preview ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit smile and blink recovered"
        frame.lifetime = .keepAlways
        add(frame)
    }

    func testMouthPanelSmilePreviewLoadsOnPhone() {
        let app = XCUIApplication()
        app.launchArguments.append("-forestSpiritMouthPanelPreview")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Mouth panel preview ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit smile mouth panel phone preview"
        frame.lifetime = .keepAlways
        add(frame)
        let toggle = app.buttons["previewForestSpiritMouthPanel"]
        XCTAssertTrue(toggle.waitForExistence(timeout: 5))
        toggle.tap()
        expectation(for: NSPredicate(format: "value == %@", "Mouth panel neutral visible"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let neutral = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        neutral.name = "Forest Spirit neutral mouth panel phone preview"
        neutral.lifetime = .keepAlways
        add(neutral)
        toggle.tap()
        expectation(for: NSPredicate(format: "value == %@", "Mouth panel smile visible"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let restored = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        restored.name = "Forest Spirit restored smile mouth panel phone preview"
        restored.lifetime = .keepAlways
        add(restored)
    }

    func testMouthPanelSmileTurnedVisualReviewCapturesFrames() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritMouthPanelPreview", "-disableAmbientPetMotion"]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Mouth panel preview ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 25)

        let front = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        front.name = "Smile visual review front"
        front.lifetime = .keepAlways
        add(front)

        for (name, endX) in [("threequarter", 0.60), ("turned", 0.77)] {
            pet.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.62))
                .press(forDuration: 0.1,
                       thenDragTo: pet.coordinate(withNormalizedOffset: CGVector(dx: endX, dy: 0.62)))
            Thread.sleep(forTimeInterval: 1.0)
            let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
            frame.name = "Smile visual review \(name)"
            frame.lifetime = .keepAlways
            add(frame)
        }
    }

    func testSplitFaceMouthDrivenPreviewOpensAndClosesOnPhone() {
        let app = XCUIApplication()
        app.launchArguments.append("-forestSpiritMouthDrivenPreview")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Mouth driven preview cycled, blend sets 1"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        let cycle = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        cycle.name = "Forest Spirit mouth driven cycle on phone"
        cycle.lifetime = .keepAlways
        add(cycle)
    }

    func testSplitFaceMouthMotionPreviewLoadsOnPhone() {
        let app = XCUIApplication()
        app.launchArguments.append("-forestSpiritMouthMotionPreview")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value BEGINSWITH %@", "Mouth motion preview ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        let report = XCTAttachment(string: pet.value as? String ?? "No accessibility value")
        report.name = "Imported mouth BlendShape set count"
        report.lifetime = .keepAlways
        add(report)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit split face mouth motion phone preview"
        frame.lifetime = .keepAlways
        add(frame)
    }

    func testHeadTapShowsCuriousExpressionAndRecovers() {
        let app = XCUIApplication()
        app.launchArguments.append("-forestSpiritCuriousPreviewProbe")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Animated, reactions ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 20)
        let neutral = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        neutral.name = "Forest Spirit head tap neutral"
        neutral.lifetime = .keepAlways
        add(neutral)
        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.51, dy: 0.45))
            .press(forDuration: 0.1)
        expectation(for: NSPredicate(format: "value == %@", "Animated, curious motion complete"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Forest Spirit head tap recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testCuriousLookPreviewTiltsHeadAndReturnsToNeutral() {
        let app = XCUIApplication()
        app.launchArguments.append("-forestSpiritCuriousPreviewProbe")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Animated, reactions ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 20)
        let neutral = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        neutral.name = "Forest Spirit Curious neutral"
        neutral.lifetime = .keepAlways
        add(neutral)
        let button = app.buttons["preview-CuriousLook"]
        XCTAssertTrue(button.waitForExistence(timeout: 5))
        button.tap()
        expectation(for: NSPredicate(format: "value == %@", "Previewing CuriousLook, head moved"),
                    evaluatedWith: pet)
        // The source action reaches its clear head-turn peak before recovery.
        waitForExpectations(timeout: 5)
        XCTAssertEqual(pet.value as? String, "Previewing CuriousLook, head moved")
        let peak = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        peak.name = "Forest Spirit Curious peak"
        peak.lifetime = .keepAlways
        add(peak)
        expectation(for: NSPredicate(format: "value == %@", "Animated, reactions ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 6)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Forest Spirit Curious recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testGreetBowPreviewClosesEyesAndRecovers() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritGreetBowPreview", "-disableAmbientPetMotion"]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Greet bow preview ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        let button = app.buttons["previewForestSpiritGreetBow"]
        XCTAssertTrue(button.waitForExistence(timeout: 5))
        let neutral = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        neutral.name = "Forest Spirit greeting bow neutral"
        neutral.lifetime = .keepAlways
        add(neutral)
        button.tap()
        expectation(for: NSPredicate(format: "value == %@", "Previewing GreetBow, eyes closed, head moved"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let held = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        held.name = "Forest Spirit greeting bow held"
        held.lifetime = .keepAlways
        add(held)
        XCTAssertGreaterThan(greetBowChestBrightFraction(), 0.25,
                             "The closed-eye atlas must not replace the body material")
        expectation(for: NSPredicate(format: "value == %@", "Previewed GreetBow, eyes recovered, head moved"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Forest Spirit greeting bow recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testGreetBowTouchInterruptsClosedEyeHold() {
        reviewGreetBowTouchInterruption(angle: nil, label: "front")
    }

    func testGreetBowSideTouchInterruptsClosedEyeHold() {
        reviewGreetBowTouchInterruption(
            angle: "-forestSpiritGreetBowSidePreview", label: "side")
    }

    private func reviewGreetBowTouchInterruption(angle: String?, label: String) {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritGreetBowPreview", "-disableAmbientPetMotion"]
        if let angle { app.launchArguments.append(angle) }
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Greet bow preview ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        let button = app.buttons["previewForestSpiritGreetBow"]
        XCTAssertTrue(button.waitForExistence(timeout: 5))
        button.tap()
        expectation(for: NSPredicate(format: "value == %@", "Previewing GreetBow, eyes closed, head moved"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let held = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        held.name = "Forest Spirit bow \(label) before touch interruption"
        held.lifetime = .keepAlways
        add(held)

        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.55))
            .press(forDuration: 0.1)
        let touchReaction = NSPredicate(format: "value BEGINSWITH %@ OR value == %@",
                                        "Body touched", "Animated, tail motion complete")
        expectation(for: touchReaction, evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let interrupted = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        interrupted.name = "Forest Spirit bow \(label) interrupted by body touch"
        interrupted.lifetime = .keepAlways
        add(interrupted)

        expectation(for: NSPredicate(format: "value == %@", "Animated, tail motion complete"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 8)
        Thread.sleep(forTimeInterval: 1.2)
        XCTAssertNotEqual(pet.value as? String,
                          "Previewed GreetBow, eyes recovered, head moved",
                          "An interrupted bow must not report its stale completion")
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Forest Spirit \(label) after bow touch interruption"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    private func greetBowChestBrightFraction() -> Double {
        guard let image = XCUIScreen.main.screenshot().image.cgImage else { return 0 }
        let rect = CGRect(x: CGFloat(image.width) * 0.46,
                          y: CGFloat(image.height) * 0.52,
                          width: CGFloat(image.width) * 0.12,
                          height: CGFloat(image.height) * 0.10)
        guard let crop = image.cropping(to: rect) else { return 0 }
        let side = 32
        var pixels = [UInt8](repeating: 0, count: side * side * 4)
        return pixels.withUnsafeMutableBytes { bytes in
            guard let context = CGContext(data: bytes.baseAddress,
                                          width: side, height: side,
                                          bitsPerComponent: 8, bytesPerRow: side * 4,
                                          space: CGColorSpaceCreateDeviceRGB(),
                                          bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)
            else { return 0 }
            context.draw(crop, in: CGRect(x: 0, y: 0, width: side, height: side))
            let channels = bytes.bindMemory(to: UInt8.self)
            var bright = 0
            for offset in stride(from: 0, to: side * side * 4, by: 4) {
                if min(channels[offset], channels[offset + 1], channels[offset + 2]) > 100 {
                    bright += 1
                }
            }
            return Double(bright) / Double(side * side)
        }
    }

    func testGreetBowQuarterPhoneReview() {
        reviewGreetBowAtAngle("-forestSpiritGreetBowQuarterPreview", label: "quarter")
    }

    func testGreetBowSidePhoneReview() {
        reviewGreetBowAtAngle("-forestSpiritGreetBowSidePreview", label: "side")
    }

    private func reviewGreetBowAtAngle(_ angle: String, label: String) {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritGreetBowPreview", angle, "-disableAmbientPetMotion"]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Greet bow preview ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        let neutral = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        neutral.name = "Greet bow \(label) neutral"
        neutral.lifetime = .keepAlways
        add(neutral)
        let button = app.buttons["previewForestSpiritGreetBow"]
        XCTAssertTrue(button.waitForExistence(timeout: 5))
        button.tap()
        expectation(for: NSPredicate(format: "value == %@", "Previewing GreetBow, eyes closed, head moved"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let held = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        held.name = "Greet bow \(label) held"
        held.lifetime = .keepAlways
        add(held)
        expectation(for: NSPredicate(format: "value == %@", "Previewed GreetBow, eyes recovered, head moved"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
    }

    func testShippedSplitFaceCanBeComparedWithOriginalV10() {
        let baseline = XCUIApplication()
        baseline.launchArguments.append("-forestSpiritV10ReferencePreview")
        baseline.launch()
        let baselinePet = baseline.otherElements["realForestSpirit"]
        XCTAssertTrue(baselinePet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Animated, reactions ready"),
                    evaluatedWith: baselinePet)
        waitForExpectations(timeout: 20)
        let baselineFrame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        baselineFrame.name = "Forest Spirit original v10 neutral phone baseline"
        baselineFrame.lifetime = .keepAlways
        add(baselineFrame)
        baseline.terminate()

        let app = XCUIApplication()
        app.launchArguments.append("-forestSpiritFaceAtlasPreview")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, split face reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit shipped split face neutral phone preview"
        frame.lifetime = .keepAlways
        add(frame)
    }

    func testClosedFacePreviewLoadsAndCanAnimate() {
        let app = XCUIApplication()
        app.launchArguments.append("-forestSpiritFaceClosedPreview")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@",
                                     "Animated, closed face reactions ready"), evaluatedWith: pet)
        waitForExpectations(timeout: 20)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit closed face phone preview"
        frame.lifetime = .keepAlways
        add(frame)
    }

    func testBlinkMaterialPreviewRestoresOpenFace() {
        let app = XCUIApplication()
        app.launchArguments.append("-forestSpiritBlinkPreview")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Blink preview ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        XCTAssertEqual(pet.value as? String, "Blink preview ready")
        let button = app.buttons["previewForestSpiritBlink"]
        XCTAssertTrue(button.waitForExistence(timeout: 5))
        button.tap()
        let returned = NSPredicate(format: "value == %@", "Blink preview ready")
        expectation(for: returned, evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit blink preview recovered"
        frame.lifetime = .keepAlways
        add(frame)
    }

    func testIdlePetAutomaticallyBlinksAndReopens() {
        let app = XCUIApplication()
        app.launchArguments.append("-forestSpiritAutoBlinkProbe")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let recovered = NSPredicate(format: "value == %@", "Automatic blink recovered")
        expectation(for: recovered, evaluatedWith: pet)
        waitForExpectations(timeout: 15)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit automatic blink recovered"
        frame.lifetime = .keepAlways
        add(frame)
    }

    func testForestSpiritV13RunPreviewLoadsMatchedRig() {
        let app = XCUIApplication()
        app.launchArguments.append("-forestSpiritV13RunPreview")
        app.launch()
        let open = app.buttons["openForestSpiritV13Preview"]
        XCTAssertTrue(open.waitForExistence(timeout: 15))
        open.tap()
        let status = app.staticTexts["forestSpiritV13PreviewStatus"]
        XCTAssertTrue(status.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, run ready")
        expectation(for: ready, evaluatedWith: status)
        waitForExpectations(timeout: 30)
        let run = app.buttons["forestSpiritV13Run"]
        XCTAssertTrue(run.isEnabled)
        run.tap()
        XCTAssertEqual(status.value as? String, "Previewing Run")
        Thread.sleep(forTimeInterval: 4)
        XCTAssertEqual(status.value as? String, "Previewing Run")
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit v21 run preview"
        frame.lifetime = .keepAlways
        add(frame)
    }

    func testForestSpiritV13RunAutoStartOpensDebugPreview() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritV13RunPreview", "-forestSpiritV13RunAutoStart"]
        app.launch()
        let status = app.staticTexts["forestSpiritV13PreviewStatus"]
        XCTAssertTrue(status.waitForExistence(timeout: 30))
        expectation(for: NSPredicate(format: "value == %@", "Previewing Run"),
                    evaluatedWith: status)
        waitForExpectations(timeout: 30)
        XCTAssertTrue(app.buttons["forestSpiritV13Run"].isEnabled)
    }

    func testForestSpiritV13IsolatedSkinProbeStartsWithoutRunPlayback() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritV13RunPreview",
                                "-forestSpiritV13SkinProbeAutoStart"]
        app.launch()
        let status = app.staticTexts["forestSpiritV13PreviewStatus"]
        XCTAssertTrue(status.waitForExistence(timeout: 30))
        expectation(for: NSPredicate(format: "value == %@", "Isolated skin probe running"),
                    evaluatedWith: status)
        waitForExpectations(timeout: 30)
        XCTAssertTrue(app.buttons["forestSpiritV13SkinProbe"].isEnabled)
    }

    func testForestSpiritV10IsolatedSkinProbeStartsOnProductionMain() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritV13RunPreview",
                                "-forestSpiritV10SkinProbeAutoStart"]
        app.launch()
        let status = app.staticTexts["forestSpiritV13PreviewStatus"]
        XCTAssertTrue(status.waitForExistence(timeout: 30))
        expectation(for: NSPredicate(format: "value == %@",
                                    "Isolated v10 skin probe running"),
                    evaluatedWith: status)
        waitForExpectations(timeout: 30)
        XCTAssertTrue(app.buttons["forestSpiritV13SkinProbe"].isEnabled)
    }

    func testForestSpiritV10SampledSkinProbeStartsOnProductionMain() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritV13RunPreview",
                                "-forestSpiritV10SampledSkinProbeAutoStart"]
        app.launch()
        let status = app.staticTexts["forestSpiritV13PreviewStatus"]
        XCTAssertTrue(status.waitForExistence(timeout: 30))
        expectation(for: NSPredicate(format: "value == %@",
                                    "Isolated v10 sampled skin probe running"),
                    evaluatedWith: status)
        waitForExpectations(timeout: 30)
    }

    func testForestSpiritV13JumpPreviewLoadsMatchedRigAndMovesRoot() {
        let app = XCUIApplication()
        app.launch()
        let open = app.buttons["openForestSpiritV13Preview"]
        XCTAssertTrue(open.waitForExistence(timeout: 15))
        open.tap()
        let pet = app.staticTexts["forestSpiritV13PreviewStatus"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, jump ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        let jump = app.buttons["forestSpiritV13Jump"]
        XCTAssertTrue(jump.isEnabled)
        let moved = NSPredicate(format: "value == %@", "Jump moved, idle restored")
        for _ in 0..<2 where pet.value as? String != "Jump moved, idle restored" {
            jump.tap()
            if XCTWaiter.wait(for: [XCTNSPredicateExpectation(
                predicate: moved, object: pet
            )], timeout: 5) == .completed { break }
        }
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit v13 directional jump preview"
        frame.lifetime = .keepAlways
        add(frame)
        XCTAssertEqual(pet.value as? String, "Jump moved, idle restored")
    }

    func testForestSpiritV13ApexSeekMovesRootAndForelegJoints() {
        let app = XCUIApplication()
        app.launch()
        let open = app.buttons["openForestSpiritV13Preview"]
        XCTAssertTrue(open.waitForExistence(timeout: 15))
        open.tap()
        let pet = app.staticTexts["forestSpiritV13PreviewStatus"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, jump ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        let apex = app.buttons["forestSpiritV13ApexHold"]
        XCTAssertTrue(apex.isEnabled)
        apex.tap()
        let held = NSPredicate(format: "value == %@", "Jump apex held")
        expectation(for: held, evaluatedWith: pet)
        waitForExpectations(timeout: 5)
    }

    func testForestSpiritV13FullJumpProbeLoadsAndMovesRoot() {
        let app = XCUIApplication()
        app.launch()
        let open = app.buttons["openForestSpiritV13Preview"]
        XCTAssertTrue(open.waitForExistence(timeout: 15))
        open.tap()
        let pet = app.staticTexts["forestSpiritV13PreviewStatus"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, jump ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        let full = app.buttons["forestSpiritV13FullJumpProbe"]
        XCTAssertTrue(full.exists)
        full.tap()
        let fullReady = NSPredicate(format: "value == %@", "Full jump probe ready")
        expectation(for: fullReady, evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        let side = app.buttons["forestSpiritV13Side"]
        side.tap()
        let jump = app.buttons["forestSpiritV13Jump"]
        let moved = NSPredicate(format: "value == %@", "Jump moved")
        for _ in 0..<2 where pet.value as? String != "Jump moved" {
            jump.tap()
            if XCTWaiter.wait(for: [XCTNSPredicateExpectation(
                predicate: moved, object: pet
            )], timeout: 5) == .completed { break }
        }
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit v13 self-contained jump diagnostic"
        frame.lifetime = .keepAlways
        add(frame)
        XCTAssertEqual(pet.value as? String, "Jump moved")
    }

    func testForestSpiritV13USDFrame16DeformsOnPhone() {
        let app = XCUIApplication()
        app.launch()
        let open = app.buttons["openForestSpiritV13Preview"]
        XCTAssertTrue(open.waitForExistence(timeout: 15))
        open.tap()
        let pet = app.staticTexts["forestSpiritV13PreviewStatus"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, jump ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        app.buttons["forestSpiritV13FullJumpProbe"].tap()
        let fullReady = NSPredicate(format: "value == %@", "Full jump probe ready")
        expectation(for: fullReady, evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        app.buttons["forestSpiritV13Side"].tap()
        app.buttons["forestSpiritV13USDFrame16"].tap()
        let applied = NSPredicate(format: "value == %@", "USD frame 16 applied")
        expectation(for: applied, evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        Thread.sleep(forTimeInterval: 0.6)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit v13 sampled USD apex diagnostic"
        frame.lifetime = .keepAlways
        add(frame)
    }

    func testForestSpiritV13SampledJumpCanStart() {
        let app = XCUIApplication()
        app.launch()
        let open = app.buttons["openForestSpiritV13Preview"]
        XCTAssertTrue(open.waitForExistence(timeout: 15))
        open.tap()
        let pet = app.staticTexts["forestSpiritV13PreviewStatus"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, jump ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        app.buttons["forestSpiritV13FullJumpProbe"].tap()
        let fullReady = NSPredicate(format: "value == %@", "Full jump probe ready")
        expectation(for: fullReady, evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        app.buttons["forestSpiritV13Side"].tap()
        app.buttons["forestSpiritV13SampledJump"].tap()
        let playing = NSPredicate(format: "value == %@", "Playing sampled USD jump")
        expectation(for: playing, evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        Thread.sleep(forTimeInterval: 1.4)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit v13 sampled animation diagnostic"
        frame.lifetime = .keepAlways
        add(frame)
    }

    func testDuskstarPreviewLoadsAnimatedModel() {
        let app = XCUIApplication()
        app.launch()
        let open = app.buttons["openDuskstarPreview"]
        XCTAssertTrue(open.waitForExistence(timeout: 15))
        open.tap()
        let pet = app.otherElements["duskstarPreviewPet"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let animated = NSPredicate(format: "value == %@", "Animated")
        expectation(for: animated, evaluatedWith: pet)
        waitForExpectations(timeout: 20)
        let preview = app.buttons["duskstarEarFlick"]
        XCTAssertTrue(preview.exists)
        let enabled = NSPredicate(format: "enabled == true")
        expectation(for: enabled, evaluatedWith: preview)
        waitForExpectations(timeout: 20)
        preview.tap()
        let playing = NSPredicate(format: "value == %@", "Previewing EarFlick")
        expectation(for: playing, evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Duskstar ear animation preview"
        frame.lifetime = .keepAlways
        add(frame)
    }

    func testRotatingPetMakesItLookBackAtViewer() {
        let app = XCUIApplication()
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let start = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.48))
        let end = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.77, dy: 0.48))
        start.press(forDuration: 0.1, thenDragTo: end)
        let heldGaze = NSPredicate(format: "value == %@", "Looking back, gaze held")
        expectation(for: heldGaze, evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        Thread.sleep(forTimeInterval: 2)
        XCTAssertEqual(pet.value as? String, "Looking back, gaze held")
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit holds gaze after rotation"
        frame.lifetime = .keepAlways
        add(frame)
    }

    func testWalkLoopPreviewPlaysAndReturnsToIdle() {
        let app = XCUIApplication()
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let preview = app.buttons["preview-WalkLoop_v6_baked"]
        XCTAssertTrue(preview.waitForExistence(timeout: 5))
        for _ in 0..<5 {
            preview.tap()
            if pet.value as? String == "Previewing WalkLoop_v6_baked" { break }
            Thread.sleep(forTimeInterval: 0.5)
        }
        XCTAssertEqual(pet.value as? String, "Previewing WalkLoop_v6_baked")
        Thread.sleep(forTimeInterval: 0.8)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit in-place walk review"
        frame.lifetime = .keepAlways
        add(frame)

        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 5)
    }

    func testListenPreviewPlaysAndReturnsToIdle() {
        let app = XCUIApplication()
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let preview = app.buttons["preview-Listen"]
        XCTAssertTrue(preview.waitForExistence(timeout: 5))
        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Forest Spirit listening before"
        before.lifetime = .keepAlways
        add(before)
        preview.tap()
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit listening review"
        frame.lifetime = .keepAlways
        add(frame)
        expectation(for: NSPredicate(format: "value == %@",
                                    "Previewed Listen, head motion verified"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 8)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Forest Spirit listening recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testListenDirectionQuarterPhoneReview() {
        reviewListenDirection(at: "quarter", launchArgument: "-forestSpiritListenQuarterPreview")
    }

    func testListenDirectionSidePhoneReview() {
        reviewListenDirection(at: "side", launchArgument: "-forestSpiritListenSidePreview")
    }

    private func reviewListenDirection(at view: String, launchArgument: String) {
        let app = XCUIApplication()
        app.launchArguments += [launchArgument, "-disableAmbientPetMotion"]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)
        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Listening \(view) before"
        before.lifetime = .keepAlways
        add(before)
        let preview = app.buttons["preview-Listen"]
        XCTAssertTrue(preview.waitForExistence(timeout: 5))
        preview.tap()
        let held = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        held.name = "Listening \(view) during playback"
        held.lifetime = .keepAlways
        add(held)
        expectation(for: NSPredicate(format: "value == %@",
                                    "Previewed Listen, head motion verified"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 8)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Listening \(view) recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testLookAroundPreviewPlaysAndReturnsToIdle() {
        let app = XCUIApplication()
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Forest Spirit before look around"
        before.lifetime = .keepAlways
        add(before)
        let preview = app.buttons["preview-HeadShake"]
        XCTAssertTrue(preview.waitForExistence(timeout: 5))
        preview.tap()
        let playing = NSPredicate(format: "value == %@", "Previewing HeadShake, head moved")
        expectation(for: playing, evaluatedWith: pet)
        waitForExpectations(timeout: 3)
        let middle = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        middle.name = "Forest Spirit look around middle"
        middle.lifetime = .keepAlways
        add(middle)

        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Forest Spirit look around recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testRaisePawPreviewPlaysAndReturnsToIdle() {
        let app = XCUIApplication()
        app.launchArguments.append("-disableAmbientPetMotion")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let preview = app.buttons["preview-RaisePawV3"]
        XCTAssertTrue(preview.waitForExistence(timeout: 5))
        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Forest Spirit before raised paw preview"
        before.lifetime = .keepAlways
        add(before)
        preview.tap()
        let moved = NSPredicate(format: "value == %@", "Previewing RaisePawV3, paw responded")
        expectation(for: moved, evaluatedWith: pet)
        waitForExpectations(timeout: 3)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit raised paw preview"
        frame.lifetime = .keepAlways
        add(frame)
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 5)

        preview.tap()
        expectation(for: moved, evaluatedWith: pet)
        waitForExpectations(timeout: 3)
        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.55))
            .press(forDuration: 0.1)
        let interrupted = NSPredicate(format: "value CONTAINS %@ OR value == %@",
                                      "Tail responded", "Animated, tail motion complete")
        expectation(for: interrupted, evaluatedWith: pet)
        waitForExpectations(timeout: 8)
        expectation(for: NSPredicate(format: "value == %@", "Animated, tail motion complete"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 12)
    }

    func testProjectedPawTapRaisesPawAndKeepsBodyTap() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritPawTouchProbe", "-disableAmbientPetMotion"]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let anchorButton = app.buttons["previewPawTouchAnchor"]
        XCTAssertTrue(anchorButton.waitForExistence(timeout: 10))
        anchorButton.tap()
        if pet.value as? String == "Paw touch preview loading" {
            expectation(for: NSPredicate(format: "value == %@", "Paw touch preview ready"),
                        evaluatedWith: pet)
            waitForExpectations(timeout: 20)
            anchorButton.tap()
        }
        let parts = (pet.value as? String ?? "").split(separator: " ")
        XCTAssertEqual(parts.prefix(3).joined(separator: " "), "Paw touch anchor")
        XCTAssertEqual(parts.count, 5)
        guard parts.count == 5, let x = Double(parts[3]),
              let y = Double(parts[4]) else { return }
        XCTAssertTrue((0...1).contains(x))
        XCTAssertTrue((0...1).contains(y))
        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Paw touch before"
        before.lifetime = .keepAlways
        add(before)
        pet.coordinate(withNormalizedOffset: CGVector(dx: CGFloat(x), dy: CGFloat(y)))
            .press(forDuration: 0.1)
        expectation(for: NSPredicate(format: "value == %@", "Paw tip touched, paw responded"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let raised = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        raised.name = "Paw touch raised"
        raised.lifetime = .keepAlways
        add(raised)
        expectation(for: NSPredicate(format: "value == %@", "Animated, paw touch complete"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 6)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Paw touch recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.55))
            .press(forDuration: 0.1)
        expectation(for: NSPredicate(format: "value BEGINSWITH %@ OR value == %@",
                                    "Body touched", "Animated, tail motion complete"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 6)
    }

    func testProjectedPawTapQuarterView() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritPawTouchProbe",
                                "-forestSpiritPawTouchQuarterPreview",
                                "-disableAmbientPetMotion"]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let anchorButton = app.buttons["previewPawTouchAnchor"]
        XCTAssertTrue(anchorButton.waitForExistence(timeout: 10))
        anchorButton.tap()
        if pet.value as? String == "Paw touch preview loading" {
            expectation(for: NSPredicate(format: "value == %@", "Paw touch preview ready"),
                        evaluatedWith: pet)
            waitForExpectations(timeout: 20)
            anchorButton.tap()
        }
        let parts = (pet.value as? String ?? "").split(separator: " ")
        XCTAssertEqual(parts.prefix(3).joined(separator: " "), "Paw touch anchor")
        guard parts.count == 5, let x = Double(parts[3]),
              let y = Double(parts[4]) else { return }
        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Paw touch quarter before"
        before.lifetime = .keepAlways
        add(before)
        pet.coordinate(withNormalizedOffset: CGVector(dx: CGFloat(x), dy: CGFloat(y)))
            .press(forDuration: 0.1)
        expectation(for: NSPredicate(format: "value == %@", "Paw tip touched, paw responded"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let raised = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        raised.name = "Paw touch quarter raised"
        raised.lifetime = .keepAlways
        add(raised)
        expectation(for: NSPredicate(format: "value == %@", "Animated, paw touch complete"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 6)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Paw touch quarter recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testBackPatPreviewClosesEyesAndRecovers() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritCuriousPreviewProbe"]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let preview = app.buttons["preview-BackPatV3"]
        XCTAssertTrue(preview.waitForExistence(timeout: 5))
        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Back pat neutral"
        before.lifetime = .keepAlways
        add(before)
        // Production readiness does not imply this optional Debug clip has
        // finished loading. Retry only until the preview actually starts.
        for _ in 0..<6 {
            preview.tap()
            let value = pet.value as? String ?? ""
            if value.hasPrefix("Previewing BackPatV3") ||
                value.hasPrefix("Previewed BackPatV3") { break }
            Thread.sleep(forTimeInterval: 0.5)
        }
        let started = pet.value as? String ?? ""
        XCTAssertTrue(started.hasPrefix("Previewing BackPatV3") ||
                      started.hasPrefix("Previewed BackPatV3"), started)
        let recoveredEyes = NSPredicate(format: "value == %@",
                                        "Previewed BackPatV3, eyes closed and recovered")
        expectation(for: recoveredEyes, evaluatedWith: pet)
        waitForExpectations(timeout: 8)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Back pat recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testBodyTapAckPreviewFrontPhoneReview() {
        reviewBodyTapAckAtAngle(nil, label: "front")
    }

    func testLookAroundPreviewFrontPhoneReview() {
        reviewLookAroundAtAngle(nil, label: "front")
    }

    func testAmbientLookAroundUsesProductionClipAndRecovers() {
        let app = XCUIApplication()
        app.launchArguments.append("-forestSpiritAmbientLookAroundProbe")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Looking around, head moved"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 12)
        let turning = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        turning.name = "Production ambient look around turning"
        turning.lifetime = .keepAlways
        add(turning)
        expectation(for: NSPredicate(format: "value == %@", "Animated, reactions ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 8)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Production ambient look around recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testBodyTouchInterruptsProductionAmbientLookAround() {
        let app = XCUIApplication()
        app.launchArguments.append("-forestSpiritAmbientLookAroundProbe")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value BEGINSWITH %@", "Looking around"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 12)
        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Production ambient look around before body touch"
        before.lifetime = .keepAlways
        add(before)
        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.55))
            .press(forDuration: 0.1)
        // The continuous phone recording supplies the short eye-close visual
        // gate; accessibility here still measures the skeletal response.
        let bodyResponded = NSPredicate(format: "value BEGINSWITH %@", "Body touched")
        expectation(for: bodyResponded, evaluatedWith: pet)
        waitForExpectations(timeout: 4)
        let interrupted = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        interrupted.name = "Production ambient look around body touch response"
        interrupted.lifetime = .keepAlways
        add(interrupted)

        let bodyFinished = NSPredicate(format: "value == %@", "Animated, tail motion complete")
        expectation(for: bodyFinished, evaluatedWith: pet)
        waitForExpectations(timeout: 8)
        XCTAssertNotEqual(pet.value as? String, "Looking around, head moved")
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Production ambient look around body touch eyes recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testRepeatedProductionBodyTapsRestartAndRecover() {
        let app = XCUIApplication()
        app.launchArguments.append("-disableAmbientPetMotion")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let tap = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.55))
        let responding = NSPredicate(format: "value BEGINSWITH %@", "Body touched")
        let completed = NSPredicate(format: "value == %@", "Animated, tail motion complete")

        tap.press(forDuration: 0.1)
        expectation(for: responding, evaluatedWith: pet)
        waitForExpectations(timeout: 4)
        tap.press(forDuration: 0.1)
        expectation(for: responding, evaluatedWith: pet)
        waitForExpectations(timeout: 4)
        let restarted = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        restarted.name = "Production body touch restarted during response"
        restarted.lifetime = .keepAlways
        add(restarted)
        expectation(for: completed, evaluatedWith: pet)
        waitForExpectations(timeout: 8)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Production body touch recovered after repeated tap"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testLookAroundPreviewQuarterPhoneReview() {
        reviewLookAroundAtAngle("-forestSpiritLookAroundQuarterPreview", label: "quarter")
    }

    func testLookAroundPreviewSidePhoneReview() {
        reviewLookAroundAtAngle("-forestSpiritLookAroundSidePreview", label: "side")
    }

    private func reviewLookAroundAtAngle(_ angle: String?, label: String) {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritLookAroundPreview", "-disableAmbientPetMotion"]
        if let angle { app.launchArguments.append(angle) }
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Animated, reactions ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 20)
        let preview = app.buttons["previewForestSpiritLookAroundV1"]
        XCTAssertTrue(preview.waitForExistence(timeout: 5))
        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Look around \(label) before"
        before.lifetime = .keepAlways
        add(before)
        preview.tap()
        let during = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        during.name = "Look around \(label) during playback"
        during.lifetime = .keepAlways
        add(during)
        // The held states are brief. XCTest screenshot capture can outlast one
        // of them, so assert the persisted result of both measured samples.
        expectation(for: NSPredicate(format: "value == %@",
                                    "Previewed LookAroundV1, both gazes verified"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 8)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Look around \(label) recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testBodyTapAckPreviewSidePhoneReview() {
        reviewBodyTapAckAtAngle("-forestSpiritBodyTapAckSidePreview", label: "side")
    }

    func testBodyTapAckPreviewQuarterPhoneReview() {
        reviewBodyTapAckAtAngle("-forestSpiritBodyTapAckQuarterPreview", label: "quarter")
    }

    private func reviewBodyTapAckAtAngle(_ angle: String?, label: String) {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritBodyTapAckPreview", "-disableAmbientPetMotion"]
        if let angle { app.launchArguments.append(angle) }
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Animated, reactions ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 20)
        let preview = app.buttons["previewForestSpiritBodyTapAck"]
        XCTAssertTrue(preview.waitForExistence(timeout: 5))
        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Body tap acknowledgement \(label) before"
        before.lifetime = .keepAlways
        add(before)
        // Optional Debug resources can finish loading after the base pet.
        for _ in 0..<5 {
            preview.tap()
            if (pet.value as? String ?? "").hasPrefix("Previewing BodyTapAck") { break }
            Thread.sleep(forTimeInterval: 0.4)
        }
        expectation(for: NSPredicate(format: "value == %@",
                                    "Previewing BodyTapAck, head moved"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 4)
        let held = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        held.name = "Body tap acknowledgement \(label) gaze held"
        held.lifetime = .keepAlways
        add(held)
        expectation(for: NSPredicate(format: "value == %@", "Animated, reactions ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Body tap acknowledgement \(label) recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testSleepyPreviewHalfClosesEyesDroopsHeadAndRecovers() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritSleepyPreview", "-disableAmbientPetMotion"]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Animated, reactions ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let preview = app.buttons["previewForestSpiritSleepy"]
        XCTAssertTrue(preview.waitForExistence(timeout: 5))
        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Sleepy neutral phone view"
        before.lifetime = .keepAlways
        add(before)
        for _ in 0..<6 {
            preview.tap()
            if (pet.value as? String ?? "").hasPrefix("Previewing Sleepy") { break }
            Thread.sleep(forTimeInterval: 0.5)
        }
        expectation(for: NSPredicate(format: "value == %@",
                                      "Previewing Sleepy, eyes half closed, head moved"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 4)
        let held = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        held.name = "Sleepy half eyes and lowered head phone view"
        held.lifetime = .keepAlways
        add(held)
        expectation(for: NSPredicate(format: "value == %@",
                                      "Previewed Sleepy, half eyes and recovered"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Sleepy recovered phone view"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testSleepyHalfEyeThreeQuarterPhoneReview() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritSleepyPreview",
                                "-forestSpiritSleepyQuarterPreview",
                                "-disableAmbientPetMotion"]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Animated, reactions ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Sleepy three quarter neutral"
        before.lifetime = .keepAlways
        add(before)

        let preview = app.buttons["previewForestSpiritSleepy"]
        XCTAssertTrue(preview.waitForExistence(timeout: 5))
        for _ in 0..<6 {
            preview.tap()
            if (pet.value as? String ?? "").hasPrefix("Previewing Sleepy") { break }
            Thread.sleep(forTimeInterval: 0.5)
        }
        expectation(for: NSPredicate(format: "value == %@",
                                     "Previewing Sleepy, eyes half closed, head moved"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 4)
        let held = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        held.name = "Sleepy three quarter half eyes"
        held.lifetime = .keepAlways
        add(held)
        expectation(for: NSPredicate(format: "value == %@",
                                     "Previewed Sleepy, half eyes and recovered"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Sleepy three quarter recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testSleepyHalfEyeSidePhoneReview() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritSleepyPreview",
                                "-forestSpiritSleepySidePreview",
                                "-disableAmbientPetMotion"]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Animated, reactions ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Sleepy side neutral"
        before.lifetime = .keepAlways
        add(before)
        let preview = app.buttons["previewForestSpiritSleepy"]
        XCTAssertTrue(preview.waitForExistence(timeout: 5))
        for _ in 0..<6 {
            preview.tap()
            if (pet.value as? String ?? "").hasPrefix("Previewing Sleepy") { break }
            Thread.sleep(forTimeInterval: 0.5)
        }
        expectation(for: NSPredicate(format: "value == %@",
                                     "Previewing Sleepy, eyes half closed, head moved"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 4)
        let held = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        held.name = "Sleepy side half eyes"
        held.lifetime = .keepAlways
        add(held)
        expectation(for: NSPredicate(format: "value == %@",
                                     "Previewed Sleepy, half eyes and recovered"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Sleepy side recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testEarFlickPreviewKeepsFaceStable() {
        let app = XCUIApplication()
        app.launch()

        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let preview = app.buttons["preview-EarFlick"]
        XCTAssertTrue(preview.waitForExistence(timeout: 5))
        for _ in 0..<5 {
            preview.tap()
            if pet.value as? String == "Previewing EarFlick" { break }
            Thread.sleep(forTimeInterval: 0.5)
        }
        XCTAssertEqual(pet.value as? String, "Previewing EarFlick")
        Thread.sleep(forTimeInterval: 1.25)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit corrected right ear flick"
        frame.lifetime = .keepAlways
        add(frame)
    }

    func testManualAdventureIsLabeledAsUserReportAndSaved() {
        let app = XCUIApplication()
        app.launchArguments = ["-soundEnabled", "YES"]
        app.launchEnvironment["WILDBOUND_TEST_RUN_ID"] = UUID().uuidString
        app.launch()
        app.buttons["Adventure journal"].tap()
        XCTAssertTrue(app.navigationBars["Adventure journal"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.buttons["Import recent workouts"].exists)
        app.buttons["saveAdventure"].tap()
        XCTAssertTrue(app.staticTexts["Your report · Walk"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.staticTexts["Adventure saved"].exists)
        XCTAssertTrue(app.staticTexts["Fictional story"].exists)
        let hearVoice = app.buttons["hearCompanionVoice"]
        for _ in 0..<3 where !hearVoice.exists { app.swipeUp() }
        XCTAssertTrue(hearVoice.waitForExistence(timeout: 5))
        hearVoice.tap()
        let stopVoice = app.buttons["stopCompanionVoice"]
        XCTAssertTrue(stopVoice.waitForExistence(timeout: 5))
        stopVoice.tap()
        app.buttons["rememberStory"].tap()
        XCTAssertTrue(app.staticTexts["Saved to this iPhone's companion memories"].waitForExistence(timeout: 5))
        app.buttons["Done"].tap()
        app.buttons["Adventure journal"].tap()
        let recentWalk = app.staticTexts.matching(
            NSPredicate(format: "label BEGINSWITH %@", "Walk · ")
        ).firstMatch
        for _ in 0..<6 where !recentWalk.exists { app.swipeUp() }
        XCTAssertTrue(recentWalk.waitForExistence(timeout: 5), app.debugDescription)
    }

    func testSavedMemoryCanBeEditedAfterJournalReopen() {
        let app = XCUIApplication()
        app.launchEnvironment["WILDBOUND_TEST_RUN_ID"] = UUID().uuidString
        app.launch()
        app.buttons["Adventure journal"].tap()
        app.buttons["saveAdventure"].tap()
        let remember = app.buttons["rememberStory"]
        for _ in 0..<4 where !remember.exists { app.swipeUp() }
        XCTAssertTrue(remember.waitForExistence(timeout: 5), app.debugDescription)
        remember.tap()
        XCTAssertTrue(app.staticTexts["Saved to this iPhone's companion memories"].waitForExistence(timeout: 5))
        app.buttons["Done"].tap()
        app.buttons["Adventure journal"].tap()
        let recentWalk = app.staticTexts.matching(
            NSPredicate(format: "label BEGINSWITH %@", "Walk · ")
        ).firstMatch
        for _ in 0..<6 where !recentWalk.exists { app.swipeUp() }
        XCTAssertTrue(recentWalk.waitForExistence(timeout: 5))
        recentWalk.tap()
        XCTAssertTrue(app.staticTexts["Saved to this iPhone's companion memories"].waitForExistence(timeout: 5))
        let edit = app.buttons.matching(
            NSPredicate(format: "identifier BEGINSWITH %@", "editMemory_")
        ).firstMatch
        for _ in 0..<5 where !edit.exists { app.swipeUp() }
        XCTAssertTrue(edit.waitForExistence(timeout: 5), app.debugDescription)
        edit.tap()
        let editor = app.descendants(matching: .any)["memoryEditor"]
        XCTAssertTrue(editor.waitForExistence(timeout: 5))
        editor.tap()
        editor.typeText(" revised")
        app.buttons["saveMemoryEdit"].tap()
        XCTAssertTrue(app.staticTexts.matching(
            NSPredicate(format: "label CONTAINS %@", "revised")
        ).firstMatch.waitForExistence(timeout: 5), app.debugDescription)
        XCTAssertTrue(app.staticTexts["Your edited fictional story"].exists)
        XCTAssertTrue(app.buttons["exportMemories"].exists)
    }

    func testDeletedStoryMemoryStaysGoneAfterOfflineRelaunch() {
        let app = XCUIApplication()
        app.launchEnvironment["WILDBOUND_TEST_RUN_ID"] = UUID().uuidString
        app.launch()
        app.buttons["Adventure journal"].tap()
        XCTAssertTrue(app.navigationBars["Adventure journal"].waitForExistence(timeout: 10))
        app.buttons["saveAdventure"].tap()
        XCTAssertTrue(app.staticTexts["Adventure saved"].waitForExistence(timeout: 10))
        let remember = app.buttons["rememberStory"]
        for _ in 0..<4 where !remember.exists { app.swipeUp() }
        XCTAssertTrue(remember.waitForExistence(timeout: 5))
        remember.tap()
        let savedStoryLabel = app.staticTexts["Saved to this iPhone's companion memories"]
        if !savedStoryLabel.waitForExistence(timeout: 2), remember.isHittable {
            remember.tap()
        }
        XCTAssertTrue(savedStoryLabel.waitForExistence(timeout: 5), app.debugDescription)
        let delete = app.buttons.matching(
            NSPredicate(format: "identifier BEGINSWITH %@", "deleteMemory_")
        ).firstMatch
        for _ in 0..<5 where !delete.exists { app.swipeUp() }
        XCTAssertTrue(delete.waitForExistence(timeout: 5), app.debugDescription)
        let deletedMemoryIdentifier = delete.identifier
        delete.tap()
        XCTAssertTrue(remember.waitForExistence(timeout: 5))
        XCTAssertFalse(app.staticTexts["Saved to this iPhone's companion memories"].exists)

        app.terminate()
        app.launch()
        app.buttons["Adventure journal"].tap()
        let recentWalk = app.staticTexts.matching(
            NSPredicate(format: "label BEGINSWITH %@", "Walk · ")
        ).firstMatch
        for _ in 0..<6 where !recentWalk.exists { app.swipeUp() }
        XCTAssertTrue(recentWalk.waitForExistence(timeout: 5))
        recentWalk.tap()
        let rememberAfterRelaunch = app.buttons["rememberStory"]
        for _ in 0..<4 where !rememberAfterRelaunch.exists { app.swipeUp() }
        XCTAssertTrue(rememberAfterRelaunch.waitForExistence(timeout: 5), app.debugDescription)
        XCTAssertFalse(app.staticTexts["Saved to this iPhone's companion memories"].exists)
        XCTAssertFalse(app.buttons[deletedMemoryIdentifier].exists)
    }

    func testActivityMemoryRequiresConfirmationAndKeepsReportLabel() {
        let app = XCUIApplication()
        app.launchEnvironment["WILDBOUND_TEST_RUN_ID"] = UUID().uuidString
        app.launch()
        let journal = app.buttons["Adventure journal"]
        let journalPage = app.navigationBars["Adventure journal"]
        XCTAssertTrue(journal.waitForExistence(timeout: 10))
        for _ in 0..<3 where !journalPage.exists {
            journal.tap()
            _ = journalPage.waitForExistence(timeout: 3)
        }
        XCTAssertTrue(journalPage.exists, app.debugDescription)
        let save = app.buttons["saveAdventure"]
        XCTAssertTrue(save.waitForExistence(timeout: 10))
        save.tap()
        XCTAssertTrue(app.staticTexts["Adventure saved"].waitForExistence(timeout: 10),
                      app.debugDescription)
        let remember = app.buttons["rememberActivity"]
        for _ in 0..<4 where !remember.exists { app.swipeUp() }
        XCTAssertTrue(remember.waitForExistence(timeout: 5))
        remember.tap()
        XCTAssertTrue(app.navigationBars["Confirm memory"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.staticTexts["Your report · saved by you"].exists)
        app.buttons["Cancel"].tap()
        XCTAssertTrue(remember.waitForExistence(timeout: 5))
        remember.tap()
        app.buttons["confirmActivityMemory"].tap()
        XCTAssertTrue(app.staticTexts["Activity saved to this iPhone's companion memories"].waitForExistence(timeout: 5))
        let reportLabel = app.staticTexts["Your report · saved by you"]
        for _ in 0..<5 where !reportLabel.exists { app.swipeUp() }
        XCTAssertTrue(reportLabel.waitForExistence(timeout: 5))
    }

    func testRealForestSpiritLoadsWithAnimation() {
        let app = XCUIApplication()
        app.launch()

        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let loaded = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: loaded, evaluatedWith: pet)
        waitForExpectations(timeout: 20)
        XCTAssertEqual(pet.value as? String, "Animated, reactions ready")
    }

    func testStrokeStartsSkinnedPetReaction() {
        let app = XCUIApplication()
        app.launch()

        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let head = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.51, dy: 0.45))
        let chest = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.51, dy: 0.54))
        head.press(forDuration: 0.1, thenDragTo: chest)
        XCTAssertEqual(pet.value as? String, "Petting")
        let responded = NSPredicate(format: "value == %@", "Petting, head responded")
        expectation(for: responded, evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit PetLean on touch"
        frame.lifetime = .keepAlways
        add(frame)
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 6)
        XCTAssertEqual(pet.value as? String, "Animated, reactions ready")
    }

    func testContentLeanMovesHeadAndRecovers() {
        let app = XCUIApplication()
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)
        let neutralFrame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        neutralFrame.name = "Forest Spirit Content lean neutral"
        neutralFrame.lifetime = .keepAlways
        add(neutralFrame)
        let head = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.51, dy: 0.45))
        let chest = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.51, dy: 0.54))
        head.press(forDuration: 0.1, thenDragTo: chest)
        let responded = NSPredicate(format: "value == %@", "Petting, head responded")
        expectation(for: responded, evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit Content lean peak"
        frame.lifetime = .keepAlways
        add(frame)
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 6)
        let recoveredFrame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recoveredFrame.name = "Forest Spirit Content lean recovered"
        recoveredFrame.lifetime = .keepAlways
        add(recoveredFrame)
    }

    func testBodyStrokeWagsTailInsteadOfStartingHeadPetting() {
        let app = XCUIApplication()
        app.launch()

        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let chest = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.51, dy: 0.59))
        let lowerChest = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.51, dy: 0.66))
        chest.press(forDuration: 0.1, thenDragTo: lowerChest)
        XCTAssertNotEqual(pet.value as? String, "Petting")
        let reacted = NSPredicate(format: "value == %@", "Tail responded")
        expectation(for: reacted, evaluatedWith: pet)
        waitForExpectations(timeout: 2)
        let responding = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        responding.name = "Forest Spirit body stroke tail reaction"
        responding.lifetime = .keepAlways
        add(responding)
        let completed = NSPredicate(format: "value == %@", "Animated, tail motion complete")
        expectation(for: completed, evaluatedWith: pet)
        waitForExpectations(timeout: 4)

        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit body stroke recovered"
        frame.lifetime = .keepAlways
        add(frame)
    }

    func testPettingFaceClosesAndRecovers() {
        let app = XCUIApplication()
        app.launchArguments.append("-forestSpiritPettingFaceProbe")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)
        let head = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.51, dy: 0.45))
        let chest = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.51, dy: 0.54))
        head.press(forDuration: 0.1, thenDragTo: chest)
        let closed = NSPredicate(format: "value == %@", "Petting face closed")
        expectation(for: closed, evaluatedWith: pet)
        waitForExpectations(timeout: 3)
        let closedFrame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        closedFrame.name = "Forest Spirit held comfort expression"
        closedFrame.lifetime = .keepAlways
        add(closedFrame)
        let recovered = NSPredicate(format: "value == %@", "Petting face recovered")
        expectation(for: recovered, evaluatedWith: pet)
        waitForExpectations(timeout: 4)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit petting face recovered"
        frame.lifetime = .keepAlways
        add(frame)
    }

    func testLiftFoldsAndUnfoldsPaws() {
        let app = XCUIApplication()
        app.launch()

        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.50, dy: 0.53))
            .press(forDuration: 1.25)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit landing with articulated paws"
        frame.lifetime = .keepAlways
        add(frame)
        let completed = NSPredicate(format: "value == %@", "Animated, lift motion complete")
        expectation(for: completed, evaluatedWith: pet)
        waitForExpectations(timeout: 3)
        // Completion requires measured fold and unfold, not just a timer.
        XCTAssertEqual(pet.value as? String, "Animated, lift motion complete")
    }

    func testBodyTapWagsSkinnedTail() {
        let app = XCUIApplication()
        app.launchArguments.append("-disableAmbientPetMotion")
        app.launch()

        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let completed = NSPredicate(format: "value == %@", "Animated, tail motion complete")
        let settled = NSPredicate(format: "value == %@ OR value == %@",
                                  "Animated, tail motion complete",
                                  "Animated, tail motion finished")
        // A busy simulator can finish a clip before RealityKit exposes joint
        // motion. Retry the chest touch once, but require measured tail motion.
        for _ in 0..<2 where pet.value as? String != "Animated, tail motion complete" {
            pet.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.55))
                .press(forDuration: 0.1)
            _ = XCTWaiter.wait(for: [XCTNSPredicateExpectation(
                predicate: settled, object: pet
            )], timeout: 12)
            if XCTWaiter.wait(for: [XCTNSPredicateExpectation(
                predicate: completed, object: pet
            )], timeout: 1) == .completed { break }
        }
        XCTAssertEqual(pet.value as? String, "Animated, tail motion complete")
    }

    func testBodyTapTurnsHeadAndReturnsToIdle() {
        let app = XCUIApplication()
        app.launchArguments.append("-disableAmbientPetMotion")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Animated, reactions ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Body tap before"
        before.lifetime = .keepAlways
        add(before)
        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.55))
            .press(forDuration: 0.1)
        expectation(for: NSPredicate(format: "value == %@", "Body touched, head responded"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 3)
        let responding = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        responding.name = "Body tap head response"
        responding.lifetime = .keepAlways
        add(responding)
        expectation(for: NSPredicate(format: "value == %@", "Animated, tail motion complete"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Body tap recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testSideBodyTapTurnsHeadAndReturnsToIdle() {
        reviewIntegratedBodyTapAtAngle("-forestSpiritBodyTapAckSidePreview", label: "side")
    }

    func testQuarterBodyTapTurnsHeadAndReturnsToIdle() {
        reviewIntegratedBodyTapAtAngle("-forestSpiritBodyTapAckQuarterPreview", label: "quarter")
    }

    private func reviewIntegratedBodyTapAtAngle(_ angle: String, label: String) {
        let app = XCUIApplication()
        app.launchArguments += ["-disableAmbientPetMotion", angle]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Animated, reactions ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Integrated body tap \(label) before"
        before.lifetime = .keepAlways
        add(before)
        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.55))
            .press(forDuration: 0.1)
        expectation(for: NSPredicate(format: "value == %@", "Body touched, head responded"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 3)
        let responding = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        responding.name = "Integrated body tap \(label) head response"
        responding.lifetime = .keepAlways
        add(responding)
        expectation(for: NSPredicate(format: "value == %@", "Animated, tail motion complete"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Integrated body tap \(label) recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testTurnedTailTipTapWagsTailAndReturnsToIdle() {
        let app = XCUIApplication()
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let start = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.48))
        let end = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.77, dy: 0.48))
        start.press(forDuration: 0.1, thenDragTo: end)
        let heldGaze = NSPredicate(format: "value == %@", "Looking back, gaze held")
        expectation(for: heldGaze, evaluatedWith: pet)
        waitForExpectations(timeout: 5)

        Thread.sleep(forTimeInterval: 1.0)

        let turned = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        turned.name = "Forest Spirit exposed tail before touch"
        turned.lifetime = .keepAlways
        add(turned)
        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.36, dy: 0.64))
            .press(forDuration: 0.1)
        let heldResponse = NSPredicate(
            format: "value BEGINSWITH %@ OR value == %@",
            "Tail responded", "Animated, tail tip motion complete"
        )
        expectation(for: heldResponse, evaluatedWith: pet)
        waitForExpectations(timeout: 3)
        let reacting = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        reacting.name = "Forest Spirit tail response after tip touch"
        reacting.lifetime = .keepAlways
        add(reacting)
        let completed = NSPredicate(format: "value == %@", "Animated, tail tip motion complete")
        expectation(for: completed, evaluatedWith: pet)
        waitForExpectations(timeout: 4)
        XCTAssertEqual(pet.value as? String, "Animated, tail tip motion complete")
    }

    func testTurnedBackTapSettlesWithClosedEyesAndRecovers() {
        let app = XCUIApplication()
        app.launchArguments += ["-forestSpiritCuriousPreviewProbe", "-disableAmbientPetMotion",
                                "-forestSpiritBackPatTrace",
                                "-soundEnabled", "YES"]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)
        let start = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.48))
        let end = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.77, dy: 0.48))
        start.press(forDuration: 0.1, thenDragTo: end)
        let heldGaze = NSPredicate(format: "value == %@", "Looking back, gaze held")
        expectation(for: heldGaze, evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Forest Spirit exposed back before touch"
        before.lifetime = .keepAlways
        add(before)
        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.37, dy: 0.46))
            .press(forDuration: 0.1)
        Thread.sleep(forTimeInterval: 4.0)
        let trace = pet.value as? String ?? ""
        XCTAssertTrue(trace.contains("back:complete"), trace)
        for stage in ["back:started", "back:closed", "back:bowed", "back:recovered",
                      "back:complete"] {
            XCTAssertTrue(trace.contains(stage), trace)
        }
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Forest Spirit back pat recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
    }

    func testBackPatClosedEyeHoldIsInterruptedByBodyTap() {
        let app = XCUIApplication()
        app.launchArguments += ["-disableAmbientPetMotion",
                                "-forestSpiritTimedBackPatInterruptionProbe", "-soundEnabled", "YES"]
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        expectation(for: NSPredicate(format: "value == %@", "Animated, reactions ready"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.48))
            .press(forDuration: 0.1,
                   thenDragTo: pet.coordinate(withNormalizedOffset: CGVector(dx: 0.77, dy: 0.48)))
        expectation(for: NSPredicate(format: "value == %@", "Looking back, gaze held"),
                    evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.37, dy: 0.46))
            .press(forDuration: 0.1)
        // XCTest can take longer than the two-second clip to return from press.
        // The app schedules a real controller body touch during the hold and
        // records each stage in a persistent Debug accessibility value.
        Thread.sleep(forTimeInterval: 4.0)
        let trace = pet.value as? String ?? ""
        XCTAssertTrue(trace.contains("body:complete"), trace)
        for stage in ["back:started", "back:closed", "back:bowed", "probe:zone:body",
                      "back:interrupted", "body:started", "body:complete"] {
            XCTAssertTrue(trace.contains(stage), trace)
        }
        XCTAssertFalse(trace.contains("back:complete"), trace)
        let interrupted = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        interrupted.name = "Forest Spirit back pat interrupted by body touch"
        interrupted.lifetime = .keepAlways
        add(interrupted)
    }

    func testOppositeTurnTailTipKeepsHeldGaze() {
        let app = XCUIApplication()
        app.launchArguments.append("-disableAmbientPetMotion")
        app.launch()
        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let start = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.55, dy: 0.48))
        let end = pet.coordinate(withNormalizedOffset: CGVector(dx: 0.23, dy: 0.48))
        start.press(forDuration: 0.1, thenDragTo: end)
        let heldGaze = NSPredicate(format: "value == %@", "Looking back, gaze held")
        expectation(for: heldGaze, evaluatedWith: pet)
        waitForExpectations(timeout: 5)
        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Forest Spirit opposite exposed tail before touch"
        before.lifetime = .keepAlways
        add(before)

        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.58, dy: 0.60))
            .press(forDuration: 0.1)
        let heldResponse = NSPredicate(format: "value == %@", "Tail responded, gaze held")
        expectation(for: heldResponse, evaluatedWith: pet)
        waitForExpectations(timeout: 3)
        let reacting = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        reacting.name = "Forest Spirit opposite tail response"
        reacting.lifetime = .keepAlways
        add(reacting)
        let completed = NSPredicate(format: "value == %@", "Animated, tail tip motion complete")
        expectation(for: completed, evaluatedWith: pet)
        waitForExpectations(timeout: 4)
    }

    func testEarTipTapMovesEarsAndReturnsToIdle() {
        let app = XCUIApplication()
        app.launchArguments = ["-soundEnabled", "YES", "-disableAmbientPetMotion"]
        app.launch()

        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Forest Spirit before ear touch"
        before.lifetime = .keepAlways
        add(before)

        let completed = NSPredicate(format: "value == %@", "Animated, ear motion complete")
        for _ in 0..<2 where pet.value as? String != "Animated, ear motion complete" {
            pet.coordinate(withNormalizedOffset: CGVector(dx: 0.55, dy: 0.35))
                .press(forDuration: 0.1)
            if XCTWaiter.wait(for: [XCTNSPredicateExpectation(
                predicate: completed, object: pet
            )], timeout: 6) == .completed { break }
        }
        XCTAssertEqual(pet.value as? String, "Animated, ear motion complete")
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit ear tip touch"
        frame.lifetime = .keepAlways
        add(frame)
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 7)
    }

    func testEarTipTapAtQuarterViewMovesEarsAndReturnsToIdle() {
        reviewEarTipTouch(at: "quarter", launchArgument: "-forestSpiritLookAroundQuarterPreview")
    }

    func testEarTipTapAtSideViewMovesEarsAndReturnsToIdle() {
        reviewEarTipTouch(at: "side", launchArgument: "-forestSpiritLookAroundSidePreview")
    }

    private func reviewEarTipTouch(at view: String, launchArgument: String) {
        let app = XCUIApplication()
        app.launchArguments = ["-soundEnabled", "YES", "-disableAmbientPetMotion",
                               launchArgument]
        app.launch()

        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let before = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        before.name = "Forest Spirit \(view) ear touch before"
        before.lifetime = .keepAlways
        add(before)

        pet.coordinate(withNormalizedOffset: CGVector(dx: 0.55, dy: 0.35))
            .press(forDuration: 0.1)
        Thread.sleep(forTimeInterval: 0.35)
        let reacting = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        reacting.name = "Forest Spirit \(view) ear touch reacting"
        reacting.lifetime = .keepAlways
        add(reacting)

        let completed = NSPredicate(format: "value == %@", "Animated, ear motion complete")
        expectation(for: completed, evaluatedWith: pet)
        waitForExpectations(timeout: 6)
        let recovered = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        recovered.name = "Forest Spirit \(view) ear touch recovered"
        recovered.lifetime = .keepAlways
        add(recovered)
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 7)
    }

    func testIdlePetNodsWithoutTouch() {
        let app = XCUIApplication()
        app.launch()

        let pet = app.otherElements["realForestSpirit"]
        XCTAssertTrue(pet.waitForExistence(timeout: 15))
        let ready = NSPredicate(format: "value == %@", "Animated, reactions ready")
        expectation(for: ready, evaluatedWith: pet)
        waitForExpectations(timeout: 20)

        let moved = NSPredicate(format: "value == %@", "Nodding, head moved")
        expectation(for: moved, evaluatedWith: pet)
        waitForExpectations(timeout: 25)
        let frame = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        frame.name = "Forest Spirit autonomous nod"
        frame.lifetime = .keepAlways
        add(frame)
    }

    func testSettingsPersistAfterRelaunch() {
        let app = XCUIApplication()
        app.launchArguments.append("-disableAmbientPetMotion")
        app.launch()

        let settingsButton = app.buttons["Settings"]
        XCTAssertTrue(settingsButton.waitForExistence(timeout: 5))
        settingsButton.tap()

        let soundSwitch = app.switches["Sound"]
        // RealityKit can briefly consume a synthesized tap while the scene
        // finishes becoming idle. Retry opening the sheet once, then assert.
        if !soundSwitch.waitForExistence(timeout: 3) { settingsButton.tap() }
        let hapticsSwitch = app.switches["Haptics"]
        XCTAssertTrue(soundSwitch.waitForExistence(timeout: 5))
        XCTAssertTrue(hapticsSwitch.exists)

        let original = soundSwitch.value as? String
        // XCTest exposes the full Form row as the Switch frame. Its center
        // misses the actual UISwitch at the trailing edge.
        let soundControl = soundSwitch.coordinate(
            withNormalizedOffset: CGVector(dx: 0.91, dy: 0.5))
        soundControl.tap()
        let updatedSwitch = app.switches["Sound"]
        XCTAssertTrue(updatedSwitch.waitForExistence(timeout: 5), app.debugDescription)
        let changedValue = NSPredicate(format: "value != %@", original ?? "")
        if XCTWaiter.wait(for: [XCTNSPredicateExpectation(
            predicate: changedValue, object: updatedSwitch
        )], timeout: 2) != .completed {
            soundControl.tap()
        }
        XCTAssertEqual(XCTWaiter.wait(for: [XCTNSPredicateExpectation(
            predicate: changedValue, object: updatedSwitch
        )], timeout: 5), .completed)
        let changed = updatedSwitch.value as? String
        XCTAssertNotEqual(original, changed)

        app.buttons["Done"].tap()
        app.terminate()
        app.launch()
        XCTAssertTrue(settingsButton.waitForExistence(timeout: 5))
        settingsButton.tap()
        if !app.switches["Sound"].waitForExistence(timeout: 3) { settingsButton.tap() }
        let restoredValue = NSPredicate(format: "value == %@", changed ?? "")
        XCTAssertEqual(XCTWaiter.wait(for: [XCTNSPredicateExpectation(
            predicate: restoredValue, object: app.switches["Sound"]
        )], timeout: 5), .completed)
        XCTAssertEqual(app.switches["Sound"].value as? String, changed)

        // Restore the previous preference for later manual checks.
        let restore = app.switches["Sound"]
        let restoreControl = restore.coordinate(
            withNormalizedOffset: CGVector(dx: 0.91, dy: 0.5))
        restoreControl.tap()
        let originalValue = NSPredicate(format: "value == %@", original ?? "")
        if XCTWaiter.wait(for: [XCTNSPredicateExpectation(
            predicate: originalValue, object: restore
        )], timeout: 2) != .completed {
            restoreControl.tap()
        }
        XCTAssertEqual(XCTWaiter.wait(for: [XCTNSPredicateExpectation(
            predicate: originalValue, object: restore
        )], timeout: 5), .completed)
    }

    func testCompanionTonePersistsAndCanResetWithoutChangingPet() {
        let app = XCUIApplication()
        app.launchEnvironment["WILDBOUND_TEST_RUN_ID"] = UUID().uuidString
        app.launch()
        XCTAssertTrue(app.otherElements["realForestSpirit"].waitForExistence(timeout: 15))
        let tones = app.segmentedControls["personaTonePicker"]
        for _ in 0..<3 where !tones.exists {
            app.buttons["Settings"].tap()
            _ = tones.waitForExistence(timeout: 3)
        }
        XCTAssertTrue(tones.exists, app.debugDescription)
        tones.buttons["Warm"].tap()
        XCTAssertTrue(app.staticTexts["Persona version 2"].waitForExistence(timeout: 5))
        app.buttons["Done"].tap()
        app.terminate()
        app.launch()
        XCTAssertTrue(app.otherElements["realForestSpirit"].waitForExistence(timeout: 15))
        let reloaded = app.segmentedControls["personaTonePicker"]
        for _ in 0..<3 where !reloaded.exists {
            app.buttons["Settings"].tap()
            _ = reloaded.waitForExistence(timeout: 3)
        }
        XCTAssertTrue(reloaded.exists, app.debugDescription)
        XCTAssertTrue(reloaded.buttons["Warm"].isSelected)
        app.buttons["resetPersonaButton"].tap()
        XCTAssertTrue(reloaded.buttons["Quiet"].isSelected)
        XCTAssertTrue(app.staticTexts["Persona version 3"].waitForExistence(timeout: 5))
    }

    func testCompanionInitiativeDefaultsQuietAndPersistsForSamePet() {
        let app = XCUIApplication()
        app.launchEnvironment["WILDBOUND_TEST_RUN_ID"] = UUID().uuidString
        app.launch()
        XCTAssertTrue(app.otherElements["realForestSpirit"].waitForExistence(timeout: 15))
        app.buttons["Settings"].tap()
        let initiative = app.segmentedControls["companionInitiativePicker"]
        XCTAssertTrue(initiative.waitForExistence(timeout: 5), app.debugDescription)
        XCTAssertTrue(initiative.buttons["Quiet"].isSelected)
        initiative.buttons["Occasional"].tap()
        XCTAssertTrue(app.staticTexts["Persona version 2"].waitForExistence(timeout: 5))
        app.buttons["Done"].tap()
        app.terminate()
        app.launch()
        XCTAssertTrue(app.otherElements["realForestSpirit"].waitForExistence(timeout: 15))
        app.buttons["Settings"].tap()
        XCTAssertTrue(app.segmentedControls["companionInitiativePicker"]
            .buttons["Occasional"].isSelected)
        XCTAssertTrue(app.staticTexts["Persona version 2"].exists)
    }

    func testPilotSummaryExportRequiresLocalVisitHistory() {
        let app = XCUIApplication()
        app.launchEnvironment["WILDBOUND_TEST_RUN_ID"] = UUID().uuidString
        app.launch()
        XCTAssertTrue(app.otherElements["realForestSpirit"].waitForExistence(timeout: 15))
        app.buttons["Settings"].tap()
        let historySwitch = app.switches["visitHistoryToggle"]
        XCTAssertTrue(historySwitch.waitForExistence(timeout: 5))
        // SwiftUI exposes the whole Form row as a Switch and nests the actual
        // 63 pt control inside it; tapping the row center does not toggle it.
        let switchControl = historySwitch.descendants(matching: .switch).element(boundBy: 0)
        XCTAssertTrue(switchControl.exists)
        if historySwitch.value as? String == "0" {
            switchControl.tap()
        }
        let enabled = NSPredicate(format: "value == %@", "1")
        XCTAssertEqual(XCTWaiter.wait(for: [XCTNSPredicateExpectation(
            predicate: enabled, object: historySwitch
        )], timeout: 5), .completed)
        app.swipeUp()
        XCTAssertTrue(app.descendants(matching: .any)["exportPilotSummary"]
            .waitForExistence(timeout: 5), app.debugDescription)
        // Enabling history inserts the export row and changes the Form layout.
        // Reopen Settings to tap a fresh switch frame rather than the old row.
        app.buttons["Done"].tap()
        app.buttons["Settings"].tap()
        let disabled = NSPredicate(format: "value == %@", "0")
        // The export row changes the Form layout. Reopen Settings and
        // reacquire the nested switch if a tap leaves the value unchanged.
        for attempt in 0..<3 {
            let currentSwitch = app.switches["visitHistoryToggle"]
            XCTAssertTrue(currentSwitch.waitForExistence(timeout: 5))
            if currentSwitch.value as? String == "0" { break }
            let control = currentSwitch.descendants(matching: .switch)
                .element(boundBy: 0)
            XCTAssertTrue(control.exists)
            for _ in 0..<3 {
                let midY = control.frame.midY
                if (180...680).contains(midY), control.isHittable { break }
                if midY > 680 { app.swipeUp() } else { app.swipeDown() }
            }
            if control.isHittable { control.tap() }
            if XCTWaiter.wait(for: [XCTNSPredicateExpectation(
                predicate: disabled, object: currentSwitch
            )], timeout: 3) == .completed { break }
            if attempt < 2 {
                app.buttons["Done"].tap()
                app.buttons["Settings"].tap()
            }
        }
        XCTAssertEqual(app.switches["visitHistoryToggle"].value as? String,
                       "0", app.debugDescription)
        app.swipeUp()
        let export = app.descendants(matching: .any)["exportPilotSummary"]
        let hidden = NSPredicate(format: "exists == false")
        XCTAssertEqual(XCTWaiter.wait(for: [XCTNSPredicateExpectation(
            predicate: hidden, object: export
        )], timeout: 5), .completed)
    }

    func testDeletingCompanionSurvivesRelaunchUntilUserStartsAgain() {
        let app = XCUIApplication()
        app.launchEnvironment["WILDBOUND_TEST_RUN_ID"] = UUID().uuidString
        app.launch()
        XCTAssertTrue(app.otherElements["realForestSpirit"].waitForExistence(timeout: 15))
        app.buttons["Settings"].tap()
        app.swipeUp()
        let deleteButton = app.buttons["deleteCompanionData"]
        XCTAssertTrue(deleteButton.waitForExistence(timeout: 5), app.debugDescription)
        deleteButton.tap()
        app.buttons["Delete companion data"].tap()
        XCTAssertTrue(app.staticTexts["companionDeletedTitle"].waitForExistence(timeout: 5))
        XCTAssertFalse(app.otherElements["realForestSpirit"].isHittable)
        app.terminate()
        app.launch()
        XCTAssertTrue(app.staticTexts["companionDeletedTitle"].waitForExistence(timeout: 5))
        app.buttons["startNewCompanion"].tap()
        XCTAssertTrue(app.otherElements["realForestSpirit"].waitForExistence(timeout: 15))
    }

    func testLocalVisitHistoryCanBeTurnedOffWithoutRemovingPet() {
        let app = XCUIApplication()
        app.launchEnvironment["WILDBOUND_TEST_RUN_ID"] = UUID().uuidString
        app.launch()
        XCTAssertTrue(app.otherElements["realForestSpirit"].waitForExistence(timeout: 15))
        app.buttons["Settings"].tap()
        let visitSwitch = app.switches["visitHistoryToggle"]
        XCTAssertTrue(visitSwitch.waitForExistence(timeout: 5))
        let switchControl = visitSwitch.descendants(matching: .switch).element(boundBy: 0)
        XCTAssertTrue(switchControl.exists)
        if visitSwitch.value as? String != "1" {
            switchControl.tap()
            let enabled = NSPredicate(format: "value == %@", "1")
            XCTAssertEqual(XCTWaiter.wait(for: [XCTNSPredicateExpectation(
                predicate: enabled, object: visitSwitch
            )], timeout: 5), .completed)
            // Enabling history adds an export row. Reopen the Form before
            // testing the off control so the nested switch has a fresh frame.
            app.buttons["Done"].tap()
            app.buttons["Settings"].tap()
        }
        let enabledSwitch = app.switches["visitHistoryToggle"]
        XCTAssertEqual(enabledSwitch.value as? String, "1")
        let offControl = enabledSwitch.descendants(matching: .switch).element(boundBy: 0)
        XCTAssertTrue(offControl.exists)
        // The export row pushes the switch below the visible Form viewport.
        // Scroll it into view before dragging the nested control to off.
        for _ in 0..<3 where offControl.frame.midY > app.frame.height * 0.75 {
            app.swipeUp()
        }
        offControl.tap()
        let disabled = NSPredicate(format: "value == %@", "0")
        XCTAssertEqual(XCTWaiter.wait(for: [XCTNSPredicateExpectation(
            predicate: disabled, object: enabledSwitch
        )], timeout: 5), .completed)
        app.buttons["Done"].tap()
        app.terminate()
        app.launch()
        XCTAssertTrue(app.otherElements["realForestSpirit"].waitForExistence(timeout: 15))
        app.buttons["Settings"].tap()
        let persistedOff = app.switches["visitHistoryToggle"]
        XCTAssertTrue(persistedOff.waitForExistence(timeout: 5))
        XCTAssertEqual(persistedOff.value as? String, "0")
        app.switches["visitHistoryToggle"].descendants(matching: .switch)
            .element(boundBy: 0).tap()
        // Restore the shared test preference.
    }

    func testCompanionOutingCanResumeAndCancelWithoutFakeActivity() {
        let app = XCUIApplication()
        app.launchEnvironment["WILDBOUND_TEST_RUN_ID"] = UUID().uuidString
        app.launch()
        app.buttons["Adventure journal"].tap()
        let begin = app.buttons["beginOuting"]
        XCTAssertTrue(begin.waitForExistence(timeout: 5))
        begin.tap()
        XCTAssertTrue(app.buttons["finishOuting"].waitForExistence(timeout: 5))
        app.buttons["Done"].tap()
        app.buttons["Adventure journal"].tap()
        XCTAssertTrue(app.buttons["finishOuting"].waitForExistence(timeout: 5))
        app.buttons["cancelOuting"].tap()
        XCTAssertTrue(app.buttons["beginOuting"].waitForExistence(timeout: 5))
        XCTAssertFalse(app.staticTexts["Adventure saved"].exists)
    }
}

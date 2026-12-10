import XCTest
@testable import WildboundApp

final class InteractionStateMachineTests: XCTestCase {
    func testFaceMaterialSlotUsesNameAcrossUSDMeshOrders() {
        let face = "WB_Forest_Spirit_face_material"
        let body = "WB_mobile_nearest_surface_material"
        XCTAssertEqual(PetFaceMaterialSlot.index(names: [face, body],
                                                 resource: "ForestSpirit"), 0)
        XCTAssertEqual(PetFaceMaterialSlot.index(names: [body, face],
                                                 resource: "ForestSpiritGreetBowMainPreview"), 1)
        XCTAssertEqual(PetFaceMaterialSlot.index(names: [body, face, "Mouth material"],
                                                 resource: "ForestSpiritMouthPanelPreview"), 1)
    }

    func testFaceMaterialSlotFailsClosedForUnknownUnnamedImport() {
        XCTAssertEqual(PetFaceMaterialSlot.index(names: [nil, nil],
                                                 resource: "ForestSpirit"), 0)
        XCTAssertEqual(PetFaceMaterialSlot.index(names: [nil, nil],
                                                 resource: "ForestSpiritGreetBowMainPreview"), 1)
        XCTAssertEqual(PetFaceMaterialSlot.index(names: [nil, nil],
                                                 resource: "ForestSpiritFaceClosedPreview"), 1)
        XCTAssertEqual(PetFaceMaterialSlot.index(names: [nil, nil, nil],
                                                 resource: "ForestSpiritMouthMotionPreview"), 2)
        XCTAssertNil(PetFaceMaterialSlot.index(names: [nil, nil],
                                               resource: "UnexpectedPreview"))
        XCTAssertNil(PetFaceMaterialSlot.index(names: ["face A", "face B"],
                                               resource: "UnexpectedPreview"))
        XCTAssertNil(PetFaceMaterialSlot.index(names: ["face A", "face B"],
                                               resource: "ForestSpirit"))
    }

    func testPetAndReleaseReturnsToIdle() {
        var machine = InteractionStateMachine()
        XCTAssertEqual(machine.send(.look), .attentive)
        XCTAssertEqual(machine.send(.beginPet), .petting)
        XCTAssertEqual(machine.send(.release), .recovering)
        XCTAssertEqual(machine.send(.recoverFinished), .idle)
    }

    func testHoldOverridesPetButPetCannotOverrideHold() {
        var machine = InteractionStateMachine()
        XCTAssertEqual(machine.send(.beginPet), .petting)
        XCTAssertEqual(machine.send(.beginHold), .held)
        XCTAssertEqual(machine.send(.beginPet), .held)
        XCTAssertEqual(machine.send(.poke), .held)
        XCTAssertEqual(machine.send(.cancel), .recovering)
        XCTAssertEqual(machine.send(.recoverFinished), .idle)
    }

    func testPokeCanBeInterruptedByPet() {
        var machine = InteractionStateMachine()
        XCTAssertEqual(machine.send(.poke), .poked)
        XCTAssertEqual(machine.send(.beginPet), .petting)
        XCTAssertEqual(machine.send(.release), .recovering)
        XCTAssertEqual(machine.send(.recoverFinished), .idle)
    }

    func testRecoveryDoesNotEndActiveGesture() {
        var machine = InteractionStateMachine()
        XCTAssertEqual(machine.send(.beginHold), .held)
        XCTAssertEqual(machine.send(.recoverFinished), .held)
        XCTAssertEqual(machine.send(.look), .held)
    }

    func testPetGestureSeparatesRotationFromStroking() {
        let start = CGPoint(x: 100, y: 100)
        XCTAssertEqual(PetGestureIntent.classify(from: start, to: CGPoint(x: 109, y: 104)), .pending)
        XCTAssertEqual(PetGestureIntent.classify(from: start, to: CGPoint(x: 130, y: 106)), .turn)
        XCTAssertEqual(PetGestureIntent.classify(from: start, to: CGPoint(x: 106, y: 130)), .stroke)
    }

    func testJointMotionSamplingCoversLatePoseWithoutSamplingAfterClip() {
        // The ear clip holds its second pose near the end; a short fixed window
        // can miss movement when RealityKit starts late on a loaded simulator.
        for duration in [0.70, 43.0 / 30.0] {
            let offsets = PetJointMotionSampling.offsets(clipDuration: duration)
            XCTAssertGreaterThan(offsets.count, 3)
            XCTAssertGreaterThanOrEqual(offsets.last ?? 0, duration - 0.12)
            XCTAssertLessThan(offsets.last ?? .infinity, duration)
            XCTAssertTrue(zip(offsets, offsets.dropFirst()).allSatisfy { pair in
                pair.1 - pair.0 <= 0.081
            })
        }
    }

    func testEarTouchZoneUsesProjectedPetFrame() {
        let frame = CGRect(x: 20, y: 100, width: 200, height: 300)
        XCTAssertEqual(PetTouchZone.classify(CGPoint(x: 190, y: 140), in: frame), .earTip)
        XCTAssertEqual(PetTouchZone.classify(CGPoint(x: 50, y: 140), in: frame), .earTip)
        XCTAssertEqual(PetTouchZone.classify(CGPoint(x: 120, y: 250), in: frame), .head)
        XCTAssertEqual(PetTouchZone.classify(CGPoint(x: 120, y: 140), in: frame), .body)
        XCTAssertEqual(PetTouchZone.classify(CGPoint(x: 120, y: 140), in: .zero), .body)
    }

    func testHeadStrokeZoneStaysSeparateFromEarsAndBody() {
        let frame = CGRect(x: 20, y: 100, width: 200, height: 300)
        XCTAssertEqual(PetTouchZone.classify(CGPoint(x: 120, y: 235), in: frame), .head)
        XCTAssertEqual(PetTouchZone.classify(CGPoint(x: 120, y: 285), in: frame), .body)
        XCTAssertEqual(PetTouchZone.classify(CGPoint(x: 50, y: 140), in: frame), .earTip)
    }

    func testTailTouchRequiresExposedProjectedTip() {
        let frame = CGRect(x: 20, y: 100, width: 200, height: 300)
        XCTAssertEqual(PetTouchZone.classify(
            CGPoint(x: 49, y: 310), in: frame,
            projectedTailTip: CGPoint(x: 48, y: 310)
        ), .tailTip)
        XCTAssertEqual(PetTouchZone.classify(
            CGPoint(x: 55, y: 310), in: frame,
            projectedTailTip: CGPoint(x: 120, y: 310)
        ), .body)
        XCTAssertEqual(PetTouchZone.classify(
            CGPoint(x: 170, y: 150), in: frame,
            projectedTailTip: CGPoint(x: 170, y: 150)
        ), .earTip)
        XCTAssertEqual(PetTouchZone.classify(
            CGPoint(x: 48, y: 310), in: .zero,
            projectedTailTip: CGPoint(x: 48, y: 310)
        ), .body)
    }

    func testBackTouchRequiresTurnedProjectedSurfaceAndKeepsAdjacentZones() {
        let frame = CGRect(x: 20, y: 100, width: 200, height: 300)
        let surface = CGPoint(x: 115, y: 260)
        XCTAssertEqual(PetTouchZone.classify(surface, in: frame), .head)
        XCTAssertEqual(PetTouchZone.classify(surface, in: frame,
                                            projectedBack: surface), .back)
        XCTAssertEqual(PetTouchZone.classify(CGPoint(x: 185, y: 260), in: frame,
                                            projectedBack: surface), .head)
        XCTAssertEqual(PetTouchZone.classify(CGPoint(x: 48, y: 310), in: frame,
                                            projectedTailTip: CGPoint(x: 48, y: 310),
                                            projectedBack: surface), .tailTip)
        XCTAssertEqual(PetTouchZone.classify(CGPoint(x: 50, y: 140), in: frame,
                                            projectedBack: surface), .earTip)
    }

    func testPawTipRequiresProjectedLowerBodyAndKeepsChestTap() {
        let frame = CGRect(x: 20, y: 100, width: 200, height: 300)
        let paw = CGPoint(x: 155, y: 370)
        XCTAssertEqual(PetTouchZone.classify(paw, in: frame), .body)
        XCTAssertEqual(PetTouchZone.classify(
            paw, in: frame, projectedPawTip: paw
        ), .pawTip)
        XCTAssertEqual(PetTouchZone.classify(
            CGPoint(x: 120, y: 340), in: frame, projectedPawTip: paw
        ), .body)
        XCTAssertEqual(PetTouchZone.classify(
            CGPoint(x: 60, y: 200), in: frame,
            projectedPawTip: CGPoint(x: 60, y: 200)
        ), .body)
    }

    func testEarTouchMotionIsBundled() {
        XCTAssertNotNil(Bundle.main.url(forResource: "ForestSpiritEarTouch", withExtension: "usdz"))
    }

    func testTailTouchMotionIsBundled() {
        XCTAssertNotNil(Bundle.main.url(forResource: "ForestSpiritTailTouch", withExtension: "usdz"))
        for side in ["Left", "Right"] {
            XCTAssertNotNil(Bundle.main.url(forResource: "ForestSpiritTailTouchHeld" + side,
                                            withExtension: "usdz"))
        }
    }

    func testCoreHapticCuesGiveLiftDurationAndLandingWeight() {
        let pet = PetHapticMoment.pet.cues
        let lift = PetHapticMoment.lift.cues
        let land = PetHapticMoment.land.cues
        let purr = PetHapticMoment.purr.cues
        XCTAssertEqual(pet.count, 1)
        XCTAssertEqual(lift.count, 2)
        XCTAssertEqual(lift[0].kind, .continuous)
        XCTAssertGreaterThan(lift[0].duration, 0.2)
        XCTAssertEqual(land.count, 2)
        XCTAssertGreaterThan(land[0].intensity, lift[0].intensity)
        XCTAssertGreaterThan(land[1].time, land[0].time)
        XCTAssertLessThan(pet[0].intensity, land[0].intensity)
        XCTAssertEqual(purr.count, 2)
        XCTAssertTrue(purr.allSatisfy { $0.kind == .continuous && $0.intensity < pet[0].intensity })
        XCTAssertNotNil(Bundle.main.url(forResource: "purr", withExtension: "wav"))
    }

    func testGroundingShadowFitsPetAndSitsBelowPaws() {
        let scale: Float = 1.05 / 1.003
        let boundsBottomY = -1.003 * scale * 0.5
        let shadowY = GroundingShadowLayout.groundY(verticalExtent: 1.003, modelScale: scale)
        let diameter = GroundingShadowLayout.diameter(horizontalExtent: 0.773,
                                                       modelScale: scale)
        XCTAssertLessThan(shadowY, boundsBottomY)
        XCTAssertGreaterThan(boundsBottomY - shadowY, 0.30)
        XCTAssertLessThan(boundsBottomY - shadowY, 0.40)
        XCTAssertGreaterThan(diameter, 0.75)
        XCTAssertLessThan(diameter, 1.0)
    }

    func testAmbientMotionVariesWithoutRepeatingTheShakeEveryTime() {
        XCTAssertEqual(AmbientPetMotion.clipName(forCompletedMotions: 0), "Nod")
        XCTAssertEqual(AmbientPetMotion.clipName(forCompletedMotions: 1), "LookAroundV1")
        XCTAssertEqual(AmbientPetMotion.clipName(forCompletedMotions: 2), "LookAroundV1")
        XCTAssertEqual(AmbientPetMotion.clipName(forCompletedMotions: 3), "Nod")
        XCTAssertGreaterThan(AmbientPetMotion.firstDelay, 10)
        XCTAssertGreaterThan(AmbientPetMotion.betweenMotions, AmbientPetMotion.firstDelay)
    }

    func testLookBackSelectsTheCounterTurnOnlyAfterAMeaningfulRotation() {
        XCTAssertNil(PetLookBackMotion.forRotation(from: 0, to: 0.10))
        XCTAssertEqual(PetLookBackMotion.forRotation(from: 0, to: 0.8), .right)
        XCTAssertEqual(PetLookBackMotion.forRotation(from: 0, to: -0.8), .left)
        XCTAssertNil(PetLookBackMotion.forRotation(from: 0, to: 2 * .pi))
        XCTAssertEqual(PetLookBackMotion.playbackSpeed, 0.70)
        XCTAssertGreaterThan(PetLookBackMotion.peakPauseTime, 1.4)
    }

    func testLookBackResourcesAreBundledWithTheApp() {
        for motion in PetLookBackMotion.allCases {
            XCTAssertNotNil(Bundle.main.url(forResource: motion.resourceName,
                                            withExtension: "usdz"), motion.resourceName)
        }
    }

    #if DEBUG
    func testPreviewMotionResourcesAreBundledWithTheApp() {
        XCTAssertEqual(Set(PetPreviewMotion.allCases.map(\.rawValue)),
                       Set(["CuriousLook", "EarFlick", "Listen", "WalkLoop_v6_baked",
                            "RaisePawV3", "BackPatV3", "HeadShake", "Sleepy", "GreetBow",
                            "BodyTapAck", "LookAroundV1"]))
        for motion in PetPreviewMotion.allCases {
            XCTAssertNotNil(Bundle.main.url(forResource: motion.resourceName,
                                            withExtension: "usdz"), motion.resourceName)
        }
    }
    #endif

    func testPetMotionSmoothingFollowsFrameTimeWithoutOvershooting() {
        let oneLongFrame = PetMotionSmoothing.step(current: 0, target: 1,
                                                   elapsed: 1 / 30, response: 0.045)
        let firstShortFrame = PetMotionSmoothing.step(current: 0, target: 1,
                                                      elapsed: 1 / 60, response: 0.045)
        let twoShortFrames = PetMotionSmoothing.step(current: firstShortFrame, target: 1,
                                                     elapsed: 1 / 60, response: 0.045)
        XCTAssertEqual(oneLongFrame, twoShortFrames, accuracy: 0.0001)
        XCTAssertGreaterThan(oneLongFrame, 0)
        XCTAssertLessThan(oneLongFrame, 1)
        XCTAssertLessThan(PetMotionSmoothing.step(current: 1, target: 0,
                                                  elapsed: 1 / 60, response: 0.045), 1)
        XCTAssertEqual(PetMotionSmoothing.step(current: 0.3, target: 1,
                                               elapsed: 0, response: 0.045), 0.3)
    }
}

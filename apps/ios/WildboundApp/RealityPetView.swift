import Combine
import RealityKit
import SwiftUI
import UIKit

enum PetGestureIntent: Equatable {
    case pending
    case turn
    case stroke

    static func classify(from start: CGPoint, to current: CGPoint) -> Self {
        let dx = current.x - start.x
        let dy = current.y - start.y
        guard hypot(dx, dy) > 12 else { return .pending }
        return abs(dx) > abs(dy) ? .turn : .stroke
    }
}

enum PetFaceMaterialSlot {
    static func index(names: [String?], resource: String) -> Int? {
        let matches = names.enumerated().compactMap { index, name -> Int? in
            let words = (name ?? "").lowercased().split { !$0.isLetter && !$0.isNumber }
            return words.contains("face") ? index : nil
        }
        if matches.count == 1 { return matches[0] }
        if matches.count > 1 { return nil }
        // Some RealityKit imports drop USD material names. Keep only the
        // reviewed, resource-specific fallback; an unknown import must not
        // receive the closed-eye atlas on its body material.
        switch (resource, names.count) {
        case ("ForestSpirit", 2), ("ForestSpiritFaceAtlasPreview", 2): return 0
        case ("ForestSpiritGreetBowMainPreview", 2),
             ("ForestSpiritFaceClosedPreview", 2): return 1
        case ("ForestSpiritMouthPanelPreview", 3): return 1
        case ("ForestSpiritMouthMotionPreview", 3): return 2
        case ("ForestSpiritMouthOpenStaticPreview", 3),
             ("ForestSpiritMouthOpenBakedPreview", 3): return 0
        default: break
        }
        return nil
    }
}

enum PetJointMotionSampling {
    static func offsets(clipDuration: TimeInterval) -> [TimeInterval] {
        Array(stride(from: 0.12, through: max(0.3, clipDuration) - 0.04, by: 0.08))
    }
}

enum PetTouchZone: Equatable {
    case earTip
    case tailTip
    case pawTip
    case back
    case head
    case body

    static func classify(_ point: CGPoint, in projectedPetFrame: CGRect,
                         projectedTailTip: CGPoint? = nil,
                         projectedPawTip: CGPoint? = nil,
                         projectedBack: CGPoint? = nil) -> Self {
        guard projectedPetFrame.width > 0, projectedPetFrame.height > 0 else { return .body }
        let x = (point.x - projectedPetFrame.minX) / projectedPetFrame.width
        let y = (point.y - projectedPetFrame.minY) / projectedPetFrame.height
        let overAnEar = (0...0.36).contains(x) || (0.64...1).contains(x)
        if overAnEar && (0...0.30).contains(y) { return .earTip }
        if let projectedTailTip {
            let tailX = (projectedTailTip.x - projectedPetFrame.minX) / projectedPetFrame.width
            let tailY = (projectedTailTip.y - projectedPetFrame.minY) / projectedPetFrame.height
            let visibleAtEdge = (0...0.45).contains(tailX) || (0.55...1).contains(tailX)
            let radius = max(22, min(48, projectedPetFrame.width * 0.18))
            if visibleAtEdge && (0.35...1).contains(tailY) &&
                hypot(point.x - projectedTailTip.x, point.y - projectedTailTip.y) <= radius {
                return .tailTip
            }
        }
        if let projectedBack {
            let backX = (projectedBack.x - projectedPetFrame.minX) / projectedPetFrame.width
            let backY = (projectedBack.y - projectedPetFrame.minY) / projectedPetFrame.height
            let radius = max(22, min(55, projectedPetFrame.width * 0.17))
            if (0.22...0.78).contains(backX) && (0.32...0.78).contains(backY) &&
                hypot(point.x - projectedBack.x, point.y - projectedBack.y) <= radius {
                return .back
            }
        }
        if let projectedPawTip {
            let pawY = (projectedPawTip.y - projectedPetFrame.minY) /
                projectedPetFrame.height
            let radius = max(18, min(30, projectedPetFrame.width * 0.10))
            if (0.68...1.0).contains(pawY) &&
                hypot(point.x - projectedPawTip.x, point.y - projectedPawTip.y) <= radius {
                return .pawTip
            }
        }
        if (0.30...0.90).contains(x) && (0.30...0.58).contains(y) {
            return .head
        }
        return .body
    }
}

enum GroundingShadowLayout {
    static func groundY(verticalExtent: Float, modelScale: Float) -> Float {
        // The USDZ rig's visual bounds sit above its rendered paws in RealityKit.
        // Calibrated against the four grounded paws in the iPhone simulator.
        -verticalExtent * modelScale * 0.5 - 0.35
    }

    static func diameter(horizontalExtent: Float, modelScale: Float) -> Float {
        max(0.45, horizontalExtent * modelScale * 1.05)
    }
}

enum AmbientPetMotion {
    static let firstDelay: TimeInterval = 18
    static let betweenMotions: TimeInterval = 22
    static let retryDelay: TimeInterval = 5

    static func clipName(forCompletedMotions count: Int) -> String {
        count.isMultiple(of: 3) ? "Nod" : "LookAroundV1"
    }
}

enum PetLookBackMotion: String, CaseIterable {
    case left = "LookBackLeft"
    case right = "LookBackRight"

    static let playbackSpeed: Float = 0.70
    static let peakPauseTime: TimeInterval = 1.6

    static func forRotation(from frontYaw: Float, to yaw: Float) -> Self? {
        let offset = atan2(sin(yaw - frontYaw), cos(yaw - frontYaw))
        guard abs(offset) >= 0.18 else { return nil }
        return offset > 0 ? .right : .left
    }

    var resourceName: String { "ForestSpirit" + rawValue }
}

#if DEBUG
enum PetPreviewMotion: String, CaseIterable {
    case curiousLook = "CuriousLook"
    case headShake = "HeadShake"
    case earFlick = "EarFlick"
    case listen = "Listen"
    case walkLoop = "WalkLoop_v6_baked"
    case raisePawV3 = "RaisePawV3"
    case backPatV3 = "BackPatV3"
    case sleepy = "Sleepy"
    case greetBow = "GreetBow"
    case bodyTapAck = "BodyTapAck"
    case lookAroundV1 = "LookAroundV1"

    var title: String {
        switch self {
        case .curiousLook: return "好奇"
        case .headShake: return "环顾"
        case .earFlick: return "摆耳"
        case .listen: return "聆听试稿"
        case .walkLoop: return "走路试稿"
        case .raisePawV3: return "抬爪试稿"
        case .backPatV3: return "背部轻拍试稿"
        case .sleepy: return "困倦试稿"
        case .greetBow: return "示好鞠躬试稿"
        case .bodyTapAck: return "身体回应试稿"
        case .lookAroundV1: return "环顾新稿"
        }
    }

    var resourceName: String {
        if self == .listen { return "ForestSpiritListenDirectionPreview" }
        return (self == .sleepy || self == .greetBow || self == .bodyTapAck)
            ? "ForestSpirit" + rawValue + "Preview" : "ForestSpirit" + rawValue
    }
}
#endif

enum PetMotionSmoothing {
    static func step(current: Float, target: Float, elapsed: Float, response: Float) -> Float {
        guard elapsed > 0 else { return current }
        let fraction = 1 - exp(-min(elapsed, 0.1) / max(response, 0.001))
        let value = current + (target - current) * fraction
        return abs(target - value) < 0.0005 ? target : value
    }
}

struct RealityPetView: UIViewRepresentable {
    let controller: RealityPetController

    func makeUIView(context: Context) -> ForestARView {
        let view = ForestARView(frame: .zero, cameraMode: .nonAR, automaticallyConfigureSession: false)
        view.controller = controller
        controller.configure(view)
        return view
    }

    func updateUIView(_ view: ForestARView, context: Context) {
        view.controller = controller
    }
}

final class ForestARView: ARView {
    weak var controller: RealityPetController?

    override func touchesBegan(_ touches: Set<UITouch>, with event: UIEvent?) {
        guard let point = touches.first?.location(in: self) else { return }
        controller?.touchBegan(point)
    }

    override func touchesMoved(_ touches: Set<UITouch>, with event: UIEvent?) {
        guard let point = touches.first?.location(in: self) else { return }
        controller?.touchMoved(point)
    }

    override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent?) {
        controller?.touchEnded()
    }

    override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent?) {
        controller?.cancelInteraction()
    }
}

@MainActor
final class RealityPetController: NSObject {
    var onPoke: ((PetTouchZone) -> Void)?
    private weak var view: ForestARView?
    private let anchor = AnchorEntity(world: .zero)
    private let turntable = Entity()
    private var pet: Entity?
    private var groundingShadow: ModelEntity?
    private var animationOwner: Entity?
    private var idlePlayback: AnimationPlaybackController?
    private var reactionPlayback: AnimationPlaybackController?
    private var petLeanAnimation: AnimationResource?
    private var liftInAnimation: AnimationResource?
    private var liftOutAnimation: AnimationResource?
    private var tailWagAnimation: AnimationResource?
    private var bodyTapAckAnimation: AnimationResource?
    private var tailTouchAnimation: AnimationResource?
    private var tailTouchHeldAnimations: [PetLookBackMotion: AnimationResource] = [:]
    private var earTouchAnimation: AnimationResource?
    private var curiousLookAnimation: AnimationResource?
    private var backPatAnimation: AnimationResource?
    private var nodAnimation: AnimationResource?
    private var lookAroundAnimation: AnimationResource?
    #if DEBUG
    private var mouthBlendShapeSetCount = 0
    private var mouthSampledPlayback: AnimationPlaybackController?
    private var mouthDrivenTimer: Timer?
    private var backPatTrace: [String] = []
    private var backPatTraceActive = false
    #endif
    private var lookBackAnimations: [PetLookBackMotion: AnimationResource] = [:]
    private var lookBackLoadRequests: [AnyCancellable] = []
    private var tailTouchHeldLoadRequests: [AnyCancellable] = []
    private var liftInPawsFolded = false
    private var liftOutPawsUnfolded = false
    private var motionLink: CADisplayLink?
    private var lastMotionTimestamp: CFTimeInterval = 0
    private var motionResponse: Float = 0.045
    private var displayedYaw: Float = 0
    private var displayedLift: Float = 0
    private var loadRequest: AnyCancellable?
    private var reactionLoadRequest: AnyCancellable?
    private var tailLoadRequest: AnyCancellable?
    private var bodyTapAckLoadRequest: AnyCancellable?
    private var tailTouchLoadRequest: AnyCancellable?
    private var earLoadRequest: AnyCancellable?
    private var curiousLoadRequest: AnyCancellable?
    private var backPatLoadRequest: AnyCancellable?
    private var liftLoadRequests: [AnyCancellable] = []
    private var ambientLoadRequests: [AnyCancellable] = []
    private var faceModel: ModelEntity?
    private var loadedResourceName = "ForestSpirit"
    private var openFaceTexture: PhysicallyBasedMaterial.Texture?
    private var closedFaceTexture: PhysicallyBasedMaterial.Texture?
    private var sleepyHalfFaceTexture: PhysicallyBasedMaterial.Texture?
    private var faceIsOpen = false
    private var blinkPreviewID = UUID()
    private var blinkWork: DispatchWorkItem?
    #if DEBUG
    private var previewAnimations: [PetPreviewMotion: AnimationResource] = [:]
    private var previewLoadRequests: [AnyCancellable] = []
    private var activePreviewMotion: PetPreviewMotion?
    private var mouthPanelModel: ModelEntity?
    private var mouthPanelNeutralTexture: PhysicallyBasedMaterial.Texture?
    private var mouthPanelSmileTexture: PhysicallyBasedMaterial.Texture?
    private var mouthPanelShowsSmile = true
    #endif
    private var ambientWork: DispatchWorkItem?
    private var ambientMotionCount = 0
    private var isAmbientReaction = false
    private var heldLookBackMotion: PetLookBackMotion?
    private var reactionID = UUID()
    private var interaction = InteractionStateMachine()
    private var touchStart: CGPoint?
    private var touchZone: PetTouchZone = .body
    private var previousTouch: CGPoint?
    private var holdWork: DispatchWorkItem?
    private var moved = false
    private var isTurning = false
    private var didStartStrokeReaction = false
    private var yaw: Float = 0
    private var frontYaw: Float = 0
    private var lift: Float = 0

    var reduceMotion = false {
        didSet {
            ambientWork?.cancel()
            blinkWork?.cancel()
            if reduceMotion {
                restoreOpenFace()
                stopReaction()
                stopMotionLink()
                displayedYaw = yaw
                displayedLift = lift
                applyDisplayTransform()
            }
            playIdleIfAllowed()
            if !reduceMotion {
                scheduleAmbientMotion()
                scheduleBlink()
            }
        }
    }

    func configure(_ view: ForestARView) {
        self.view = view
        view.isAccessibilityElement = true
        view.accessibilityIdentifier = "realForestSpirit"
        view.accessibilityLabel = "Loading real Forest Spirit"
        view.isOpaque = false
        view.backgroundColor = .clear
        view.environment.background = .color(.clear)
        anchor.addChild(turntable)
        view.scene.addAnchor(anchor)

        let camera = PerspectiveCamera()
        camera.look(at: .zero, from: [0, 0.42, 2.75], relativeTo: nil)
        anchor.addChild(camera)

        let key = DirectionalLight()
        key.light.intensity = 2_800
        key.look(at: .zero, from: [-1.8, 2.5, 2.2], relativeTo: nil)
        anchor.addChild(key)

        let fill = DirectionalLight()
        fill.light.intensity = 900
        fill.look(at: .zero, from: [1.8, 1.0, -1.2], relativeTo: nil)
        anchor.addChild(fill)

        loadPet()
    }

    private func loadPet() {
        #if DEBUG
        let arguments = ProcessInfo.processInfo.arguments
        let resource = arguments.contains("-forestSpiritGreetBowPreview")
            ? "ForestSpiritGreetBowMainPreview"
            : arguments.contains("-forestSpiritMouthPanelPreview") ||
            arguments.contains("-forestSpiritMouthPanelReactionPreview")
            ? "ForestSpiritMouthPanelPreview"
            : arguments.contains("-forestSpiritMouthManualOpenPreview")
            ? "ForestSpiritMouthMotionPreview"
            : arguments.contains("-forestSpiritMouthSampledPreview")
            ? "ForestSpiritMouthMotionPreview"
            : arguments.contains("-forestSpiritMouthDrivenPreview")
            ? "ForestSpiritMouthMotionPreview"
            : arguments.contains("-forestSpiritMouthOpenBakedPreview")
            ? "ForestSpiritMouthOpenBakedPreview"
            : arguments.contains("-forestSpiritMouthOpenStaticPreview")
            ? "ForestSpiritMouthOpenStaticPreview"
            : arguments.contains("-forestSpiritMouthMotionPreview")
            ? "ForestSpiritMouthMotionPreview"
            : arguments.contains("-forestSpiritV10ReferencePreview")
            ? "ForestSpiritV10ReferencePreview"
            : arguments.contains("-forestSpiritFaceClosedPreview")
            ? "ForestSpiritFaceClosedPreview"
            : arguments.contains("-forestSpiritFaceAtlasPreview") ||
              arguments.contains("-forestSpiritBlinkPreview")
                ? "ForestSpiritFaceAtlasPreview" : "ForestSpirit"
        #else
        let resource = "ForestSpirit"
        #endif
        guard let url = Bundle.main.url(forResource: resource, withExtension: "usdz") else {
            view?.accessibilityLabel = "Forest Spirit asset missing"
            view?.accessibilityValue = "Unavailable"
            return
        }
        loadRequest = Entity.loadAsync(contentsOf: url)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { [weak self] completion in
                if case let .failure(error) = completion {
                    self?.view?.accessibilityLabel = "Forest Spirit failed to load"
                    self?.view?.accessibilityValue = "Unavailable"
                    print("Forest Spirit USDZ load failed: \(error)")
                }
            }, receiveValue: { [weak self] loaded in
                self?.install(loaded, resourceName: resource)
            })
    }

    private func install(_ loaded: Entity, resourceName: String) {
        loadedResourceName = resourceName
        blinkWork?.cancel()
        blinkPreviewID = UUID()
        let bounds = loaded.visualBounds(relativeTo: loaded)
        let dimension = max(bounds.extents.x, bounds.extents.y, bounds.extents.z)
        guard dimension > 0 else {
            view?.accessibilityLabel = "Forest Spirit has empty bounds"
            view?.accessibilityValue = "Unavailable"
            return
        }
        let scale: Float = 1.05 / dimension
        loaded.position = -bounds.center
        turntable.scale = SIMD3(repeating: scale)
        turntable.addChild(loaded)
        installGroundingShadow(bounds: bounds, modelScale: scale)
        let hitVolume = Entity()
        hitVolume.name = "ForestSpiritTouchVolume"
        hitVolume.position = bounds.center
        hitVolume.components.set(CollisionComponent(shapes: [
            ShapeResource.generateBox(size: bounds.extents)
        ]))
        loaded.addChild(hitVolume)
        pet = loaded
        animationOwner = findAnimation(named: "HeroIdle", in: loaded)?.owner
        #if DEBUG
        if ProcessInfo.processInfo.arguments.contains(where: { $0.hasPrefix("-forestSpiritMouth") }) {
            mouthBlendShapeSetCount = 0
            inspectMouthBlendShapes(in: loaded)
            let names = animationOwner?.availableAnimations.compactMap(\.name) ?? []
            print("MOUTH_PREVIEW_ANIMATIONS \(names)")
        }
        #endif
        // The Blender character faces +X. Turn its face toward the camera.
        yaw = -.pi / 2 + 0.30
        frontYaw = yaw
        #if DEBUG
        if ProcessInfo.processInfo.arguments.contains("-forestSpiritSleepySidePreview") ||
            ProcessInfo.processInfo.arguments.contains("-forestSpiritListenSidePreview") ||
            ProcessInfo.processInfo.arguments.contains("-forestSpiritGreetBowSidePreview") ||
            ProcessInfo.processInfo.arguments.contains("-forestSpiritBodyTapAckSidePreview") ||
            ProcessInfo.processInfo.arguments.contains("-forestSpiritLookAroundSidePreview") {
            yaw += 1.05
        } else if ProcessInfo.processInfo.arguments.contains("-forestSpiritSleepyQuarterPreview") ||
                    ProcessInfo.processInfo.arguments.contains("-forestSpiritListenQuarterPreview") ||
                    ProcessInfo.processInfo.arguments.contains("-forestSpiritGreetBowQuarterPreview") ||
                    ProcessInfo.processInfo.arguments.contains("-forestSpiritBodyTapAckQuarterPreview") ||
                    ProcessInfo.processInfo.arguments.contains("-forestSpiritLookAroundQuarterPreview") {
            yaw += 0.40
        } else if ProcessInfo.processInfo.arguments.contains("-forestSpiritPawTouchQuarterPreview") {
            yaw += 0.40
        }
        #endif
        displayedYaw = yaw
        applyDisplayTransform()
        view?.accessibilityLabel = "Real Forest Spirit loaded"
        view?.accessibilityValue = animationOwner == nil ? "Static" : "Animated"
        #if DEBUG
        if !ProcessInfo.processInfo.arguments.contains("-forestSpiritMouthManualOpenPreview") &&
            !ProcessInfo.processInfo.arguments.contains("-forestSpiritMouthSampledPreview") {
            playIdleIfAllowed()
        }
        #else
        playIdleIfAllowed()
        #endif
        #if DEBUG
        if ProcessInfo.processInfo.arguments.contains("-forestSpiritMouthSampledPreview") {
            startMouthSampledPreview(in: loaded)
        }
        if ProcessInfo.processInfo.arguments.contains("-forestSpiritMouthDrivenPreview") {
            startMouthDrivenPreview(in: loaded)
        }
        #endif
        loadPetLean()
        loadLiftMotions()
        loadTailWag()
        loadBodyTapAck()
        loadTailTouch()
        loadEarTouch()
        loadCuriousLook()
        loadBackPat()
        loadAmbientMotions()
        loadLookBackMotions()
        faceModel = findFaceModel(in: loaded)
        if let faceMaterialIndex,
           let materials = faceModel?.model?.materials {
            openFaceTexture = (materials[faceMaterialIndex] as? PhysicallyBasedMaterial)?
                .baseColor.texture
        }
        faceIsOpen = openFaceTexture != nil
        loadClosedFaceMaterial()
        #if DEBUG
        loadPreviewMotions()
        if ProcessInfo.processInfo.arguments.contains("-forestSpiritMouthPanelPreview") ||
            ProcessInfo.processInfo.arguments.contains("-forestSpiritMouthPanelReactionPreview") {
            mouthPanelModel = findMouthPanelModel(in: loaded)
            if let texture = try? TextureResource.load(named: "ForestSpiritMouthPanelNeutralPreview") {
                mouthPanelNeutralTexture = .init(texture)
            }
            mouthPanelSmileTexture = (mouthPanelModel?.model?.materials[2] as? PhysicallyBasedMaterial)?
                .baseColor.texture
            mouthPanelShowsSmile = true
            if ProcessInfo.processInfo.arguments.contains("-forestSpiritMouthPanelReactionPreview") {
                setMouthPanelSmile(false)
            }
        }
        #endif
    }

    private func installGroundingShadow(bounds: BoundingBox, modelScale: Float) {
        guard let opacity = try? TextureResource.load(named: "ForestSpiritGroundShadow") else {
            print("Forest Spirit contact shadow texture is unavailable")
            return
        }
        var material = UnlitMaterial(color: UIColor(red: 0.025, green: 0.047, blue: 0.030, alpha: 1))
        material.blending = .transparent(opacity: .init(texture: .init(opacity)))
        let diameter = GroundingShadowLayout.diameter(
            horizontalExtent: max(bounds.extents.x, bounds.extents.z), modelScale: modelScale
        )
        let shadow = ModelEntity(mesh: .generatePlane(width: diameter, depth: diameter),
                                 materials: [material])
        shadow.name = "ForestSpiritGroundingShadow"
        shadow.position = [-0.14, GroundingShadowLayout.groundY(
            verticalExtent: bounds.extents.y, modelScale: modelScale
        ), 0]
        anchor.addChild(shadow)
        groundingShadow = shadow
    }

    private func loadPetLean() {
        guard let url = Bundle.main.url(forResource: "ForestSpiritPetLean", withExtension: "usdz") else {
            view?.accessibilityValue = "Touch reaction file missing"
            return
        }
        reactionLoadRequest = Entity.loadAsync(contentsOf: url)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { [weak self] completion in
                if case let .failure(error) = completion {
                    self?.view?.accessibilityValue = "Touch reaction failed to load"
                    print("Forest Spirit PetLean USDZ load failed: \(error)")
                }
            }, receiveValue: { [weak self] loaded in
                guard let self else { return }
                guard let clip = self.findAnimation(named: "PetLean", in: loaded)?.animation else {
                    self.view?.accessibilityValue = "Touch reaction animation missing"
                    print("Forest Spirit PetLean animation is unavailable")
                    return
                }
                self.petLeanAnimation = clip
                self.updateReadyStatus()
            })
    }

    private func loadLiftMotions() {
        for (name, file) in [("LiftIn", "ForestSpiritLiftIn"),
                             ("LiftOut", "ForestSpiritLiftOut")] {
            guard let url = Bundle.main.url(forResource: file, withExtension: "usdz") else {
                view?.accessibilityValue = "Lift motion file missing"
                continue
            }
            let request = Entity.loadAsync(contentsOf: url)
                .receive(on: DispatchQueue.main)
                .sink(receiveCompletion: { [weak self] completion in
                    if case let .failure(error) = completion {
                        self?.view?.accessibilityValue = "Lift motion failed to load"
                        print("Forest Spirit \(name) USDZ load failed: \(error)")
                    }
                }, receiveValue: { [weak self] loaded in
                    guard let self, let clip = self.findAnimation(named: name, in: loaded)?.animation else {
                        self?.view?.accessibilityValue = "Lift motion animation missing"
                        return
                    }
                    if name == "LiftIn" { self.liftInAnimation = clip }
                    else { self.liftOutAnimation = clip }
                    self.updateReadyStatus()
                })
            liftLoadRequests.append(request)
        }
    }

    private func loadTailWag() {
        guard let url = Bundle.main.url(forResource: "ForestSpiritTailWag", withExtension: "usdz") else {
            view?.accessibilityValue = "Tail motion file missing"
            return
        }
        tailLoadRequest = Entity.loadAsync(contentsOf: url)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { [weak self] completion in
                if case let .failure(error) = completion {
                    self?.view?.accessibilityValue = "Tail motion failed to load"
                    print("Forest Spirit TailWag USDZ load failed: \(error)")
                }
            }, receiveValue: { [weak self] loaded in
                guard let self, let clip = self.findAnimation(named: "TailWag", in: loaded)?.animation else {
                    self?.view?.accessibilityValue = "Tail motion animation missing"
                    return
                }
                self.tailWagAnimation = clip
                self.updateReadyStatus()
            })
    }

    private func loadBodyTapAck() {
        guard let url = Bundle.main.url(forResource: "ForestSpiritBodyTapAck", withExtension: "usdz") else {
            print("Forest Spirit BodyTapAck motion file is missing")
            return
        }
        bodyTapAckLoadRequest = Entity.loadAsync(contentsOf: url)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { completion in
                if case let .failure(error) = completion {
                    print("Forest Spirit BodyTapAck USDZ load failed: \(error)")
                }
            }, receiveValue: { [weak self] loaded in
                guard let self,
                      let clip = self.findAnimation(named: "BodyTapAck", in: loaded)?.animation else {
                    print("Forest Spirit BodyTapAck animation is unavailable")
                    return
                }
                self.bodyTapAckAnimation = clip
                self.updateReadyStatus()
            })
    }

    private func loadTailTouch() {
        guard let url = Bundle.main.url(forResource: "ForestSpiritTailTouch", withExtension: "usdz") else {
            print("Forest Spirit TailTouch motion file is missing")
            return
        }
        tailTouchLoadRequest = Entity.loadAsync(contentsOf: url)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { completion in
                if case let .failure(error) = completion {
                    print("Forest Spirit TailTouch USDZ load failed: \(error)")
                }
            }, receiveValue: { [weak self] loaded in
                guard let self,
                      let clip = self.findAnimation(named: "TailTouchV1", in: loaded)?.animation else {
                    print("Forest Spirit TailTouch animation is unavailable")
                    return
                }
                self.tailTouchAnimation = clip
                self.updateReadyStatus()
            })
        for motion in PetLookBackMotion.allCases {
            let name = "ForestSpiritTailTouchHeld" + (motion == .left ? "Left" : "Right")
            guard let heldURL = Bundle.main.url(forResource: name, withExtension: "usdz") else {
                print("Forest Spirit \(name) motion file is missing")
                continue
            }
            let request = Entity.loadAsync(contentsOf: heldURL)
                .receive(on: DispatchQueue.main)
                .sink(receiveCompletion: { completion in
                    if case let .failure(error) = completion {
                        print("Forest Spirit \(name) USDZ load failed: \(error)")
                    }
                }, receiveValue: { [weak self] loaded in
                    guard let self,
                          let clip = self.findAnimation(named: "TailTouchHeld" +
                                                        (motion == .left ? "Left" : "Right"),
                                                        in: loaded)?.animation else {
                        print("Forest Spirit \(name) animation is unavailable")
                        return
                    }
                    self.tailTouchHeldAnimations[motion] = clip
                    self.updateReadyStatus()
                })
            tailTouchHeldLoadRequests.append(request)
        }
    }

    private func loadEarTouch() {
        guard let url = Bundle.main.url(forResource: "ForestSpiritEarTouch", withExtension: "usdz") else {
            print("Forest Spirit EarTouch motion file is missing")
            return
        }
        earLoadRequest = Entity.loadAsync(contentsOf: url)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { completion in
                if case let .failure(error) = completion {
                    print("Forest Spirit EarTouch USDZ load failed: \(error)")
                }
            }, receiveValue: { [weak self] loaded in
                guard let self,
                      let clip = self.findAnimation(named: "EarTouch", in: loaded)?.animation else {
                    print("Forest Spirit EarTouch animation is unavailable")
                    return
                }
                self.earTouchAnimation = clip
                self.updateReadyStatus()
            })
    }

    private func loadCuriousLook() {
        guard let url = Bundle.main.url(forResource: "ForestSpiritCuriousLook", withExtension: "usdz") else {
            view?.accessibilityValue = "Curious motion file missing"
            return
        }
        curiousLoadRequest = Entity.loadAsync(contentsOf: url)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { [weak self] completion in
                if case let .failure(error) = completion {
                    self?.view?.accessibilityValue = "Curious motion failed to load"
                    print("Forest Spirit CuriousLook USDZ load failed: \(error)")
                }
            }, receiveValue: { [weak self] loaded in
                guard let self,
                      let clip = self.findAnimation(named: "CuriousLook", in: loaded)?.animation else {
                    self?.view?.accessibilityValue = "Curious motion animation missing"
                    return
                }
                self.curiousLookAnimation = clip
                self.updateReadyStatus()
            })
    }

    private func loadBackPat() {
        guard let url = Bundle.main.url(forResource: "ForestSpiritBackPatV3", withExtension: "usdz") else {
            print("Forest Spirit BackPatV3 motion file is missing")
            return
        }
        backPatLoadRequest = Entity.loadAsync(contentsOf: url)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { completion in
                if case let .failure(error) = completion {
                    print("Forest Spirit BackPatV3 USDZ load failed: \(error)")
                }
            }, receiveValue: { [weak self] loaded in
                guard let self,
                      let clip = self.findAnimation(named: "BackPatV3", in: loaded)?.animation else {
                    print("Forest Spirit BackPatV3 animation is unavailable")
                    return
                }
                self.backPatAnimation = clip
                self.updateReadyStatus()
            })
    }

    private func loadAmbientMotions() {
        for (name, file) in [("Nod", "ForestSpiritNod"),
                             ("LookAroundV1", "ForestSpiritLookAroundV1")] {
            guard let url = Bundle.main.url(forResource: file, withExtension: "usdz") else {
                print("Forest Spirit \(name) motion file is missing")
                continue
            }
            let request = Entity.loadAsync(contentsOf: url)
                .receive(on: DispatchQueue.main)
                .sink(receiveCompletion: { completion in
                    if case let .failure(error) = completion {
                        print("Forest Spirit \(name) USDZ load failed: \(error)")
                    }
                }, receiveValue: { [weak self] loaded in
                    guard let self, let clip = self.findAnimation(named: name, in: loaded)?.animation else {
                        print("Forest Spirit \(name) animation is unavailable")
                        return
                    }
                    if name == "Nod" { self.nodAnimation = clip }
                    else { self.lookAroundAnimation = clip }
                    self.scheduleAmbientMotion()
                })
            ambientLoadRequests.append(request)
        }
    }

    private func loadLookBackMotions() {
        for motion in PetLookBackMotion.allCases {
            guard let url = Bundle.main.url(forResource: motion.resourceName,
                                            withExtension: "usdz") else {
                print("Forest Spirit \(motion.rawValue) motion file is missing")
                continue
            }
            let request = Entity.loadAsync(contentsOf: url)
                .receive(on: DispatchQueue.main)
                .sink(receiveCompletion: { completion in
                    if case let .failure(error) = completion {
                        print("Forest Spirit \(motion.rawValue) USDZ load failed: \(error)")
                    }
                }, receiveValue: { [weak self] loaded in
                    guard let self,
                          let clip = self.findAnimation(named: motion.rawValue,
                                                        in: loaded)?.animation else {
                        print("Forest Spirit \(motion.rawValue) animation is unavailable")
                        return
                    }
                    self.lookBackAnimations[motion] = clip
                    self.updateReadyStatus()
                })
            lookBackLoadRequests.append(request)
        }
    }

    private func playLookBackAfterTurn() {
        guard !reduceMotion, interaction.state == .idle, touchStart == nil,
              reactionPlayback == nil,
              let motion = PetLookBackMotion.forRotation(from: frontYaw, to: yaw),
              let clip = lookBackAnimations[motion], let animationOwner else { return }
        ambientWork?.cancel()
        idlePlayback?.stop()
        idlePlayback = nil
        isAmbientReaction = true
        let initialHeadRotation = jointRotation(endingIn: "head")
        reactionPlayback = animationOwner.playAnimation(
            clip, transitionDuration: 0.20, startsPaused: false
        )
        heldLookBackMotion = motion
        reactionPlayback?.speed = PetLookBackMotion.playbackSpeed
        view?.accessibilityValue = "Looking back at you"
        let currentReaction = UUID()
        reactionID = currentReaction
        // Pause inside the held peak (frames 25–48 at reduced speed). Keep the chosen body
        // orientation and let the pet continue looking until the next touch.
        DispatchQueue.main.asyncAfter(deadline: .now() + PetLookBackMotion.peakPauseTime) { [weak self] in
            guard let self, self.reactionID == currentReaction else { return }
            self.reactionPlayback?.pause()
            if let initialHeadRotation,
               let current = self.jointRotation(endingIn: "head"),
               self.jointChangeDegrees(from: initialHeadRotation, to: current) > 5 {
                self.view?.accessibilityValue = "Looking back, gaze held"
            } else {
                self.view?.accessibilityValue = "Looking back at you"
            }
        }
    }

    private func findFaceModel(in entity: Entity) -> ModelEntity? {
        // RealityKit merges the skinned meshes. The mouth-panel preview adds a
        // third material while keeping the face atlas in the first slot.
        if let model = entity as? ModelEntity,
           let count = model.model?.materials.count,
           count == 2 || count == 3 { return model }
        for child in entity.children {
            if let result = findFaceModel(in: child) { return result }
        }
        return nil
    }

    #if DEBUG
    private func findMouthPanelModel(in entity: Entity) -> ModelEntity? {
        if let model = entity as? ModelEntity,
           model.model?.materials.count == 3 { return model }
        for child in entity.children {
            if let result = findMouthPanelModel(in: child) { return result }
        }
        return nil
    }

    func toggleMouthPanelPreview() {
        guard setMouthPanelSmile(!mouthPanelShowsSmile) else {
            view?.accessibilityValue = "Mouth panel preview unavailable"
            return
        }
        view?.accessibilityValue = mouthPanelShowsSmile
            ? "Mouth panel smile visible" : "Mouth panel neutral visible"
    }

    @discardableResult
    private func setMouthPanelSmile(_ showSmile: Bool) -> Bool {
        guard let mouthPanelModel, var component = mouthPanelModel.model,
              component.materials.count == 3,
              var mouth = component.materials[2] as? PhysicallyBasedMaterial,
              let neutral = mouthPanelNeutralTexture,
              let smile = mouthPanelSmileTexture else {
            return false
        }
        mouthPanelShowsSmile = showSmile
        mouth.baseColor.texture = showSmile ? smile : neutral
        component.materials[2] = mouth
        mouthPanelModel.model = component
        return true
    }
    #endif

    private func loadClosedFaceMaterial() {
        guard openFaceTexture != nil,
              let texture = try? TextureResource.load(named: "ForestSpiritFaceClosed") else {
            print("Forest Spirit closed face texture or face material is unavailable")
            return
        }
        closedFaceTexture = .init(texture)
        #if DEBUG
        if let half = try? TextureResource.load(named: "ForestSpiritFaceHalfSleepyPreview") {
            sleepyHalfFaceTexture = .init(half)
        }
        #endif
        updateReadyStatus()
        scheduleBlink()
    }

    private func setFaceTexture(_ texture: PhysicallyBasedMaterial.Texture,
                                isOpen: Bool) {
        guard let faceModel, var component = faceModel.model,
              component.materials.count == 2 || component.materials.count == 3,
              let faceMaterialIndex,
              var face = component.materials[faceMaterialIndex] as? PhysicallyBasedMaterial else { return }
        face.baseColor.texture = texture
        component.materials[faceMaterialIndex] = face
        faceModel.model = component
        faceIsOpen = isOpen
    }

    private var faceMaterialIndex: Int? {
        guard let materials = faceModel?.model?.materials else { return nil }
        if #available(iOS 18.0, *) {
            return PetFaceMaterialSlot.index(names: materials.map(\.name),
                                             resource: loadedResourceName)
        }
        return PetFaceMaterialSlot.index(names: Array(repeating: nil, count: materials.count),
                                         resource: loadedResourceName)
    }

    private var isOpenFace: Bool {
        faceModel?.model != nil && faceIsOpen
    }

    private func scheduleBlink(after requestedDelay: TimeInterval? = nil) {
        blinkWork?.cancel()
        #if DEBUG
        if ProcessInfo.processInfo.arguments.contains("-forestSpiritCuriousPreviewProbe") { return }
        #endif
        guard !reduceMotion, openFaceTexture != nil, closedFaceTexture != nil else { return }
        var delay = requestedDelay ?? Double.random(in: 5.5...9.0)
        #if DEBUG
        if ProcessInfo.processInfo.arguments.contains("-forestSpiritAutoBlinkProbe") {
            delay = min(delay, 2.0)
        }
        #endif
        let work = DispatchWorkItem { [weak self] in self?.playScheduledBlink() }
        blinkWork = work
        DispatchQueue.main.asyncAfter(deadline: .now() + delay, execute: work)
    }

    private func playScheduledBlink() {
        guard UIApplication.shared.applicationState == .active,
              !reduceMotion, touchStart == nil, interaction.state == .idle,
              reactionPlayback == nil else {
            scheduleBlink(after: 1.5)
            return
        }
        performBlink(manualPreview: false)
    }

    private func restoreOpenFace() {
        blinkPreviewID = UUID()
        if let openFaceTexture { setFaceTexture(openFaceTexture, isOpen: true) }
    }

    private func performBlink(manualPreview: Bool) {
        guard !reduceMotion, let closedFaceTexture, let openFaceTexture else { return }
        blinkWork?.cancel()
        blinkPreviewID = UUID()
        let current = blinkPreviewID
        setFaceTexture(closedFaceTexture, isOpen: false)
        if manualPreview { view?.accessibilityValue = "Blink preview closed" }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.14) { [weak self] in
            guard let self, self.blinkPreviewID == current else { return }
            self.setFaceTexture(openFaceTexture, isOpen: true)
            if manualPreview {
                self.updateReadyStatus()
            } else {
                #if DEBUG
                if ProcessInfo.processInfo.arguments.contains("-forestSpiritAutoBlinkProbe") {
                    self.view?.accessibilityValue = self.isOpenFace
                        ? "Automatic blink recovered" : "Automatic blink failed to recover"
                }
                #endif
            }
            self.scheduleBlink()
        }
    }

    func playBlinkPreview() {
        guard touchStart == nil, interaction.state == .idle else { return }
        performBlink(manualPreview: true)
    }

    #if DEBUG
    private func loadPreviewMotions() {
        for motion in PetPreviewMotion.allCases {
            if motion == .greetBow && !ProcessInfo.processInfo.arguments.contains(
                "-forestSpiritGreetBowPreview") { continue }
            if motion == .bodyTapAck && !ProcessInfo.processInfo.arguments.contains(
                "-forestSpiritBodyTapAckPreview") { continue }
            if motion == .lookAroundV1 && !ProcessInfo.processInfo.arguments.contains(
                "-forestSpiritLookAroundPreview") { continue }
            guard let url = Bundle.main.url(forResource: motion.resourceName,
                                            withExtension: "usdz") else {
                print("Forest Spirit preview \(motion.rawValue) file is missing")
                continue
            }
            let request = Entity.loadAsync(contentsOf: url)
                .receive(on: DispatchQueue.main)
                .sink(receiveCompletion: { completion in
                    if case let .failure(error) = completion {
                        print("Forest Spirit preview \(motion.rawValue) failed: \(error)")
                    }
                }, receiveValue: { [weak self] loaded in
                    guard let self,
                          let clip = self.findAnimation(named: motion.rawValue,
                                                        in: loaded)?.animation else {
                        print("Forest Spirit preview \(motion.rawValue) animation is unavailable")
                        return
                    }
                    self.previewAnimations[motion] = clip
                    if motion == .raisePawV3 && ProcessInfo.processInfo.arguments.contains(
                        "-forestSpiritPawTouchProbe") {
                        self.view?.accessibilityValue = "Paw touch preview ready"
                    }
                    if motion == .greetBow && ProcessInfo.processInfo.arguments.contains(
                        "-forestSpiritGreetBowPreview") {
                        self.updateReadyStatus()
                    }
                })
            previewLoadRequests.append(request)
        }
    }

    func playPreview(_ motion: PetPreviewMotion) {
        guard !reduceMotion, interaction.state == .idle, touchStart == nil,
              let animationOwner, let clip = previewAnimations[motion] else {
            view?.accessibilityValue = "Preview \(motion.rawValue) unavailable"
            return
        }
        ambientWork?.cancel()
        stopReaction()
        activePreviewMotion = motion
        idlePlayback?.stop()
        idlePlayback = nil
        isAmbientReaction = true
        let initialRaisedPaw = motion == .raisePawV3
            ? jointRotation(endingIn: "front_r_lower") : nil
        let initialCuriousHead = motion == .curiousLook
            ? jointRotation(endingIn: "head") : nil
        let initialListenHead = motion == .listen
            ? jointRotation(endingIn: "head") : nil
        let initialLookAroundHead = motion == .headShake
            ? jointRotation(endingIn: "head") : nil
        let initialLookAroundV1Head = motion == .lookAroundV1
            ? jointRotation(endingIn: "head") : nil
        let initialGreetHead = motion == .greetBow
            ? jointRotation(endingIn: "head") : nil
        let initialSleepyHead = motion == .sleepy
            ? jointRotation(endingIn: "head") : nil
        let initialBodyAckHead = motion == .bodyTapAck
            ? jointRotation(endingIn: "head") : nil
        let previewClip = motion == .walkLoop ? clip.repeat() : clip
        reactionPlayback = animationOwner.playAnimation(
            previewClip, transitionDuration: 0.25, startsPaused: false
        )
        view?.accessibilityValue = "Previewing \(motion.rawValue)"
        let currentReaction = UUID()
        reactionID = currentReaction
        var sawListenHead = false
        var sawLookAroundLeft = false
        var sawLookAroundRight = false
        if motion == .backPatV3 {
            var eyesClosed = false
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.48) { [weak self] in
                guard let self, self.reactionID == currentReaction,
                      let closed = self.closedFaceTexture else { return }
                self.setFaceTexture(closed, isOpen: false)
                eyesClosed = !self.isOpenFace
                self.view?.accessibilityValue = "Previewing BackPatV3, relaxed eyes closed"
            }
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.78) { [weak self] in
                guard let self, self.reactionID == currentReaction else { return }
                self.restoreOpenFace()
                self.view?.accessibilityValue = eyesClosed && self.isOpenFace
                    ? "Previewed BackPatV3, eyes closed and recovered"
                    : "Previewed BackPatV3, eye recovery unverified"
            }
        }
        if motion == .sleepy {
            var sawHalfEyes = false
            var sawHeadDroop = false
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.55) { [weak self] in
                guard let self, self.reactionID == currentReaction,
                      let half = self.sleepyHalfFaceTexture else { return }
                self.setFaceTexture(half, isOpen: false)
                sawHalfEyes = !self.isOpenFace
            }
            for sampleTime in [0.90, 1.10, 1.30] {
                DispatchQueue.main.asyncAfter(deadline: .now() + sampleTime) { [weak self] in
                    guard let self, self.reactionID == currentReaction,
                          let initialSleepyHead,
                          let current = self.jointRotation(endingIn: "head") else { return }
                    sawHeadDroop = sawHeadDroop ||
                        self.jointChangeDegrees(from: initialSleepyHead, to: current) > 8
                    if sawHalfEyes && sawHeadDroop {
                        self.view?.accessibilityValue = "Previewing Sleepy, eyes half closed, head moved"
                    }
                }
            }
            DispatchQueue.main.asyncAfter(deadline: .now() + 2.55) { [weak self] in
                guard let self, self.reactionID == currentReaction else { return }
                self.restoreOpenFace()
                self.view?.accessibilityValue = sawHalfEyes && sawHeadDroop && self.isOpenFace
                    ? "Previewed Sleepy, half eyes and recovered"
                    : "Previewed Sleepy, recovery unverified"
            }
        }
        if motion == .greetBow {
            var headMoved = false
            for sampleTime in [0.65, 0.85, 1.05, 1.25, 1.45] {
                DispatchQueue.main.asyncAfter(deadline: .now() + sampleTime) { [weak self] in
                    guard let self, self.reactionID == currentReaction,
                          let initialGreetHead,
                          let current = self.jointRotation(endingIn: "head") else { return }
                    headMoved = headMoved ||
                        self.jointChangeDegrees(from: initialGreetHead, to: current) > 15
                    if headMoved && !self.isOpenFace {
                        self.view?.accessibilityValue = "Previewing GreetBow, eyes closed, head moved"
                    }
                }
            }
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.7) { [weak self] in
                guard let self, self.reactionID == currentReaction,
                      let closed = self.closedFaceTexture else { return }
                self.setFaceTexture(closed, isOpen: false)
                self.view?.accessibilityValue = headMoved
                    ? "Previewing GreetBow, eyes closed, head moved"
                    : "Previewing GreetBow, eyes closed"
            }
            DispatchQueue.main.asyncAfter(deadline: .now() + 2.2) { [weak self] in
                guard let self, self.reactionID == currentReaction else { return }
                self.restoreOpenFace()
                self.view?.accessibilityValue = self.isOpenFace && headMoved
                    ? "Previewed GreetBow, eyes recovered, head moved"
                    : "Previewed GreetBow, visual recovery unverified"
            }
        }
        if motion == .curiousLook {
            // The head turn can peak before the old single 0.85 s sample,
            // especially after retargeting to a compatible rest pose.
            for sampleTime in [0.55, 0.75, 0.85] {
                DispatchQueue.main.asyncAfter(deadline: .now() + sampleTime) { [weak self] in
                    guard let self, self.reactionID == currentReaction,
                          let initialCuriousHead,
                          let current = self.jointRotation(endingIn: "head") else { return }
                    if self.jointChangeDegrees(from: initialCuriousHead, to: current) > 10 {
                        self.view?.accessibilityValue = "Previewing CuriousLook, head moved"
                    }
                }
            }
        }
        if motion == .listen {
            for sampleTime in [0.65, 0.85, 1.10] {
                DispatchQueue.main.asyncAfter(deadline: .now() + sampleTime) { [weak self] in
                    guard let self, self.reactionID == currentReaction,
                          let initialListenHead,
                          let current = self.jointRotation(endingIn: "head") else { return }
                    if self.jointChangeDegrees(from: initialListenHead, to: current) > 10 {
                        sawListenHead = true
                        self.view?.accessibilityValue = "Previewing Listen, head turned"
                    }
                }
            }
        }
        if motion == .bodyTapAck {
            for sampleTime in [0.55, 0.75, 0.95] {
                DispatchQueue.main.asyncAfter(deadline: .now() + sampleTime) { [weak self] in
                    guard let self, self.reactionID == currentReaction,
                          let initialBodyAckHead,
                          let current = self.jointRotation(endingIn: "head") else { return }
                    if self.jointChangeDegrees(from: initialBodyAckHead, to: current) > 10 {
                        self.view?.accessibilityValue = "Previewing BodyTapAck, head moved"
                    }
                }
            }
        }
        if motion == .headShake {
            for sampleTime in [0.65, 0.85, 1.05] {
                DispatchQueue.main.asyncAfter(deadline: .now() + sampleTime) { [weak self] in
                    guard let self, self.reactionID == currentReaction,
                          let initialLookAroundHead,
                          let current = self.jointRotation(endingIn: "head") else { return }
                    if self.jointChangeDegrees(from: initialLookAroundHead, to: current) > 10 {
                        self.view?.accessibilityValue = "Previewing HeadShake, head moved"
                    }
                }
            }
        }
        if motion == .lookAroundV1 {
            for (sampleTime, direction) in [(0.90, "left"), (2.55, "right")] {
                DispatchQueue.main.asyncAfter(deadline: .now() + sampleTime) { [weak self] in
                    guard let self, self.reactionID == currentReaction,
                          let initialLookAroundV1Head,
                          let current = self.jointRotation(endingIn: "head") else { return }
                    if self.jointChangeDegrees(from: initialLookAroundV1Head, to: current) > 10 {
                        if direction == "left" { sawLookAroundLeft = true }
                        if direction == "right" { sawLookAroundRight = true }
                        self.view?.accessibilityValue = "Previewing LookAroundV1, \(direction) gaze held"
                    }
                }
            }
        }
        if motion == .raisePawV3 {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.70) { [weak self] in
                guard let self, self.reactionID == currentReaction,
                      let initialRaisedPaw,
                      let current = self.jointRotation(endingIn: "front_r_lower") else { return }
                if self.jointChangeDegrees(from: initialRaisedPaw, to: current) > 10 {
                    self.view?.accessibilityValue = "Previewing RaisePawV3, paw responded"
                }
            }
        }
        DispatchQueue.main.asyncAfter(
            deadline: .now() + max(0.3, clip.definition.duration) *
                (motion == .walkLoop ? 2 : 1) + 0.25
        ) { [weak self] in
            guard let self, self.reactionID == currentReaction else { return }
            self.stopReaction()
            self.playIdleIfAllowed()
            if motion == .listen {
                self.view?.accessibilityValue = sawListenHead
                    ? "Previewed Listen, head motion verified"
                    : "Previewed Listen, head motion unverified"
            }
            if motion == .lookAroundV1 {
                self.view?.accessibilityValue = sawLookAroundLeft && sawLookAroundRight
                    ? "Previewed LookAroundV1, both gazes verified"
                    : "Previewed LookAroundV1, gaze unverified"
            }
            if motion != .backPatV3 && motion != .sleepy && motion != .greetBow {
                if motion != .listen && motion != .lookAroundV1 { self.updateReadyStatus() }
            }
            self.scheduleAmbientMotion(after: AmbientPetMotion.betweenMotions)
        }
    }
    #endif

    private func scheduleAmbientMotion(after delay: TimeInterval = AmbientPetMotion.firstDelay) {
        ambientWork?.cancel()
        #if DEBUG
        // Keep interaction probes independent of ambient motion timing on CI.
        if ProcessInfo.processInfo.arguments.contains("-disableAmbientPetMotion") { return }
        #endif
        guard !reduceMotion, nodAnimation != nil, lookAroundAnimation != nil else { return }
        #if DEBUG
        let immediateReview = ProcessInfo.processInfo.arguments.contains(
            "-forestSpiritAmbientLookAroundProbe") && ambientMotionCount == 0
        if immediateReview { ambientMotionCount = 1 }
        #endif
        let work = DispatchWorkItem { [weak self] in self?.playAmbientMotionIfIdle() }
        ambientWork = work
        #if DEBUG
        DispatchQueue.main.asyncAfter(deadline: .now() + (immediateReview ? 3 : delay),
                                      execute: work)
        #else
        DispatchQueue.main.asyncAfter(deadline: .now() + delay, execute: work)
        #endif
    }

    private func playAmbientMotionIfIdle() {
        guard !reduceMotion, interaction.state == .idle, touchStart == nil,
              reactionPlayback == nil, let animationOwner else {
            scheduleAmbientMotion(after: AmbientPetMotion.retryDelay)
            return
        }
        let name = AmbientPetMotion.clipName(forCompletedMotions: ambientMotionCount)
        guard let clip = name == "Nod" ? nodAnimation : lookAroundAnimation else { return }
        ambientMotionCount += 1
        let initialHeadRotation = jointRotation(endingIn: "head")
        idlePlayback?.stop()
        idlePlayback = nil
        isAmbientReaction = true
        reactionPlayback = animationOwner.playAnimation(
            clip, transitionDuration: 0.25, startsPaused: false
        )
        view?.accessibilityValue = name == "Nod" ? "Nodding" : "Looking around"
        let currentReaction = UUID()
        reactionID = currentReaction
        // USD animation interpolation and the idle transition can shift the
        // peak between frames, so sample the whole reaction rather than one beat.
        for sampleTime in [0.5, 0.8, 1.1, 1.4, 1.7] {
            DispatchQueue.main.asyncAfter(deadline: .now() + sampleTime) { [weak self] in
                guard let self, self.reactionID == currentReaction,
                      let initialHeadRotation,
                      let current = self.jointRotation(endingIn: "head") else { return }
                if self.jointChangeDegrees(from: initialHeadRotation, to: current) > 2.5 {
                    self.view?.accessibilityValue = name == "Nod"
                        ? "Nodding, head moved" : "Looking around, head moved"
                }
            }
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + max(0.3, clip.definition.duration) + 0.5) { [weak self] in
            guard let self, self.reactionID == currentReaction else { return }
            self.stopReaction()
            self.playIdleIfAllowed()
            self.updateReadyStatus()
            self.scheduleAmbientMotion(after: AmbientPetMotion.betweenMotions)
        }
    }

    private func updateReadyStatus() {
        guard petLeanAnimation != nil, tailWagAnimation != nil, bodyTapAckAnimation != nil,
              tailTouchAnimation != nil,
              tailTouchHeldAnimations.count == 2,
              earTouchAnimation != nil, curiousLookAnimation != nil,
              backPatAnimation != nil,
              liftInAnimation != nil,
              liftOutAnimation != nil, lookBackAnimations.count == 2,
              reactionPlayback == nil else { return }
        #if DEBUG
        let arguments = ProcessInfo.processInfo.arguments
        if !backPatTrace.isEmpty &&
            (arguments.contains("-forestSpiritBackPatTrace") ||
             arguments.contains("-forestSpiritTimedBackPatInterruptionProbe")) {
            view?.accessibilityValue = backPatTrace.joined(separator: " | ")
            return
        }
        view?.accessibilityValue = arguments.contains("-forestSpiritGreetBowPreview") &&
            previewAnimations[.greetBow] != nil
            ? "Greet bow preview ready"
            : arguments.contains("-forestSpiritFaceClosedPreview")
            ? "Animated, closed face reactions ready"
            : arguments.contains("-forestSpiritBlinkPreview")
                ? (closedFaceTexture == nil ? "Animated, blink preview loading"
                   : isOpenFace ? "Blink preview ready" : "Blink preview failed to restore")
            : arguments.contains("-forestSpiritMouthPanelPreview") ||
              arguments.contains("-forestSpiritMouthPanelReactionPreview")
                ? "Mouth panel preview ready"
            : arguments.contains("-forestSpiritMouthMotionPreview")
                ? "Mouth motion preview ready, blend sets \(mouthBlendShapeSetCount)"
            : arguments.contains("-forestSpiritMouthManualOpenPreview")
                ? "Mouth manual preview ready, blend sets \(mouthBlendShapeSetCount)"
            : arguments.contains("-forestSpiritMouthSampledPreview")
                ? "Mouth sampled preview ready, blend sets \(mouthBlendShapeSetCount)"
            : arguments.contains("-forestSpiritMouthDrivenPreview")
                ? "Mouth driven preview ready, blend sets \(mouthBlendShapeSetCount)"
            : arguments.contains("-forestSpiritFaceAtlasPreview")
                ? "Animated, split face reactions ready" : "Animated, reactions ready"
        #else
        view?.accessibilityValue = "Animated, reactions ready"
        #endif
    }

    private func findAnimation(named name: String, in entity: Entity) -> (owner: Entity, animation: AnimationResource)? {
        if let animation = entity.availableAnimations.first(where: { $0.name?.contains(name) == true }) {
            return (entity, animation)
        }
        for child in entity.children {
            if let match = findAnimation(named: name, in: child) { return match }
        }
        return nil
    }

    #if DEBUG
    private func inspectMouthBlendShapes(in entity: Entity) {
        guard #available(iOS 18.0, *) else { return }
        if var component = entity.components[BlendShapeWeightsComponent.self] {
            mouthBlendShapeSetCount += component.weightSet.count
            if ProcessInfo.processInfo.arguments.contains("-forestSpiritMouthManualOpenPreview") {
                var weightSet = component.weightSet
                for var data in weightSet {
                    if let index = data.weightNames.firstIndex(of: "MouthOpen") {
                        data.weights[index] = 1
                        weightSet.set(data)
                    }
                }
                component.weightSet = weightSet
                entity.components.set(component)
            }
            let sets = component.weightSet.map { data in
                "\(data.id):\(data.weightNames):\(Array(data.weights))"
            }
            print("MOUTH_BLEND_ENTITY \(entity.name) \(sets)")
        }
        for child in entity.children {
            inspectMouthBlendShapes(in: child)
        }
    }

    private func startMouthSampledPreview(in entity: Entity) {
        guard #available(iOS 18.0, *) else { return }
        if let component = entity.components[BlendShapeWeightsComponent.self] {
            for data in component.weightSet {
                guard let mouthIndex = data.weightNames.firstIndex(of: "MouthOpen") else { continue }
                let frames: [BlendShapeWeights] = (0..<37).map { frame in
                    let open: Float
                    switch frame {
                    case ..<7: open = 0
                    case 7..<19: open = Float(frame - 7) / 12
                    case 19..<25: open = 1
                    default: open = Float(37 - frame) / 12
                    }
                    var values = Array(data.weights)
                    values[mouthIndex] = max(0, min(1, open))
                    return BlendShapeWeights(values)
                }
                let definition = SampledAnimation<BlendShapeWeights>(
                    weightNames: data.weightNames, frames: frames,
                    name: "MouthSampledPreview", frameInterval: 1.0 / 24.0,
                    bindTarget: .blendShapeWeightsWithID(data.id),
                    blendLayer: 50, repeatMode: .repeat
                )
                do {
                    let resource = try AnimationResource.generate(with: definition)
                    mouthSampledPlayback = entity.playAnimation(
                        resource, transitionDuration: 0, startsPaused: false
                    )
                } catch {
                    print("MOUTH_SAMPLED_ERROR \(error)")
                }
                return
            }
        }
        for child in entity.children {
            startMouthSampledPreview(in: child)
        }
    }

    private func startMouthDrivenPreview(in entity: Entity) {
        guard #available(iOS 18.0, *) else { return }
        if let component = entity.components[BlendShapeWeightsComponent.self] {
            for data in component.weightSet {
                guard let mouthIndex = data.weightNames.firstIndex(of: "MouthOpen") else { continue }
                let targetID = data.id
                let setCount = mouthBlendShapeSetCount
                var tick = 0
                var hasOpened = false
                var hasCompletedCycle = false
                mouthDrivenTimer?.invalidate()
                mouthDrivenTimer = Timer.scheduledTimer(withTimeInterval: 1.0 / 24.0, repeats: true) { [weak self] _ in
                    guard var current = entity.components[BlendShapeWeightsComponent.self],
                          var weights = current.weightSet.first(where: { $0.id == targetID }) else { return }
                    let frame = tick % 37
                    let open: Float
                    switch frame {
                    case ..<7: open = 0
                    case 7..<19: open = Float(frame - 7) / 12
                    case 19..<25: open = 1
                    default: open = Float(37 - frame) / 12
                    }
                    weights.weights[mouthIndex] = max(0, min(1, open))
                    current.weightSet.set(weights)
                    entity.components.set(current)
                    if open >= 0.9 { hasOpened = true }
                    if hasOpened && open <= 0.1 { hasCompletedCycle = true }
                    let status = hasCompletedCycle
                        ? "Mouth driven preview cycled, blend sets \(setCount)"
                        : open >= 0.9
                        ? "Mouth driven preview open, blend sets \(setCount)"
                        : open <= 0.1
                            ? "Mouth driven preview closed, blend sets \(setCount)"
                            : "Mouth driven preview moving, blend sets \(setCount)"
                    Task { @MainActor [weak self] in
                        self?.view?.accessibilityValue = status
                    }
                    tick += 1
                }
                return
            }
        }
        for child in entity.children {
            startMouthDrivenPreview(in: child)
        }
    }
    #endif

    private func jointRotation(endingIn jointName: String) -> simd_quatf? {
        guard let model = animationOwner as? ModelEntity,
              let index = model.jointNames.firstIndex(where: { $0.hasSuffix("/" + jointName) }) else {
            return nil
        }
        return model.jointTransforms[index].rotation
    }

    private func jointChangeDegrees(from first: simd_quatf, to second: simd_quatf) -> Float {
        let alignment = min(1, max(-1, abs(simd_dot(first.vector, second.vector))))
        return 2 * acos(alignment) * 180 / Float.pi
    }

    #if DEBUG
    private func recordBackPatTrace(_ event: String) {
        let arguments = ProcessInfo.processInfo.arguments
        guard arguments.contains("-forestSpiritBackPatTrace") ||
              arguments.contains("-forestSpiritTimedBackPatInterruptionProbe") else { return }
        backPatTrace.append(event)
        view?.accessibilityValue = backPatTrace.joined(separator: " | ")
    }
    #endif

    private func stopReaction(restoreFace: Bool = true) {
        #if DEBUG
        if backPatTraceActive {
            backPatTraceActive = false
            recordBackPatTrace("back:interrupted")
        }
        #endif
        reactionID = UUID()
        if restoreFace { restoreOpenFace() }
        #if DEBUG
        activePreviewMotion = nil
        if ProcessInfo.processInfo.arguments.contains("-forestSpiritMouthPanelReactionPreview") {
            setMouthPanelSmile(false)
        }
        #endif
        reactionPlayback?.stop()
        reactionPlayback = nil
        isAmbientReaction = false
        heldLookBackMotion = nil
    }

    private func playIdleIfAllowed() {
        idlePlayback?.stop()
        idlePlayback = nil
        if reduceMotion {
            stopReaction()
            updateReadyStatus()
            return
        }
        guard reactionPlayback == nil, let animationOwner else { return }
        let animations = animationOwner.availableAnimations
        if let animation = animations.first(where: { $0.name?.contains("HeroIdle") == true }) ?? animations.first {
            idlePlayback = animationOwner.playAnimation(animation.repeat(), transitionDuration: 0.25, startsPaused: false)
        }
    }

    private func playPetLean() {
        guard !reduceMotion, reactionPlayback == nil,
              let animationOwner, let petLeanAnimation else { return }
        #if DEBUG
        let mouthPanelPreview = ProcessInfo.processInfo.arguments.contains(
            "-forestSpiritMouthPanelReactionPreview"
        )
        #else
        let mouthPanelPreview = false
        #endif
        let faceHoldDuration: TimeInterval = mouthPanelPreview ? 4.0 : 1.95
        let recoveryObservationDelay: TimeInterval = mouthPanelPreview ? 2.0 : 0.05
        let initialHeadRotation = jointRotation(endingIn: "head")
        idlePlayback?.stop()
        idlePlayback = nil
        reactionPlayback = animationOwner.playAnimation(
            petLeanAnimation, transitionDuration: 0.25, startsPaused: false
        )
        view?.accessibilityValue = "Petting"
        let currentReaction = UUID()
        reactionID = currentReaction
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.45) { [weak self] in
            guard let self, self.reactionID == currentReaction,
                  let closed = self.closedFaceTexture else { return }
            self.setFaceTexture(closed, isOpen: false)
            #if DEBUG
            if ProcessInfo.processInfo.arguments.contains("-forestSpiritMouthPanelReactionPreview") {
                self.setMouthPanelSmile(true)
                self.view?.accessibilityValue = "Petting face and smile held"
            }
            if ProcessInfo.processInfo.arguments.contains("-forestSpiritPettingFaceProbe") {
                self.view?.accessibilityValue = "Petting face closed"
            }
            #endif
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.8) { [weak self] in
            guard let self, self.reactionID == currentReaction,
                  let initialHeadRotation,
                  let current = self.jointRotation(endingIn: "head") else { return }
            if self.jointChangeDegrees(from: initialHeadRotation, to: current) > 5 {
                #if DEBUG
                if !ProcessInfo.processInfo.arguments.contains("-forestSpiritPettingFaceProbe") &&
                    !ProcessInfo.processInfo.arguments.contains("-forestSpiritMouthPanelReactionPreview") {
                    self.view?.accessibilityValue = "Petting, head responded"
                }
                #else
                self.view?.accessibilityValue = "Petting, head responded"
                #endif
            }
        }
        // Let the closed-eye comfort expression read as a held reaction,
        // rather than another quick blink during the three-second lean.
        DispatchQueue.main.asyncAfter(deadline: .now() + faceHoldDuration) { [weak self] in
            guard let self, self.reactionID == currentReaction else { return }
            self.restoreOpenFace()
            #if DEBUG
            if ProcessInfo.processInfo.arguments.contains("-forestSpiritMouthPanelReactionPreview") {
                self.setMouthPanelSmile(false)
                self.view?.accessibilityValue = "Petting face and smile recovered"
            }
            if ProcessInfo.processInfo.arguments.contains("-forestSpiritPettingFaceProbe") {
                self.view?.accessibilityValue = self.isOpenFace
                    ? "Petting face recovered" : "Petting face failed to recover"
            }
            #endif
        }
        // Imported USD animations can loop without a PlaybackCompleted event.
        DispatchQueue.main.asyncAfter(deadline: .now() +
            max(0.3, petLeanAnimation.definition.duration, faceHoldDuration) +
            recoveryObservationDelay) { [weak self] in
            guard let self, self.reactionID == currentReaction,
                  let reactionPlayback = self.reactionPlayback else { return }
            reactionPlayback.stop()
            self.reactionPlayback = nil
            self.playIdleIfAllowed()
            // Keep the recovered Debug state observable after a slow XCTest
            // screenshot. The next interaction will replace this status.
            if !mouthPanelPreview { self.updateReadyStatus() }
        }
    }

    private func playBodyStroke() {
        playTailWag(tailTouched: false)
        guard reactionPlayback != nil, closedFaceTexture != nil else { return }
        let currentReaction = reactionID
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { [weak self] in
            guard let self, self.reactionID == currentReaction,
                  let closed = self.closedFaceTexture else { return }
            self.setFaceTexture(closed, isOpen: false)
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.05) { [weak self] in
            guard let self, self.reactionID == currentReaction else { return }
            self.restoreOpenFace()
        }
    }

    private func playLiftIn() {
        guard !reduceMotion, let animationOwner, let liftInAnimation else { return }
        liftInPawsFolded = false
        let initialPaw = jointRotation(endingIn: "front_l_lower")
        stopReaction()
        idlePlayback?.stop()
        idlePlayback = nil
        reactionPlayback = animationOwner.playAnimation(
            liftInAnimation, transitionDuration: 0.18, startsPaused: false
        )
        view?.accessibilityValue = "Lifting"
        let currentReaction = UUID()
        reactionID = currentReaction
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.75) { [weak self] in
            guard let self, self.reactionID == currentReaction else { return }
            self.reactionPlayback?.pause()
            if let initialPaw, let current = self.jointRotation(endingIn: "front_l_lower"),
               self.jointChangeDegrees(from: initialPaw, to: current) > 10 {
                self.liftInPawsFolded = true
                self.view?.accessibilityValue = "Held, paws folded"
            } else {
                self.view?.accessibilityValue = "Held"
            }
        }
    }

    private func playTailWag(tailTouched: Bool, bodyAcknowledgement: Bool = false) {
        let heldMotion = tailTouched ? heldLookBackMotion : nil
        let heldClip = heldMotion.flatMap { tailTouchHeldAnimations[$0] }
        guard !reduceMotion, (reactionPlayback == nil || heldClip != nil),
              let animationOwner,
              let clip = heldClip ?? (tailTouched ? tailTouchAnimation :
                  bodyAcknowledgement ? bodyTapAckAnimation : tailWagAnimation) else { return }
        let initialTail = jointRotation(endingIn: "tail_1")
        let initialHead = (heldClip != nil || bodyAcknowledgement)
            ? jointRotation(endingIn: "head") : nil
        let previousPlayback = heldClip == nil ? nil : reactionPlayback
        if previousPlayback != nil {
            reactionID = UUID()
            reactionPlayback = nil
            isAmbientReaction = false
            heldLookBackMotion = nil
        }
        idlePlayback?.stop()
        idlePlayback = nil
        reactionPlayback = animationOwner.playAnimation(
            clip, transitionDuration: 0.2, startsPaused: false
        )
        if let previousPlayback {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) {
                previousPlayback.stop()
            }
        }
        view?.accessibilityValue = tailTouched ? "Tail tip touched, tail wagging" :
            bodyAcknowledgement ? "Body touched, looking over" : "Tail wagging"
        #if DEBUG
        if bodyAcknowledgement {
            recordBackPatTrace("body:started")
            recordBackPatTrace("body:duration:\(clip.definition.duration)")
        }
        #endif
        let currentReaction = UUID()
        reactionID = currentReaction
        if bodyAcknowledgement, closedFaceTexture != nil {
            // A glance can already point toward the tap during LookAround.
            // The brief eye close gives the touch an independent visible beat.
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.20) { [weak self] in
                guard let self, self.reactionID == currentReaction,
                      let closed = self.closedFaceTexture else { return }
                self.setFaceTexture(closed, isOpen: false)
            }
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.20) { [weak self] in
                guard let self, self.reactionID == currentReaction else { return }
                self.restoreOpenFace()
            }
        }
        var tailResponded = false
        var headResponded = false
        // Sample the whole clip: RealityKit can start joint updates later on a
        // busy device even after the touch and animation request are delivered.
        for delay in PetJointMotionSampling.offsets(clipDuration: clip.definition.duration) {
            DispatchQueue.main.asyncAfter(deadline: .now() + delay) { [weak self] in
                guard let self, self.reactionID == currentReaction,
                      let initialTail, let current = self.jointRotation(endingIn: "tail_1") else { return }
                if self.jointChangeDegrees(from: initialTail, to: current) > 5 {
                    tailResponded = true
                    if let initialHead, let head = self.jointRotation(endingIn: "head") {
                        let headChange = self.jointChangeDegrees(from: initialHead, to: head)
                        headResponded = headResponded || headChange > 10
                        self.view?.accessibilityValue = bodyAcknowledgement
                            ? (headResponded ? "Body touched, head responded"
                               : "Body touched, tail responded")
                            : heldClip != nil && headChange < 8
                                ? "Tail responded, gaze held" : "Tail responded"
                    } else { self.view?.accessibilityValue = "Tail responded" }
                }
            }
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + max(0.3, clip.definition.duration) + 0.05) { [weak self] in
            #if DEBUG
            if bodyAcknowledgement, let self, self.reactionID != currentReaction {
                self.recordBackPatTrace("body:callback-cancelled")
            }
            #endif
            guard let self, self.reactionID == currentReaction else { return }
            self.stopReaction()
            self.playIdleIfAllowed()
            self.view?.accessibilityValue = tailResponded
                ? (tailTouched ? "Animated, tail tip motion complete" : "Animated, tail motion complete")
                : "Animated, tail motion finished"
            #if DEBUG
            if bodyAcknowledgement {
                self.recordBackPatTrace(tailResponded ? "body:complete" : "body:unverified")
            }
            #endif
        }
    }

    private func playEarTouch() {
        guard !reduceMotion, reactionPlayback == nil,
              let animationOwner, let earTouchAnimation else { return }
        let initialEar = jointRotation(endingIn: "ear_l_base")
        idlePlayback?.stop()
        idlePlayback = nil
        reactionPlayback = animationOwner.playAnimation(
            earTouchAnimation, transitionDuration: 0.12, startsPaused: false
        )
        view?.accessibilityValue = "Ear tip touched, ears listening"
        let currentReaction = UUID()
        reactionID = currentReaction
        var earResponded = false
        // EarTouch has a quick recoil and a second held listening pose.
        // Sample both beats through the full clip on slower devices.
        for delay in PetJointMotionSampling.offsets(
            clipDuration: earTouchAnimation.definition.duration
        ) {
            DispatchQueue.main.asyncAfter(deadline: .now() + delay) { [weak self] in
                guard let self, self.reactionID == currentReaction,
                      let initialEar, let currentEar = self.jointRotation(endingIn: "ear_l_base") else {
                    return
                }
                if self.jointChangeDegrees(from: initialEar, to: currentEar) > 3 {
                    earResponded = true
                }
            }
        }
        DispatchQueue.main.asyncAfter(
            deadline: .now() + max(0.3, earTouchAnimation.definition.duration) + 0.05
        ) { [weak self] in
            guard let self, self.reactionID == currentReaction else { return }
            self.stopReaction()
            let recoveryID = self.reactionID
            self.playIdleIfAllowed()
            self.view?.accessibilityValue = earResponded
                ? "Animated, ear motion complete" : "Animated, ear motion unverified"
            // XCTest may resume after the short completion window on a busy
            // simulator; keep the verified result available before idle status.
            DispatchQueue.main.asyncAfter(deadline: .now() + 5.0) { [weak self] in
                guard let self, self.reactionID == recoveryID else { return }
                self.updateReadyStatus()
            }
        }
    }

    private func playCuriousLook() {
        guard !reduceMotion, reactionPlayback == nil,
              let animationOwner, let curiousLookAnimation else { return }
        let initialHead = jointRotation(endingIn: "head")
        idlePlayback?.stop()
        idlePlayback = nil
        reactionPlayback = animationOwner.playAnimation(
            curiousLookAnimation, transitionDuration: 0.18, startsPaused: false
        )
        view?.accessibilityValue = "Curious"
        let currentReaction = UUID()
        reactionID = currentReaction
        var headResponded = false
        for delay in PetJointMotionSampling.offsets(
            clipDuration: curiousLookAnimation.definition.duration
        ) {
            DispatchQueue.main.asyncAfter(deadline: .now() + delay) { [weak self] in
                guard let self, self.reactionID == currentReaction,
                      let initialHead, let head = self.jointRotation(endingIn: "head") else { return }
                if self.jointChangeDegrees(from: initialHead, to: head) > 10 {
                    headResponded = true
                    self.view?.accessibilityValue = "Curious, head tilted"
                }
            }
        }
        DispatchQueue.main.asyncAfter(
            deadline: .now() + max(0.3, curiousLookAnimation.definition.duration) + 0.05
        ) { [weak self] in
            guard let self, self.reactionID == currentReaction else { return }
            self.stopReaction()
            self.playIdleIfAllowed()
            self.view?.accessibilityValue = headResponded
                ? "Animated, curious motion complete" : "Animated, curious motion unverified"
        }
    }

    private func playBackPat() {
        guard !reduceMotion, reactionPlayback == nil,
              let animationOwner, let backPatAnimation else { return }
        let initialHead = jointRotation(endingIn: "head")
        idlePlayback?.stop()
        idlePlayback = nil
        reactionPlayback = animationOwner.playAnimation(
            backPatAnimation, transitionDuration: 0.18, startsPaused: false
        )
        #if DEBUG
        backPatTraceActive = true
        recordBackPatTrace("back:started")
        #endif
        view?.accessibilityValue = "Back touched, settling"
        let currentReaction = UUID()
        reactionID = currentReaction
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.48) { [weak self] in
            guard let self, self.reactionID == currentReaction else { return }
            if let closed = self.closedFaceTexture {
                self.setFaceTexture(closed, isOpen: false)
            }
            #if DEBUG
            if !self.isOpenFace { self.recordBackPatTrace("back:closed") }
            #endif
            SensoryFeedback.shared.purr()
            self.view?.accessibilityValue = "Back touched, eyes closed and purring"
        }
        var headResponded = false
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.95) { [weak self] in
            guard let self, self.reactionID == currentReaction,
                  let initialHead, let head = self.jointRotation(endingIn: "head") else { return }
            headResponded = self.jointChangeDegrees(from: initialHead, to: head) > 10
            if headResponded {
                #if DEBUG
                self.recordBackPatTrace("back:bowed")
                #endif
                self.view?.accessibilityValue = self.isOpenFace
                    ? "Back touched, head bowed but eyes unverified"
                    : "Back touched, eyes closed and relaxed head bowed"
            }
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.78) { [weak self] in
            guard let self, self.reactionID == currentReaction else { return }
            self.restoreOpenFace()
            #if DEBUG
            if self.isOpenFace { self.recordBackPatTrace("back:recovered") }
            #endif
        }
        DispatchQueue.main.asyncAfter(
            deadline: .now() + max(0.3, backPatAnimation.definition.duration) + 0.05
        ) { [weak self] in
            guard let self, self.reactionID == currentReaction else { return }
            #if DEBUG
            self.backPatTraceActive = false
            #endif
            self.stopReaction()
            self.playIdleIfAllowed()
            self.view?.accessibilityValue = headResponded
                ? "Animated, back pat complete" : "Animated, back pat unverified"
            #if DEBUG
            self.recordBackPatTrace(headResponded ? "back:complete" : "back:unverified")
            #endif
            let recoveryID = self.reactionID
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { [weak self] in
                guard let self, self.reactionID == recoveryID else { return }
                self.updateReadyStatus()
            }
        }
        #if DEBUG
        if ProcessInfo.processInfo.arguments.contains("-forestSpiritTimedBackPatInterruptionProbe") {
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.20) { [weak self] in
                guard let self, self.reactionID == currentReaction, let view = self.view else { return }
                let point = CGPoint(x: view.bounds.width * 0.45, y: view.bounds.height * 0.55)
                self.touchBegan(point)
                self.recordBackPatTrace("probe:zone:\(self.touchZone)")
                self.touchEnded()
            }
        }
        #endif
    }

    private func playRaisePawTouch() {
        #if DEBUG
        guard !reduceMotion, reactionPlayback == nil,
              let animationOwner,
              let clip = previewAnimations[.raisePawV3] else { return }
        let initialPaw = jointRotation(endingIn: "front_r_lower")
        idlePlayback?.stop()
        idlePlayback = nil
        reactionPlayback = animationOwner.playAnimation(
            clip, transitionDuration: 0.18, startsPaused: false
        )
        view?.accessibilityValue = "Paw tip touched, raising paw"
        let currentReaction = UUID()
        reactionID = currentReaction
        var pawResponded = false
        for delay in PetJointMotionSampling.offsets(clipDuration: clip.definition.duration) {
            DispatchQueue.main.asyncAfter(deadline: .now() + delay) { [weak self] in
                guard let self, self.reactionID == currentReaction,
                      let initialPaw,
                      let current = self.jointRotation(endingIn: "front_r_lower") else { return }
                if self.jointChangeDegrees(from: initialPaw, to: current) > 10 {
                    pawResponded = true
                    self.view?.accessibilityValue = "Paw tip touched, paw responded"
                }
            }
        }
        DispatchQueue.main.asyncAfter(
            deadline: .now() + max(0.3, clip.definition.duration) + 0.05
        ) { [weak self] in
            guard let self, self.reactionID == currentReaction else { return }
            self.stopReaction()
            self.playIdleIfAllowed()
            self.view?.accessibilityValue = pawResponded
                ? "Animated, paw touch complete" : "Animated, paw touch unverified"
            let recoveryID = self.reactionID
            DispatchQueue.main.asyncAfter(deadline: .now() + 5.0) { [weak self] in
                guard let self, self.reactionID == recoveryID else { return }
                self.updateReadyStatus()
            }
        }
        #endif
    }

    private func playLiftOut() {
        guard !reduceMotion, let animationOwner, let liftOutAnimation else {
            stopReaction()
            playIdleIfAllowed()
            updateReadyStatus()
            return
        }
        liftOutPawsUnfolded = false
        let initialPaw = jointRotation(endingIn: "front_l_lower")
        stopReaction()
        reactionPlayback = animationOwner.playAnimation(
            liftOutAnimation, transitionDuration: 0.18, startsPaused: false
        )
        view?.accessibilityValue = "Landing"
        let currentReaction = UUID()
        reactionID = currentReaction
        // The unfolding paw peaks after the old 0.45 s sample. Check through
        // the landing beat so a valid action is not reported as unarticulated.
        for sampleTime in [0.45, 0.60, 0.70] {
            DispatchQueue.main.asyncAfter(deadline: .now() + sampleTime) { [weak self] in
                guard let self, self.reactionID == currentReaction,
                      let initialPaw,
                      let current = self.jointRotation(endingIn: "front_l_lower") else { return }
                if self.jointChangeDegrees(from: initialPaw, to: current) > 8 {
                    self.liftOutPawsUnfolded = true
                    self.view?.accessibilityValue = "Landing, paws unfolding"
                }
            }
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + max(0.3, liftOutAnimation.definition.duration) - 0.02) { [weak self] in
            guard let self, self.reactionID == currentReaction else { return }
            self.stopReaction()
            self.playIdleIfAllowed()
            self.view?.accessibilityValue = self.liftInPawsFolded && self.liftOutPawsUnfolded
                ? "Animated, lift motion complete" : "Animated, lift complete"
        }
    }

    private func applyDisplayTransform() {
        turntable.transform = Transform(
            scale: turntable.scale,
            rotation: simd_quatf(angle: displayedYaw, axis: [0, 1, 0]),
            translation: [-0.14, displayedLift, 0]
        )
    }

    private func stopMotionLink() {
        motionLink?.invalidate()
        motionLink = nil
        lastMotionTimestamp = 0
    }

    private func followTouch(response: Float) {
        if reduceMotion {
            stopMotionLink()
            displayedYaw = yaw
            displayedLift = lift
            applyDisplayTransform()
            return
        }
        motionResponse = response
        guard motionLink == nil else { return }
        let link = CADisplayLink(target: self, selector: #selector(advanceMotion(_:)))
        link.preferredFramesPerSecond = 60
        link.add(to: .main, forMode: .common)
        motionLink = link
    }

    @objc private func advanceMotion(_ link: CADisplayLink) {
        let elapsed = lastMotionTimestamp == 0
            ? Float(link.duration)
            : Float(link.timestamp - lastMotionTimestamp)
        lastMotionTimestamp = link.timestamp
        displayedYaw = PetMotionSmoothing.step(
            current: displayedYaw, target: yaw, elapsed: elapsed, response: motionResponse
        )
        displayedLift = PetMotionSmoothing.step(
            current: displayedLift, target: lift, elapsed: elapsed, response: motionResponse
        )
        applyDisplayTransform()
        if displayedYaw == yaw && displayedLift == lift { stopMotionLink() }
    }

    func touchBegan(_ point: CGPoint) {
        guard pet != nil else { return }
        if let view, let frame = projectedPetFrame(in: view) {
            let tailTip = projectedTailTip(in: view)
            let back = projectedBackSurface(in: view)
            #if DEBUG
            let pawTip = ProcessInfo.processInfo.arguments.contains("-forestSpiritPawTouchProbe")
                ? projectedPawTip(in: view) : nil
            #else
            let pawTip: CGPoint? = nil
            #endif
            touchZone = PetTouchZone.classify(
                point, in: frame, projectedTailTip: tailTip,
                projectedPawTip: pawTip,
                projectedBack: back
            )
        } else {
            touchZone = .body
        }
        // Thin ear tips can fall outside the box collision ray even when their
        // projected silhouette is touched. Keep the body on 3D hit testing.
        guard touchZone == .earTip || touchZone == .tailTip ||
                touchZone == .pawTip || touchZone == .back ||
                view?.entity(at: point) != nil else { return }
        #if DEBUG
        let softenBowInterruption = activePreviewMotion == .greetBow &&
            !isOpenFace && sleepyHalfFaceTexture != nil
        #else
        let softenBowInterruption = false
        #endif
        blinkWork?.cancel()
        if !softenBowInterruption { restoreOpenFace() }
        let keepHeldGaze = touchZone == .tailTip &&
            heldLookBackMotion.flatMap { tailTouchHeldAnimations[$0] } != nil
        if isAmbientReaction && !keepHeldGaze {
            stopReaction(restoreFace: !softenBowInterruption)
            playIdleIfAllowed()
            scheduleAmbientMotion(after: AmbientPetMotion.betweenMotions)
        } else if !keepHeldGaze && reactionPlayback != nil && interaction.state == .idle {
            stopReaction(restoreFace: !softenBowInterruption)
            playIdleIfAllowed()
        }
        #if DEBUG
        if softenBowInterruption, let half = sleepyHalfFaceTexture {
            blinkPreviewID = UUID()
            let transition = blinkPreviewID
            setFaceTexture(half, isOpen: false)
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.12) { [weak self] in
                guard let self, self.blinkPreviewID == transition else { return }
                self.restoreOpenFace()
            }
        }
        #endif
        touchStart = point
        previousTouch = point
        moved = false
        isTurning = false
        didStartStrokeReaction = false
        interaction.send(.look)
        holdWork?.cancel()
        if touchZone == .earTip || touchZone == .tailTip { return }
        let work = DispatchWorkItem { [weak self] in
            guard let self, self.touchStart != nil, !self.moved else { return }
            self.interaction.send(.beginHold)
            self.playLiftIn()
            self.lift = 0.12
            self.followTouch(response: 0.10)
            SensoryFeedback.shared.lift()
        }
        holdWork = work
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.30, execute: work)
    }

    func touchMoved(_ point: CGPoint) {
        guard let start = touchStart, let previous = previousTouch else { return }
        let dx = point.x - previous.x
        let intent = PetGestureIntent.classify(from: start, to: point)
        if !moved && intent != .pending {
            if touchZone == .tailTip && heldLookBackMotion != nil {
                stopReaction()
                playIdleIfAllowed()
            }
            moved = true
            isTurning = intent == .turn
        }
        if moved {
            holdWork?.cancel()
            if interaction.state == .held {
                lift = max(0.02, min(0.42, Float(start.y - point.y) * 0.003 + 0.12))
            } else {
                if isTurning {
                    yaw += Float(dx) * 0.007
                } else {
                    interaction.send(.beginPet)
                    if !didStartStrokeReaction {
                        didStartStrokeReaction = true
                        if touchZone == .head {
                            playPetLean()
                        } else if touchZone == .back {
                            playBackPat()
                        } else {
                            playBodyStroke()
                        }
                    }
                    SensoryFeedback.shared.pet()
                }
            }
            followTouch(response: 0.045)
        }
        previousTouch = point
    }

    func touchEnded() {
        holdWork?.cancel()
        guard touchStart != nil else { return }
        let held = interaction.state == .held
        let turned = isTurning && !held
        if !moved && !held {
            SensoryFeedback.shared.poke()
            if touchZone == .earTip { playEarTouch() }
            else if touchZone == .head { playCuriousLook() }
            else if touchZone == .back { playBackPat() }
            else if touchZone == .pawTip { playRaisePawTouch() }
            else { playTailWag(tailTouched: touchZone == .tailTip,
                               bodyAcknowledgement: touchZone == .body) }
            onPoke?(touchZone)
        }
        touchStart = nil
        touchZone = .body
        previousTouch = nil
        settle(landed: held, lookBackAfterTurn: turned)
    }

    func cancelInteraction() {
        holdWork?.cancel()
        guard touchStart != nil || interaction.state != .idle else { return }
        // ARView's recognizer cancels a stationary short touch on some iOS
        // versions. Complete that pending tap; movement and lift still cancel.
        if touchStart != nil && !moved && interaction.state != .held {
            touchEnded()
            return
        }
        let held = interaction.state == .held
        touchStart = nil
        touchZone = .body
        previousTouch = nil
        interaction.send(.cancel)
        settle(landed: held)
    }

    private func settle(landed: Bool, lookBackAfterTurn: Bool = false) {
        interaction.send(.release)
        if landed { playLiftOut() }
        lift = 0
        let landingDuration: TimeInterval = landed ? 0.75 : 0.30
        followTouch(response: landed ? 0.18 : 0.08)
        DispatchQueue.main.asyncAfter(deadline: .now() + landingDuration) { [weak self] in
            if landed { SensoryFeedback.shared.land() }
            self?.interaction.send(.recoverFinished)
            if lookBackAfterTurn { self?.playLookBackAfterTurn() }
            self?.scheduleBlink(after: 5.5)
        }
    }

    private func projectedPetFrame(in view: ForestARView) -> CGRect? {
        guard let pet else { return nil }
        let bounds = pet.visualBounds(relativeTo: nil)
        let corners = [bounds.min.x, bounds.max.x].flatMap { x in
            [bounds.min.y, bounds.max.y].flatMap { y in
                [bounds.min.z, bounds.max.z].compactMap { z in
                    view.project(SIMD3<Float>(x, y, z))
                }
            }
        }
        guard corners.count == 8,
              let minX = corners.map(\.x).min(), let maxX = corners.map(\.x).max(),
              let minY = corners.map(\.y).min(), let maxY = corners.map(\.y).max() else {
            return nil
        }
        return CGRect(x: minX, y: minY, width: maxX - minX, height: maxY - minY)
    }

    private func projectedTailTip(in view: ForestARView) -> CGPoint? {
        guard let pet else { return nil }
        // The USD retains Blender's Z-up space. At the mirrored left turn,
        // the visible outer leaf lies farther from the root than on the right.
        let tailX: Float = PetLookBackMotion.forRotation(from: frontYaw, to: yaw) == .left
            ? -0.75 : -0.27
        let world = pet.convert(position: SIMD3<Float>(tailX, 0, -0.38), to: nil)
        return view.project(world)
    }

    private func projectedBackSurface(in view: ForestARView) -> CGPoint? {
        guard let pet else { return nil }
        let offset = atan2(sin(displayedYaw - frontYaw), cos(displayedYaw - frontYaw))
        guard abs(offset) > 0.45 else { return nil }
        // The visible shoulder/back leaves sit behind the neck on the source
        // Z-up rig. Reproject them after each user turn instead of using a
        // fixed screen rectangle that would overlap the face at the front.
        let world = pet.convert(position: SIMD3<Float>(-0.08, 0, 0.12), to: nil)
        return view.project(world)
    }

    private func projectedPawTip(in view: ForestARView) -> CGPoint? {
        guard let pet else { return nil }
        // Rest-pose front-right toe from the selected RaisePawV3 mother asset.
        let world = pet.convert(position: SIMD3<Float>(0.265, -0.12, -0.48), to: nil)
        return view.project(world)
    }

    #if DEBUG
    func reportPawTouchAnchor() {
        guard previewAnimations[.raisePawV3] != nil else {
            view?.accessibilityValue = "Paw touch preview loading"
            return
        }
        guard let view, let anchor = projectedPawTip(in: view),
              view.bounds.width > 0, view.bounds.height > 0 else { return }
        view.accessibilityValue = String(format: "Paw touch anchor %.3f %.3f",
                                         anchor.x / view.bounds.width,
                                         anchor.y / view.bounds.height)
    }
    #endif
}

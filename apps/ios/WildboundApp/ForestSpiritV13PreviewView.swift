#if DEBUG
import Combine
import RealityKit
import SwiftUI
import UIKit

private struct USDJointPoseFile: Decodable {
    struct Frame: Decodable {
        let frame: Int
        let rotationsWXYZ: [[Float]]
        let translationsXYZ: [[Float]]
    }
    let joints: [String]
    let frames: [Frame]
    let fps: Float
}

@MainActor
final class ForestSpiritV13PreviewController: ObservableObject {
    @Published private(set) var status = "Loading"
    @Published private(set) var jumpReady = false
    @Published private(set) var runReady = false
    private let runProbe = ProcessInfo.processInfo.arguments.contains("-forestSpiritV13RunPreview")
    private let runAutoStart = ProcessInfo.processInfo.arguments.contains("-forestSpiritV13RunAutoStart")
    private let runJointTrace = ProcessInfo.processInfo.arguments.contains("-forestSpiritV13RunJointTrace")
    private let skinProbeV10 = ProcessInfo.processInfo.arguments.contains("-forestSpiritV10SkinProbeAutoStart")
        || ProcessInfo.processInfo.arguments.contains("-forestSpiritV10SampledSkinProbeAutoStart")
    private let skinProbeSampled = ProcessInfo.processInfo.arguments.contains("-forestSpiritV10SampledSkinProbeAutoStart")
    private let skinProbeAutoStart = ProcessInfo.processInfo.arguments.contains("-forestSpiritV13SkinProbeAutoStart")
        || ProcessInfo.processInfo.arguments.contains("-forestSpiritV10SkinProbeAutoStart")
        || ProcessInfo.processInfo.arguments.contains("-forestSpiritV10SampledSkinProbeAutoStart")
    private weak var view: ARView?
    private var turntable: Entity?
    private var mainEntity: Entity?
    private var fullJumpProbe: Entity?
    private var owner: Entity?
    private var idle: AnimationResource?
    private var jump: AnimationResource?
    private var run: AnimationResource?
    private var playback: AnimationPlaybackController?
    private var requests: [AnyCancellable] = []
    private var playbackID = UUID()
    private var skinProbeTimer: Timer?

    func configure(_ view: ARView) {
        self.view = view
        view.isAccessibilityElement = true
        view.accessibilityIdentifier = "forestSpiritV13PreviewPet"
        view.accessibilityLabel = runProbe ? "Forest Spirit v13 run preview" : "Forest Spirit v13 jump preview"
        view.accessibilityValue = status
        view.environment.background = .color(.clear)

        let anchor = AnchorEntity(world: .zero)
        view.scene.addAnchor(anchor)
        let camera = PerspectiveCamera()
        // Frame the full 48 cm forward jump, not just its start pose.
        camera.look(at: [0.24, 0, 0], from: [0.24, 0.42, 3.2], relativeTo: nil)
        anchor.addChild(camera)
        let key = DirectionalLight()
        key.light.intensity = 2_800
        key.look(at: .zero, from: [-1.8, 2.5, 2.2], relativeTo: nil)
        anchor.addChild(key)
        let fill = DirectionalLight()
        fill.light.intensity = 900
        fill.look(at: .zero, from: [1.8, 1.0, -1.2], relativeTo: nil)
        anchor.addChild(fill)

        let mainName = runProbe ? "ForestSpiritRunMainPreview" : "ForestSpiritV13Preview"
        guard let url = Bundle.main.url(forResource: mainName,
                                        withExtension: "usdz") else {
            setStatus("V13 asset missing")
            return
        }
        Entity.loadAsync(contentsOf: url)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { [weak self] completion in
                if case let .failure(error) = completion {
                    self?.setStatus("V13 load failed")
                    print("Forest Spirit v13 preview load failed: \(error)")
                }
            }, receiveValue: { [weak self] entity in
                guard let self else { return }
                let bounds = entity.visualBounds(relativeTo: entity)
                let dimension = max(bounds.extents.x, bounds.extents.y, bounds.extents.z)
                guard dimension > 0 else { self.setStatus("V13 model empty"); return }
                entity.position = -bounds.center
                let turntable = Entity()
                turntable.scale = SIMD3(repeating: 1.05 / dimension)
                // Side view makes the jump's +X root travel visible on screen.
                turntable.orientation = simd_quatf(angle: 0, axis: [0, 1, 0])
                anchor.addChild(turntable)
                turntable.addChild(entity)
                self.turntable = turntable
                self.mainEntity = entity
                self.installShadow(anchor: anchor, bounds: bounds,
                                   modelScale: 1.05 / dimension)
                guard let match = self.findAnimation("HeroIdle", in: entity) else {
                    self.setStatus("V13 idle missing")
                    return
                }
                self.owner = match.owner
                self.idle = match.animation
                self.playIdle()
                if self.runProbe { self.loadRun() } else { self.loadJump() }
            }).store(in: &requests)
    }

    func playRun() {
        guard let owner, let run else { setStatus("Run unavailable"); return }
        skinProbeTimer?.invalidate()
        playbackID = UUID()
        let current = playbackID
        playback?.stop()
        playback = owner.playAnimation(run.repeat(), transitionDuration: 0.12,
                                       startsPaused: false)
        setStatus("Previewing Run")
        if runJointTrace { sampleRunJoints(playbackID: current, count: 0) }
    }

    func playIsolatedSkinProbe() {
        let assetName = skinProbeV10 ? "ForestSpirit" : "ForestSpiritRunMainPreview"
        guard runProbe, let turntable,
              let url = Bundle.main.url(forResource: assetName,
                                        withExtension: "usdz") else {
            setStatus("Skin probe unavailable")
            return
        }
        skinProbeTimer?.invalidate()
        playbackID = UUID()
        playback?.stop()
        playback = nil
        Entity.loadAsync(contentsOf: url)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { [weak self] completion in
                if case let .failure(error) = completion {
                    self?.setStatus("Skin probe load failed")
                    print("Forest Spirit isolated skin probe load failed: \(error)")
                }
            }, receiveValue: { [weak self] entity in
                guard let self,
                      let model = self.findAnimation("HeroIdle", in: entity)?.owner as? ModelEntity,
                      let joint = model.jointNames.firstIndex(where: {
                          $0.hasSuffix(self.skinProbeSampled ? "/head" : "/front_l_upper")
                      }) else {
                    self?.setStatus("Skin probe body joint missing")
                    return
                }
                entity.position = -entity.visualBounds(relativeTo: entity).center
                self.mainEntity?.isEnabled = false
                self.fullJumpProbe?.removeFromParent()
                turntable.addChild(entity)
                self.fullJumpProbe = entity
                let basePosition = entity.position
                let base = model.jointTransforms
                var raised = base
                raised[joint].translation.x += 0.20
                if self.skinProbeSampled {
                    let definition = SampledAnimation<JointTransforms>(
                        jointNames: model.jointNames,
                        frames: [JointTransforms(base), JointTransforms(raised),
                                 JointTransforms(raised), JointTransforms(base)],
                        name: "IsolatedV10SkinSampledProbe",
                        frameInterval: 0.7,
                        isTranslationAnimated: true,
                        bindTarget: .jointTransforms
                    )
                    do {
                        let resource = try AnimationResource.generate(with: definition)
                        self.playback = model.playAnimation(resource.repeat(),
                                                            transitionDuration: 0,
                                                            startsPaused: false)
                    } catch {
                        self.setStatus("Sampled skin probe generation failed")
                        return
                    }
                }
                var raisedPhase = false
                let sampled = self.skinProbeSampled
                self.setStatus(self.skinProbeSampled
                               ? "Isolated v10 sampled skin probe running"
                               : (self.skinProbeV10
                                  ? "Isolated v10 skin probe running"
                                  : "Isolated skin probe running"))
                print("SKIN_PROBE asset=\(assetName) model=\(model.name)")
                self.skinProbeTimer = Timer.scheduledTimer(withTimeInterval: 0.7,
                                                           repeats: true) { [weak self, weak model] timer in
                    guard self != nil, let model else { timer.invalidate(); return }
                    raisedPhase.toggle()
                    if !sampled {
                        model.jointTransforms = raisedPhase ? raised : base
                    }
                    entity.position.x = basePosition.x + (raisedPhase ? 0.15 : 0)
                    print("SKIN_PROBE \(raisedPhase ? 1 : 0) \(Date().timeIntervalSince1970)")
                }
            }).store(in: &requests)
    }

    private func sampleRunJoints(playbackID current: UUID, count: Int) {
        guard current == playbackID, count < 30,
              let model = owner as? ModelEntity,
              let joint = model.jointNames.firstIndex(where: { $0.hasSuffix("front_l_upper") })
        else { return }
        print("RUN_SAMPLE \(count) \(Date().timeIntervalSince1970) \(model.jointTransforms[joint].rotation.vector)")
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.1) { [weak self] in
            self?.sampleRunJoints(playbackID: current, count: count + 1)
        }
    }

    func playJump() {
        guard let owner, let jump else { setStatus("Jump unavailable"); return }
        guard let initialRoot = rootTranslation() else {
            setStatus("Jump root unavailable")
            return
        }
        playbackID = UUID()
        let current = playbackID
        playback?.stop()
        playback = owner.playAnimation(jump, transitionDuration: 0.12,
                                       startsPaused: false)
        setStatus("Previewing Jump")
        sampleJumpRoot(initialRoot, playbackID: current,
                       until: Date().addingTimeInterval(max(0.3, jump.definition.duration)))
    }

    private func sampleJumpRoot(_ initialRoot: SIMD3<Float>, playbackID current: UUID,
                                until deadline: Date, observedMotion: Bool = false) {
        guard playbackID == current else { return }
        let moved = observedMotion || rootTranslation().map {
            simd_distance(initialRoot, $0) > 0.04
        } == true
        if Date() < deadline {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.08) { [weak self] in
                self?.sampleJumpRoot(initialRoot, playbackID: current,
                                     until: deadline, observedMotion: moved)
            }
            return
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { [weak self] in
            guard let self, self.playbackID == current else { return }
            self.playIdle()
            if moved {
                self.setStatus(self.idle == nil ? "Jump moved" : "Jump moved, idle restored")
            } else {
                self.setStatus("Jump root did not move")
            }
        }
    }

    func loadFullJumpProbe() {
        guard let turntable,
              let url = Bundle.main.url(forResource: "ForestSpiritV13FullJumpProbe",
                                        withExtension: "usdz") else {
            setStatus("Full jump probe missing")
            return
        }
        playbackID = UUID()
        playback?.stop()
        Entity.loadAsync(contentsOf: url)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { [weak self] completion in
                if case let .failure(error) = completion {
                    self?.setStatus("Full jump probe failed")
                    print("Forest Spirit full jump probe failed: \(error)")
                }
            }, receiveValue: { [weak self] entity in
                guard let self,
                      let match = self.findAnimation("DirectionalJumpCandidate", in: entity)
                else { self?.setStatus("Full jump action missing"); return }
                self.mainEntity?.isEnabled = false
                self.fullJumpProbe?.removeFromParent()
                entity.position = self.mainEntity?.position ?? .zero
                turntable.addChild(entity)
                self.fullJumpProbe = entity
                self.owner = match.owner
                self.jump = match.animation
                self.idle = nil
                self.jumpReady = true
                self.setStatus("Full jump probe ready")
            }).store(in: &requests)
    }

    func forceUSDFrame16() {
        guard let model = owner as? ModelEntity,
              let url = Bundle.main.url(forResource: "ForestSpiritV13JumpPoses",
                                        withExtension: "json"),
              let data = try? Data(contentsOf: url),
              let poses = try? JSONDecoder().decode(USDJointPoseFile.self, from: data),
              let frame = poses.frames.first(where: { $0.frame == 16 }),
              poses.joints.count == model.jointNames.count,
              frame.rotationsWXYZ.count == poses.joints.count,
              frame.translationsXYZ.count == poses.joints.count
        else { setStatus("USD pose unavailable"); return }
        playbackID = UUID()
        playback?.stop()
        var transforms = model.jointTransforms
        for (index, name) in model.jointNames.enumerated() {
            guard let source = poses.joints.firstIndex(of: name),
                  frame.rotationsWXYZ[source].count == 4,
                  frame.translationsXYZ[source].count == 3 else {
                setStatus("USD joint mismatch")
                return
            }
            let q = frame.rotationsWXYZ[source]
            let t = frame.translationsXYZ[source]
            transforms[index].rotation = simd_quatf(ix: q[1], iy: q[2], iz: q[3], r: q[0])
            transforms[index].translation = SIMD3(t[0], t[1], t[2])
        }
        model.jointTransforms = transforms
        setStatus("USD frame 16 applied")
    }

    func playSampledUSDJump() {
        guard let model = owner as? ModelEntity,
              let url = Bundle.main.url(forResource: "ForestSpiritV13JumpPoses",
                                        withExtension: "json"),
              let data = try? Data(contentsOf: url),
              let poses = try? JSONDecoder().decode(USDJointPoseFile.self, from: data),
              poses.fps > 0,
              poses.frames.count > 1,
              poses.joints.count == model.jointNames.count,
              Set(poses.joints) == Set(model.jointNames) else {
            setStatus("Sampled jump unavailable")
            return
        }
        let indices = model.jointNames.compactMap { poses.joints.firstIndex(of: $0) }
        guard indices.count == poses.joints.count else {
            setStatus("Sampled joint mismatch")
            return
        }
        let base = model.jointTransforms
        var frames: [JointTransforms] = []
        for frame in poses.frames {
            guard frame.rotationsWXYZ.count == indices.count,
                  frame.translationsXYZ.count == indices.count else {
                setStatus("Sampled frame mismatch")
                return
            }
            var transforms = base
            for (index, source) in indices.enumerated() {
                let q = frame.rotationsWXYZ[source]
                let t = frame.translationsXYZ[source]
                guard q.count == 4, t.count == 3 else {
                    setStatus("Sampled pose malformed")
                    return
                }
                transforms[index].rotation = simd_quatf(ix: q[1], iy: q[2], iz: q[3], r: q[0])
                transforms[index].translation = SIMD3(t[0], t[1], t[2])
            }
            frames.append(JointTransforms(transforms))
        }
        let definition = SampledAnimation<JointTransforms>(
            jointNames: model.jointNames,
            frames: frames,
            name: "ForestSpiritSampledJumpProbe",
            frameInterval: 1 / poses.fps,
            bindTarget: .jointTransforms
        )
        do {
            let resource = try AnimationResource.generate(with: definition)
            playbackID = UUID()
            playback?.stop()
            model.jointTransforms = base
            playback = model.playAnimation(resource, transitionDuration: 0,
                                           startsPaused: false)
            setStatus("Playing sampled USD jump")
        } catch {
            setStatus("Sampled jump generation failed")
            print("Forest Spirit sampled jump generation failed: \(error)")
        }
    }

    func holdApex() {
        guard let owner, let jump else { setStatus("Jump unavailable"); return }
        let initialRoot = rootTranslation()
        let initialFrontUpper = jointRotation(endingIn: "front_l_upper")
        playbackID = UUID()
        let current = playbackID
        playback?.stop()
        playback = owner.playAnimation(jump, transitionDuration: 0,
                                       startsPaused: false)
        // A wall-clock delay can land on any pose in a busy simulator. Seek to
        // frame 16 of the 30 fps source action for a reproducible visual gate.
        // Keep playback advancing extremely slowly after seeking. RealityKit
        // can expose updated joints before a paused skinned draw catches up.
        playback?.time = 15.0 / 30.0
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.04) { [weak self] in
            guard let self, self.playbackID == current else { return }
            self.playback?.speed = 0.01
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) { [weak self] in
            guard let self, self.playbackID == current,
                  let initialRoot, let currentRoot = self.rootTranslation(),
                  simd_distance(initialRoot, currentRoot) > 0.04 else {
                self?.setStatus("Jump root did not move")
                return
            }
            let rise = max(abs(currentRoot.y - initialRoot.y),
                           abs(currentRoot.z - initialRoot.z))
            guard rise > 0.10 else {
                self.setStatus("Jump root did not rise")
                return
            }
            guard let initialFrontUpper,
                  let currentFrontUpper = self.jointRotation(endingIn: "front_l_upper"),
                  self.jointChangeDegrees(from: initialFrontUpper,
                                          to: currentFrontUpper) > 10 else {
                self.setStatus("Jump foreleg did not move")
                return
            }
            self.setStatus("Jump apex held")
        }
    }

    func showSide() {
        turntable?.orientation = simd_quatf(angle: 0, axis: [0, 1, 0])
    }

    func showFront() {
        turntable?.orientation = simd_quatf(angle: -.pi / 2 + 0.30,
                                            axis: [0, 1, 0])
    }

    private func loadJump() {
        guard let url = Bundle.main.url(forResource: "ForestSpiritV13PreviewJump",
                                        withExtension: "usdz") else {
            setStatus("Jump asset missing")
            return
        }
        Entity.loadAsync(contentsOf: url)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { [weak self] completion in
                if case let .failure(error) = completion {
                    self?.setStatus("Jump load failed")
                    print("Forest Spirit v13 jump load failed: \(error)")
                }
            }, receiveValue: { [weak self] entity in
                guard let self,
                      let match = self.findAnimation("DirectionalJumpCandidate", in: entity)
                else { self?.setStatus("Jump clip missing"); return }
                self.jump = match.animation
                self.jumpReady = true
                self.setStatus("Animated, jump ready")
            }).store(in: &requests)
    }

    private func loadRun() {
        guard let url = Bundle.main.url(forResource: "ForestSpiritRunBoundPreview",
                                        withExtension: "usdz") else {
            setStatus("Run asset missing")
            return
        }
        Entity.loadAsync(contentsOf: url)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { [weak self] completion in
                if case let .failure(error) = completion {
                    self?.setStatus("Run load failed")
                    print("Forest Spirit v13 run load failed: \(error)")
                }
            }, receiveValue: { [weak self] entity in
                guard let self,
                      let match = self.findAnimation("RunBound", in: entity)
                else { self?.setStatus("Run clip missing"); return }
                self.run = match.animation
                self.runReady = true
                self.setStatus("Animated, run ready")
                if self.runAutoStart { self.playRun() }
                if self.skinProbeAutoStart { self.playIsolatedSkinProbe() }
            }).store(in: &requests)
    }

    private func playIdle() {
        guard let owner, let idle else { return }
        playback?.stop()
        playback = owner.playAnimation(idle.repeat(), transitionDuration: 0.2,
                                       startsPaused: false)
        setStatus(runReady ? "Animated, run ready" :
                  (jumpReady ? "Animated, jump ready" : "Animated"))
    }

    private func rootTranslation() -> SIMD3<Float>? {
        guard let model = owner as? ModelEntity,
              let index = model.jointNames.firstIndex(where: { $0 == "root" }) else {
            return nil
        }
        return model.jointTransforms[index].translation
    }

    private func jointRotation(endingIn name: String) -> simd_quatf? {
        guard let model = owner as? ModelEntity,
              let index = model.jointNames.firstIndex(where: {
                  $0.hasSuffix("/" + name)
              }) else { return nil }
        return model.jointTransforms[index].rotation
    }

    private func jointChangeDegrees(from first: simd_quatf,
                                    to second: simd_quatf) -> Float {
        let alignment = min(1, abs(simd_dot(first.vector, second.vector)))
        return 2 * acos(alignment) * 180 / Float.pi
    }

    private func installShadow(anchor: AnchorEntity, bounds: BoundingBox,
                               modelScale: Float) {
        guard let opacity = try? TextureResource.load(named: "ForestSpiritGroundShadow") else {
            return
        }
        var material = UnlitMaterial(color: UIColor(red: 0.025, green: 0.047,
                                                    blue: 0.030, alpha: 1))
        material.blending = .transparent(opacity: .init(texture: .init(opacity)))
        let diameter = GroundingShadowLayout.diameter(
            horizontalExtent: max(bounds.extents.x, bounds.extents.z),
            modelScale: modelScale
        )
        let shadow = ModelEntity(mesh: .generatePlane(width: diameter, depth: diameter),
                                 materials: [material])
        shadow.position = [-0.14, GroundingShadowLayout.groundY(
            verticalExtent: bounds.extents.y, modelScale: modelScale
        ), 0]
        anchor.addChild(shadow)
        // The review view needs a fixed floor reference even when its soft
        // shadow is nearly invisible against the dark background.
        let floor = ModelEntity(
            mesh: .generateBox(width: 1.9, height: 0.006, depth: 0.006),
            materials: [UnlitMaterial(color: UIColor(red: 0.37, green: 0.54,
                                                    blue: 0.43, alpha: 1))]
        )
        floor.position = [0, shadow.position.y, -0.12]
        anchor.addChild(floor)
    }

    private func findAnimation(_ name: String, in entity: Entity)
        -> (owner: Entity, animation: AnimationResource)? {
        if let animation = entity.availableAnimations.first(where: {
            $0.name?.contains(name) == true
        }) {
            return (entity, animation)
        }
        for child in entity.children {
            if let match = findAnimation(name, in: child) { return match }
        }
        return nil
    }

    private func setStatus(_ value: String) {
        status = value
        view?.accessibilityValue = value
    }
}

private struct ForestSpiritV13RealityView: UIViewRepresentable {
    let controller: ForestSpiritV13PreviewController

    func makeUIView(context: Context) -> ARView {
        let view = ARView(frame: .zero, cameraMode: .nonAR,
                          automaticallyConfigureSession: false)
        view.isOpaque = false
        view.backgroundColor = .clear
        controller.configure(view)
        return view
    }

    func updateUIView(_ view: ARView, context: Context) {}
}

struct ForestSpiritV13PreviewView: View {
    @Environment(\.dismiss) private var dismiss
    @StateObject private var controller = ForestSpiritV13PreviewController()
    private let runProbe = ProcessInfo.processInfo.arguments.contains("-forestSpiritV13RunPreview")

    var body: some View {
        ZStack {
            Color(red: 0.08, green: 0.14, blue: 0.13).ignoresSafeArea()
            GeometryReader { geometry in
                Ellipse()
                    .fill(Color.black.opacity(0.34))
                    .frame(width: 205, height: 38)
                    .blur(radius: 19)
                    .position(x: geometry.size.width / 2,
                              y: geometry.size.height * 0.67)
            }
            .allowsHitTesting(false)
            ForestSpiritV13RealityView(controller: controller).ignoresSafeArea()
            VStack {
                HStack {
                    Button("返回") { dismiss() }
                        .accessibilityIdentifier("closeForestSpiritV13Preview")
                    Spacer()
                    Text(runProbe ? "森灵 · 跑步试稿" : "森灵 · 跳跃试稿")
                }
                Spacer()
                if runProbe {
                    Button("跑步") { controller.playRun() }
                        .disabled(!controller.runReady)
                        .accessibilityIdentifier("forestSpiritV13Run")
                    Button("蒙皮诊断") { controller.playIsolatedSkinProbe() }
                        .disabled(!controller.runReady)
                        .accessibilityIdentifier("forestSpiritV13SkinProbe")
                } else {
                    HStack(spacing: 18) {
                        Button("跳跃") { controller.playJump() }
                            .disabled(!controller.jumpReady)
                            .accessibilityIdentifier("forestSpiritV13Jump")
                        Button("腾空定格") { controller.holdApex() }
                            .disabled(!controller.jumpReady)
                            .accessibilityIdentifier("forestSpiritV13ApexHold")
                    }
                    Button("整包对照") { controller.loadFullJumpProbe() }
                        .accessibilityIdentifier("forestSpiritV13FullJumpProbe")
                    Button("USD 第16帧") { controller.forceUSDFrame16() }
                        .accessibilityIdentifier("forestSpiritV13USDFrame16")
                    Button("采样跳跃") { controller.playSampledUSDJump() }
                        .accessibilityIdentifier("forestSpiritV13SampledJump")
                }
                HStack(spacing: 18) {
                    Button("侧面") { controller.showSide() }
                        .accessibilityIdentifier("forestSpiritV13Side")
                    Button("正面") { controller.showFront() }
                        .accessibilityIdentifier("forestSpiritV13Front")
                }
                Text(controller.status)
                    .font(.caption)
                    .accessibilityIdentifier("forestSpiritV13PreviewStatus")
                    .accessibilityValue(controller.status)
            }
            .foregroundStyle(.white)
            .padding(24)
        }
    }
}
#endif

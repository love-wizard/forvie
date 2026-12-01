#if DEBUG
import Combine
import RealityKit
import SwiftUI

final class DuskstarPreviewController: ObservableObject {
    @Published private(set) var status = "Loading"
    @Published private(set) var readyClips: Set<String> = []
    private weak var view: ARView?
    private var owner: Entity?
    private var idle: AnimationResource?
    private var clips: [String: AnimationResource] = [:]
    private var playback: AnimationPlaybackController?
    private var requests: [AnyCancellable] = []

    func configure(_ view: ARView) {
        self.view = view
        view.isAccessibilityElement = true
        view.accessibilityIdentifier = "duskstarPreviewPet"
        view.accessibilityLabel = "Duskstar Tapir preview"
        view.accessibilityValue = status
        view.environment.background = .color(.clear)

        let anchor = AnchorEntity(world: .zero)
        view.scene.addAnchor(anchor)
        let camera = PerspectiveCamera()
        camera.look(at: .zero, from: [0, 0.35, 2.75], relativeTo: nil)
        anchor.addChild(camera)
        let key = DirectionalLight()
        key.light.intensity = 2_800
        key.look(at: .zero, from: [-1.8, 2.5, 2.2], relativeTo: nil)
        anchor.addChild(key)
        let fill = DirectionalLight()
        fill.light.intensity = 900
        fill.look(at: .zero, from: [1.8, 1.0, -1.2], relativeTo: nil)
        anchor.addChild(fill)

        guard let url = Bundle.main.url(forResource: "DuskstarPreview", withExtension: "usdz") else {
            setStatus("Asset missing")
            return
        }
        Entity.loadAsync(contentsOf: url)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { [weak self] completion in
                if case .failure = completion { self?.setStatus("Load failed") }
            }, receiveValue: { [weak self] entity in
                guard let self else { return }
                let bounds = entity.visualBounds(relativeTo: entity)
                let dimension = max(bounds.extents.x, bounds.extents.y, bounds.extents.z)
                guard dimension > 0 else { self.setStatus("Empty model"); return }
                entity.position = -bounds.center
                entity.scale = SIMD3(repeating: 1.05 / dimension)
                anchor.addChild(entity)
                guard let match = self.findAnimation("Idle", in: entity) else {
                    self.setStatus("Static")
                    return
                }
                self.owner = match.owner
                self.idle = match.animation
                self.playIdle()
                self.loadClip("EarFlick")
                self.loadClip("CuriousLook")
            }).store(in: &requests)
    }

    func play(_ name: String) {
        guard let owner, let clip = clips[name] else { return }
        playback?.stop()
        playback = owner.playAnimation(clip, transitionDuration: 0.2, startsPaused: false)
        setStatus("Previewing \(name)")
    }

    private func playIdle() {
        guard let owner, let idle else { return }
        playback?.stop()
        playback = owner.playAnimation(idle.repeat(), transitionDuration: 0.2, startsPaused: false)
        setStatus("Animated")
    }

    private func loadClip(_ name: String) {
        guard let url = Bundle.main.url(forResource: "DuskstarPreview\(name)",
                                        withExtension: "usdz") else { return }
        Entity.loadAsync(contentsOf: url)
            .receive(on: DispatchQueue.main)
            .sink(receiveCompletion: { _ in }, receiveValue: { [weak self] entity in
                guard let self, let match = self.findAnimation(name, in: entity) else { return }
                self.clips[name] = match.animation
                self.readyClips.insert(name)
            }).store(in: &requests)
    }

    private func findAnimation(_ name: String, in entity: Entity)
        -> (owner: Entity, animation: AnimationResource)? {
        if let animation = entity.availableAnimations.first(where: { $0.name?.contains(name) == true }) {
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

private struct DuskstarRealityView: UIViewRepresentable {
    let controller: DuskstarPreviewController

    func makeUIView(context: Context) -> ARView {
        let view = ARView(frame: .zero, cameraMode: .nonAR, automaticallyConfigureSession: false)
        view.isOpaque = false
        view.backgroundColor = .clear
        controller.configure(view)
        return view
    }

    func updateUIView(_ view: ARView, context: Context) {}
}

struct DuskstarPreviewView: View {
    @Environment(\.dismiss) private var dismiss
    @StateObject private var controller = DuskstarPreviewController()

    var body: some View {
        ZStack {
            Color(red: 0.10, green: 0.10, blue: 0.15).ignoresSafeArea()
            DuskstarRealityView(controller: controller).ignoresSafeArea()
            VStack {
                HStack {
                    Button("返回") { dismiss() }
                        .accessibilityIdentifier("closeDuskstarPreview")
                    Spacer()
                    Text("暮星貘 · 动态试稿")
                }
                Spacer()
                HStack {
                    Button("摆耳") { controller.play("EarFlick") }
                        .disabled(!controller.readyClips.contains("EarFlick"))
                        .accessibilityIdentifier("duskstarEarFlick")
                    Button("探头") { controller.play("CuriousLook") }
                        .disabled(!controller.readyClips.contains("CuriousLook"))
                        .accessibilityIdentifier("duskstarCuriousLook")
                }
                Text(controller.status).font(.caption)
            }
            .foregroundStyle(.white)
            .padding(24)
        }
    }
}
#endif

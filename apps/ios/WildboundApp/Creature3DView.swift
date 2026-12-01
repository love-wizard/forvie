import SceneKit
import SwiftUI

struct Creature3DView: UIViewRepresentable {
    let controller: Creature3DController

    func makeUIView(context: Context) -> CreatureSCNView {
        let view = CreatureSCNView(frame: .zero)
        view.controller = controller
        view.scene = controller.scene
        view.pointOfView = controller.camera
        view.backgroundColor = .clear
        view.isOpaque = false
        view.antialiasingMode = .multisampling4X
        view.rendersContinuously = true
        view.allowsCameraControl = false
        controller.view = view
        return view
    }

    func updateUIView(_ uiView: CreatureSCNView, context: Context) {
        uiView.controller = controller
    }
}

final class CreatureSCNView: SCNView {
    weak var controller: Creature3DController?

    override func touchesBegan(_ touches: Set<UITouch>, with event: UIEvent?) {
        guard let point = touches.first?.location(in: self) else { return }
        controller?.touchBegan(at: point, in: self)
    }

    override func touchesMoved(_ touches: Set<UITouch>, with event: UIEvent?) {
        guard let point = touches.first?.location(in: self) else { return }
        controller?.touchMoved(to: point, in: self)
    }

    override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent?) {
        controller?.touchEnded()
    }

    override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent?) {
        controller?.cancelInteraction()
    }
}

final class Creature3DController {
    let scene = SCNScene()
    let camera = SCNNode()
    weak var view: SCNView?

    var reduceMotion = false {
        didSet {
            guard reduceMotion != oldValue else { return }
            if reduceMotion {
                creature.removeAction(forKey: "breathing")
                tailPivot.removeAction(forKey: "tail")
                creature.scale = SCNVector3(1, 1, 1)
                tailPivot.eulerAngles.z = 0
            } else {
                startIdleMotion()
            }
        }
    }

    private var interaction = InteractionStateMachine()
    private let creature = SCNNode()
    private let head = SCNNode()
    private let tailPivot = SCNNode()
    private var eyes: [SCNNode] = []
    private var touchStart: CGPoint?
    private var touchPoint: CGPoint?
    private var moved = false
    private var holdWork: DispatchWorkItem?
    private var lastLook = Date.distantPast

    private let moss = UIColor(red: 0.33, green: 0.50, blue: 0.41, alpha: 1)
    private let sage = UIColor(red: 0.55, green: 0.65, blue: 0.47, alpha: 1)
    private let ivory = UIColor(red: 0.86, green: 0.82, blue: 0.64, alpha: 1)
    private let amber = UIColor(red: 0.93, green: 0.67, blue: 0.35, alpha: 1)
    private let night = UIColor(red: 0.09, green: 0.18, blue: 0.17, alpha: 1)

    init() {
        buildScene()
        startIdleMotion()
    }

    private func material(_ color: UIColor, roughness: CGFloat = 0.9, metalness: CGFloat = 0) -> SCNMaterial {
        let result = SCNMaterial()
        result.lightingModel = .physicallyBased
        result.diffuse.contents = color
        result.roughness.contents = roughness
        result.metalness.contents = metalness
        return result
    }

    private func sphere(_ radius: CGFloat, scale: SCNVector3, color: UIColor, at position: SCNVector3, name: String? = "creaturePart") -> SCNNode {
        let geometry = SCNSphere(radius: radius)
        geometry.segmentCount = 32
        geometry.materials = [material(color)]
        let node = SCNNode(geometry: geometry)
        node.scale = scale
        node.position = position
        node.name = name
        node.castsShadow = true
        return node
    }

    private func cone(radius: CGFloat, height: CGFloat, color: UIColor, at position: SCNVector3) -> SCNNode {
        let geometry = SCNCone(topRadius: 0.015, bottomRadius: radius, height: height)
        geometry.radialSegmentCount = 32
        geometry.materials = [material(color)]
        let node = SCNNode(geometry: geometry)
        node.position = position
        node.name = "creaturePart"
        node.castsShadow = true
        return node
    }

    private func buildScene() {
        scene.background.contents = UIColor.clear
        scene.rootNode.addChildNode(creature)
        creature.name = "creatureRoot"

        let body = sphere(1, scale: SCNVector3(0.77, 0.93, 0.61), color: sage, at: SCNVector3(0, -0.05, 0))
        creature.addChildNode(body)
        creature.addChildNode(sphere(1, scale: SCNVector3(0.47, 0.62, 0.18), color: ivory, at: SCNVector3(0, -0.13, 0.57)))

        for x in [-0.47 as Float, 0.47] {
            let leg = sphere(1, scale: SCNVector3(0.21, 0.51, 0.23), color: moss, at: SCNVector3(x, -0.73, 0.22))
            creature.addChildNode(leg)
            creature.addChildNode(sphere(1, scale: SCNVector3(0.26, 0.15, 0.33), color: moss, at: SCNVector3(x, -1.12, 0.40)))
        }

        head.position = SCNVector3(0, 0.89, 0.22)
        creature.addChildNode(head)
        head.addChildNode(sphere(1, scale: SCNVector3(0.62, 0.57, 0.54), color: sage, at: SCNVector3(0, 0, 0)))
        head.addChildNode(sphere(1, scale: SCNVector3(0.38, 0.25, 0.30), color: ivory, at: SCNVector3(0, -0.20, 0.48)))
        head.addChildNode(sphere(1, scale: SCNVector3(0.10, 0.07, 0.06), color: night, at: SCNVector3(0, -0.13, 0.77)))

        for x in [-0.42 as Float, 0.42] {
            let ear = cone(radius: 0.24, height: 0.75, color: moss, at: SCNVector3(x, 0.65, -0.04))
            ear.eulerAngles.z = x < 0 ? 0.18 : -0.18
            head.addChildNode(ear)
            let inner = cone(radius: 0.13, height: 0.53, color: amber, at: SCNVector3(x, 0.65, 0.15))
            inner.eulerAngles.z = ear.eulerAngles.z
            head.addChildNode(inner)
            let eye = sphere(1, scale: SCNVector3(0.09, 0.12, 0.06), color: night, at: SCNVector3(x * 0.61, 0.06, 0.51))
            head.addChildNode(eye)
            let glint = sphere(1, scale: SCNVector3(0.027, 0.034, 0.022), color: amber, at: SCNVector3(-0.018, 0.025, 0.052))
            eye.addChildNode(glint)
            eyes.append(eye)
            // Subtle branch antlers keep the silhouette rooted in the wild.
            let branch = cone(radius: 0.035, height: 0.43, color: amber, at: SCNVector3(x * 1.18, 0.72, -0.18))
            branch.eulerAngles.z = x < 0 ? 0.36 : -0.36
            head.addChildNode(branch)
        }

        tailPivot.position = SCNVector3(0.45, -0.28, -0.36)
        creature.addChildNode(tailPivot)
        tailPivot.addChildNode(sphere(1, scale: SCNVector3(0.40, 0.22, 0.25), color: moss, at: SCNVector3(0.25, 0.15, 0)))
        tailPivot.addChildNode(sphere(1, scale: SCNVector3(0.28, 0.25, 0.25), color: sage, at: SCNVector3(0.51, 0.33, 0)))
        tailPivot.addChildNode(sphere(1, scale: SCNVector3(0.15, 0.17, 0.16), color: ivory, at: SCNVector3(0.68, 0.45, 0)))

        for (x, y, z) in [(-0.52 as Float, 0.19 as Float, 0.34 as Float), (0.51, 0.25, 0.32)] {
            let mark = sphere(1, scale: SCNVector3(0.12, 0.045, 0.025), color: moss, at: SCNVector3(x, y, z))
            creature.addChildNode(mark)
        }
        head.addChildNode(sphere(1, scale: SCNVector3(0.14, 0.045, 0.025), color: amber, at: SCNVector3(0, 0.33, 0.45)))

        for (radius, alpha) in [(1.25 as CGFloat, 0.18 as CGFloat)] {
            let disc = SCNCylinder(radius: radius, height: 0.008)
            let shade = SCNMaterial()
            shade.lightingModel = .constant
            shade.diffuse.contents = UIColor.black.withAlphaComponent(alpha)
            shade.isDoubleSided = true
            disc.materials = [shade]
            let node = SCNNode(geometry: disc)
            node.position = SCNVector3(0, -1.27, 0)
            scene.rootNode.addChildNode(node)
        }

        let key = SCNLight()
        key.type = .spot
        key.intensity = 150
        key.spotInnerAngle = 55
        key.spotOuterAngle = 95
        key.castsShadow = false
        let keyNode = SCNNode()
        keyNode.light = key
        keyNode.position = SCNVector3(-3, 5, 5)
        keyNode.look(at: SCNVector3(0, 0, 0))
        scene.rootNode.addChildNode(keyNode)

        let fill = SCNLight()
        fill.type = .omni
        fill.color = UIColor(red: 0.57, green: 0.77, blue: 0.72, alpha: 1)
        fill.intensity = 45
        let fillNode = SCNNode()
        fillNode.light = fill
        fillNode.position = SCNVector3(3, 2, 2)
        scene.rootNode.addChildNode(fillNode)

        let ambient = SCNLight()
        ambient.type = .ambient
        ambient.color = UIColor(red: 0.30, green: 0.39, blue: 0.36, alpha: 1)
        ambient.intensity = 80
        let ambientNode = SCNNode()
        ambientNode.light = ambient
        scene.rootNode.addChildNode(ambientNode)

        camera.camera = SCNCamera()
        camera.camera?.fieldOfView = 48
        camera.position = SCNVector3(0, 1.45, 6.7)
        camera.look(at: SCNVector3(0, 0.22, 0))
        scene.rootNode.addChildNode(camera)
    }

    private func startIdleMotion() {
        let breathe = SCNAction.sequence([
            .scale(to: 1.025, duration: 1.8),
            .scale(to: 1, duration: 1.8)
        ])
        creature.runAction(.repeatForever(breathe), forKey: "breathing")
        tailPivot.runAction(.repeatForever(.sequence([
            .rotateTo(x: 0, y: 0, z: 0.16, duration: 1.7),
            .rotateTo(x: 0, y: 0, z: -0.08, duration: 1.7)
        ])), forKey: "tail")
        scheduleBlink()
    }

    private func scheduleBlink() {
        guard !reduceMotion else { return }
        let wait = SCNAction.wait(duration: Double.random(in: 2.5...5))
        head.runAction(.sequence([wait, .run { [weak self] _ in
            guard let self, !self.reduceMotion, self.interaction.state == .idle else {
                self?.scheduleBlink()
                return
            }
            for eye in self.eyes {
                eye.runAction(.customAction(duration: 0.22) { node, elapsed in
                    let progress = Float(elapsed / 0.22)
                    let openness = progress < 0.4
                        ? 1 - 0.85 * progress / 0.4
                        : 0.15 + 0.85 * (progress - 0.4) / 0.6
                    node.scale = SCNVector3(0.09, 0.12 * openness, 0.06)
                })
            }
            self.scheduleBlink()
        }]), forKey: "blinkLoop")
    }

    func touchBegan(at point: CGPoint, in view: SCNView) {
        guard hitCreature(point, in: view) else { return }
        touchStart = point
        touchPoint = point
        moved = false
        interaction.send(.look)
        look(at: point, in: view)
        holdWork?.cancel()
        let work = DispatchWorkItem { [weak self] in
            guard let self, self.touchStart != nil, !self.moved else { return }
            self.interaction.send(.beginHold)
            self.creature.runAction(.moveBy(x: 0, y: 0.18, z: 0, duration: 0.20))
            SensoryFeedback.shared.lift()
        }
        holdWork = work
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.27, execute: work)
    }

    func touchMoved(to point: CGPoint, in view: SCNView) {
        guard let start = touchStart else { return }
        touchPoint = point
        let dx = point.x - start.x
        let dy = point.y - start.y
        if hypot(dx, dy) > 12 { moved = true }
        if interaction.state == .held {
            creature.position = SCNVector3(
                Float(max(-1.1, min(1.1, dx * 0.007))),
                Float(max(-0.05, min(1.35, -dy * 0.007 + 0.18))),
                0
            )
            creature.eulerAngles.z = Float(max(-0.17, min(0.17, -dx * 0.0015)))
            creature.eulerAngles.y = Float(max(-0.55, min(0.55, dx * 0.004)))
        } else if moved {
            holdWork?.cancel()
            interaction.send(.beginPet)
            look(at: point, in: view)
            head.eulerAngles.z = Float(max(-0.11, min(0.11, dx * 0.001)))
            SensoryFeedback.shared.pet()
        }
    }

    func touchEnded() {
        holdWork?.cancel()
        guard let start = touchStart else { return }
        let wasHeld = interaction.state == .held
        touchStart = nil
        touchPoint = nil
        if !moved && !wasHeld, start.y < (view?.bounds.midY ?? 0) {
            interaction.send(.poke)
            head.runAction(.sequence([
                .moveBy(x: 0, y: 0.08, z: -0.06, duration: 0.10),
                .moveBy(x: 0, y: -0.08, z: 0.06, duration: 0.20)
            ]))
            SensoryFeedback.shared.poke()
        }
        settle(landed: wasHeld)
    }

    func cancelInteraction() {
        holdWork?.cancel()
        guard touchStart != nil || interaction.state != .idle else { return }
        let wasHeld = interaction.state == .held
        touchStart = nil
        touchPoint = nil
        interaction.send(.cancel)
        settle(landed: wasHeld)
    }

    private func settle(landed: Bool) {
        interaction.send(.release)
        creature.removeAction(forKey: "settle")
        let reset = SCNAction.group([
            .move(to: SCNVector3Zero, duration: reduceMotion ? 0.05 : 0.38),
            .rotateTo(x: 0, y: 0, z: 0, duration: reduceMotion ? 0.05 : 0.38)
        ])
        creature.runAction(reset, forKey: "settle")
        head.runAction(.rotateTo(x: 0, y: 0, z: 0, duration: 0.26))
        if landed { SensoryFeedback.shared.land() }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.42) { [weak self] in
            self?.interaction.send(.recoverFinished)
        }
    }

    private func look(at point: CGPoint, in view: SCNView) {
        guard Date().timeIntervalSince(lastLook) > 0.03 else { return }
        lastLook = Date()
        let x = Float((point.x / max(view.bounds.width, 1) - 0.5) * 0.25)
        let y = Float((point.y / max(view.bounds.height, 1) - 0.5) * 0.12)
        SCNTransaction.begin()
        SCNTransaction.animationDuration = 0.18
        head.eulerAngles.y = x
        head.eulerAngles.x = y
        SCNTransaction.commit()
    }

    private func hitCreature(_ point: CGPoint, in view: SCNView) -> Bool {
        for result in view.hitTest(point, options: [.firstFoundOnly: false]) {
            var node: SCNNode? = result.node
            while let current = node {
                if current === creature { return true }
                node = current.parent
            }
        }
        return false
    }
}

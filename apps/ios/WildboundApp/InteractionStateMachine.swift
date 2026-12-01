import Foundation

enum CreatureState: Equatable {
    case idle
    case attentive
    case petting
    case held
    case poked
    case recovering
}

enum CreatureEvent {
    case look
    case beginPet
    case beginHold
    case poke
    case release
    case cancel
    case recoverFinished
}

struct InteractionStateMachine {
    private(set) var state: CreatureState = .idle

    @discardableResult
    mutating func send(_ event: CreatureEvent) -> CreatureState {
        switch event {
        case .look:
            if state == .idle { state = .attentive }
        case .beginPet:
            if state != .held { state = .petting }
        case .beginHold:
            state = .held
        case .poke:
            if state != .held && state != .petting { state = .poked }
        case .release, .cancel:
            if state != .idle { state = .recovering }
        case .recoverFinished:
            if state == .recovering || state == .poked || state == .attentive {
                state = .idle
            }
        }
        return state
    }
}

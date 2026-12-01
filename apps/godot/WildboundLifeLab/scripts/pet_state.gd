extends RefCounted
class_name PetStateMachine

enum State { IDLE, ATTENTIVE, PETTING, HELD, ROTATING, RECOVERING }
enum Event { LOOK, BEGIN_PET, BEGIN_HOLD, BEGIN_ROTATE, RELEASE, RECOVERED }

var state: State = State.IDLE

func send(event: Event) -> void:
	match event:
		Event.LOOK:
			if state == State.IDLE:
				state = State.ATTENTIVE
		Event.BEGIN_PET:
			if state == State.ATTENTIVE or state == State.PETTING:
				state = State.PETTING
		Event.BEGIN_HOLD:
			if state == State.ATTENTIVE:
				state = State.HELD
		Event.BEGIN_ROTATE:
			if state == State.ATTENTIVE or state == State.ROTATING:
				state = State.ROTATING
		Event.RELEASE:
			if state != State.IDLE:
				state = State.RECOVERING
		Event.RECOVERED:
			if state == State.RECOVERING:
				state = State.IDLE

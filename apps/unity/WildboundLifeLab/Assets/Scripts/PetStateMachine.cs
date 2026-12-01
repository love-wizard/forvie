namespace Wildbound
{
    public enum PetState { Idle, Attentive, Petting, Held, Recovering }
    public enum PetEvent { Look, BeginPet, BeginHold, Release, Cancel, Recovered }

    public sealed class PetStateMachine
    {
        public PetState State { get; private set; } = PetState.Idle;

        public PetState Send(PetEvent eventType)
        {
            switch (eventType)
            {
                case PetEvent.Look:
                    if (State == PetState.Idle) State = PetState.Attentive;
                    break;
                case PetEvent.BeginPet:
                    if (State != PetState.Held) State = PetState.Petting;
                    break;
                case PetEvent.BeginHold:
                    State = PetState.Held;
                    break;
                case PetEvent.Release:
                case PetEvent.Cancel:
                    if (State != PetState.Idle) State = PetState.Recovering;
                    break;
                case PetEvent.Recovered:
                    if (State == PetState.Recovering) State = PetState.Idle;
                    break;
            }
            return State;
        }
    }
}

using NUnit.Framework;

namespace Wildbound.Tests
{
    public sealed class PetStateMachineTests
    {
        [Test]
        public void PettingAndReleaseReturnToIdle()
        {
            var machine = new PetStateMachine();
            Assert.AreEqual(PetState.Attentive, machine.Send(PetEvent.Look));
            Assert.AreEqual(PetState.Petting, machine.Send(PetEvent.BeginPet));
            Assert.AreEqual(PetState.Recovering, machine.Send(PetEvent.Release));
            Assert.AreEqual(PetState.Idle, machine.Send(PetEvent.Recovered));
        }

        [Test]
        public void HoldTakesPriorityUntilRelease()
        {
            var machine = new PetStateMachine();
            Assert.AreEqual(PetState.Held, machine.Send(PetEvent.BeginHold));
            Assert.AreEqual(PetState.Held, machine.Send(PetEvent.BeginPet));
            Assert.AreEqual(PetState.Recovering, machine.Send(PetEvent.Cancel));
            Assert.AreEqual(PetState.Idle, machine.Send(PetEvent.Recovered));
        }
    }
}

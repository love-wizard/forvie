# Forest Spirit ear-tip touch, side-view simulator check

`LifeLabUITests.testEarTipTapAtSideViewMovesEarsAndReturnsToIdle` launched the shipped character at the fixed side yaw, tapped the same projected ear region as the quarter-view check, required measured ear-joint movement, and waited for idle recovery. The targeted iPhone 17 simulator test passed on 2026-12-11.

The same-run [before](before.jpg), [reacting](reacting.jpg), and [recovered](recovered.jpg) phone frames show a head turn and return. The ear changes position, but these stills cannot separate its own recoil from the head turn. The voice caption remains visible after the pose has recovered.

The [continuous phone-scale capture](side-ear-phone.mp4) was recorded from the foreground iPhone 17 simulator using a temporary Debug trigger that called the same `touchBegan`/`touchEnded` controller path. That trigger was removed after recording; the real coordinate tap was covered by the UI test. On normal phone-size playback, the independent ear recoil is too subtle to read clearly. A close crop makes it visible, but is not the product viewing condition.

**Decision:** side-view touch dispatch, measured joint motion, and idle recovery pass the simulator interaction check. Side-view visual acceptance fails because the ear reaction lacks clarity at phone scale. Physical-device testing remains open. Do not count this as a finished interaction.

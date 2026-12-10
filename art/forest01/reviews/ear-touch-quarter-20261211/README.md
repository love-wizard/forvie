# Forest Spirit ear-tip touch, quarter-view simulator check

The integrated iOS test `LifeLabUITests.testEarTipTapAtQuarterViewMovesEarsAndReturnsToIdle` launched the shipped Forest Spirit at a fixed quarter yaw, tapped the ear-tip region, required measured ear-joint motion, and waited for idle recovery. It passed on 2026-12-11.

The same-run [before](before.jpg), [reacting](reacting.jpg), and [recovered](recovered.jpg) screenshots were reviewed at phone framing. The head turns to a listening pose and returns to its starting pose. The voice caption remains on screen in the recovered frame, independently of the animation state. These stills do not show the ear recoil's full arc or prove a smooth transition.

**Decision:** integrated touch and recovery pass; quarter-view continuous visual and physical-device gates remain untested. Capture normal-speed foreground playback before accepting this view.

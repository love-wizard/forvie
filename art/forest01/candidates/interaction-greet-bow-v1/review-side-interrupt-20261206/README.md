# Greet bow: side-view touch interruption

This is a **Debug simulator review**, not production or physical-device approval. The selected formal `ForestSpirit.usdz` and the Debug preview asset were not changed for this review.

## Same-run phone stills

`LifeLabUITests/testGreetBowSideTouchInterruptsClosedEyeHold()` launches the fixed side yaw, waits for the imported `GreetBow` to report a closed-eye, moved-head hold, taps the body, then checks the tail reaction and that the cancelled bow never reports a stale completion. The iPhone 17 simulator run `Test-Wildbound-2026.12.06_15-48-59-+0800.xcresult` passed **1/1**. Its three screenshots were exported with `xcresulttool`; [manifest](manifest.json) records their attachment names and timestamps:

- [Closed-eye hold](E3FCD52E-057B-4CE3-BB8E-DCC8490EED4F.png)
- [After body touch](66C42F01-2D49-457A-B909-688FF23991FC.png)
- [Recovered stance](17FC09A8-00CD-4363-925A-304ADBF30C3C.png)

I inspected all three at full phone framing. The side eye is closed in the hold and open after the tap, the head returns upright, and the body/ear material does not turn black. These stills do not prove the timing between states.

## Continuous review

XCTest's own UI session was not visible to `simctl io recordVideo`: a recording made during the test showed the simulator home screen despite valid screenshot attachments. To review a live continuous transition, launch the installed Debug app on the **booted foreground simulator** with `-forestSpiritGreetBowPreview -forestSpiritGreetBowSidePreview -disableAmbientPetMotion`, record that display with `simctl io`, and tap the visible model only after accessibility reports `Previewing GreetBow, eyes closed, head moved`. A directly controlled run reported `Tail responded` after the tap. The short [phone-scale video](side-hold-tap-phone.mp4), [phone contact sheet](side-hold-tap-phone-contact.png), [character crop](side-hold-tap-valid-action.mp4), and [10 fps source-frame sheet](side-hold-tap-valid-contact.png) preserve that run; the long raw recording was deleted after trimming to save disk.

The side sequence shows a readable bow, closed-eye hold, touch response and upright return without a black surface flash. The half-eye bridge is fleeting at phone size and the side eye still reads as a quick closed-to-open change. **Side interruption remains a visual candidate** pending a more legible lid transition, ear/chest art cleanup and physical-iPhone review. Do not infer a broad interaction or D06/D07/D08 pass from this one path.

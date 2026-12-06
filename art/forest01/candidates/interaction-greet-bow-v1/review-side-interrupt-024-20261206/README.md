# Side-eye interruption timing probe: rejected

The proposal was to extend the Debug-only closed → half → open bow-interruption bridge from 0.12 s to 0.24 s. This was a **diagnostic probe**; its Swift timing and temporary frame-capture instrumentation were reverted after review. Neither the selected formal USDZ nor the Debug asset changed.

The side bow UI test triggered the body touch immediately after the accessibility hold state (before taking an XCTest screenshot). In a targeted iPhone 17 simulator run, it passed **1/1**. Opt-in Debug instrumentation used RealityKit `ARView.snapshot(saveToHDR:completion:)` to request four pet-render frames after touch. Each adjacent text file records the actual request/completion times and `faceIsOpen` at the request. The resulting captures have a transparent view rendered on black; they do **not** include the whole phone UI and are evidence only for the eye and character pose.

| Requested frame | Actual request / completion | Face state at request | Visual reading |
| --- | --- | --- | --- |
| [40 ms](frame-40.png) | 0.040 / 0.086 s | half (`false`) | amber iris still exposed |
| [120 ms](frame-120.png) | 0.125 / 0.165 s | half (`false`) | reads nearly open from side |
| [200 ms](frame-200.png) | 0.206 / 0.248 s | half (`false`) | reads nearly open from side |
| [320 ms](frame-320.png) | 0.323 / 0.369 s | open (`true`) | open eye |

I inspected all four full-character frames, especially the 120/200 ms half and 320 ms open states. Even with the half-eye atlas active for two measured captures, its side-view lid/iris silhouette is too close to open. **Visual reject:** longer hold alone cannot make the transition legible. Repair the half-eye artwork or deforming lid on the actual visible face surface, then repeat front/side phone-scale review and an uninterrupted normal-speed clip. The existing 0.12 s Debug behavior remains selected for now; this probe is not D06/D08 acceptance.

The temporary snapshot path was useful because `simctl io recordVideo` can see the simulator home screen while XCTest owns the UI, and the macOS desktop was locked. For future probes, request frames inside the app, record requested and completed timestamps plus the face state, export from the app's simulator container, and remove the instrumentation after review. A returned snapshot is a rendered frame, not proof of the timing between captured frames.

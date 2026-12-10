# Forest Spirit production retrospective — 2026-12-11

Scope: the 2026-12-07 through 2026-12-11 run, jump, face and touch work. This is a process review, not an acceptance of any candidate.

## Outcome

The formal iOS pet still uses the v10 mother. Automatic blink and petting comfort are integrated; a look-around idle passed simulator playback and return but still lacks device and interruption review. The current run reads as a bounce and fails continuous simulator presentation; the in-place jump plays but has a straight airborne hind leg and 2.53 cm of new mesh floor penetration. Side ear touch is too subtle at phone size. The other requested expressions and interactions remain unfinished. See the [current delivery status](../README.md) and [full-cycle run presentation check](run-render-path-20261211/README.md).

## Where the process went wrong

1. **Animation was tuned before its deforming surface was ready.** Repeated knee, paw target, weight and timing changes could not make the narrow, layered hind-leg surface show a natural bend. The later topology studies confirmed a larger hip-to-paw rebuild is needed. Deep-bend neutral/peak images should have been the entry gate before making a run or jump cycle.
2. **A passing technical check was repeatedly treated as progress toward visual acceptance.** Closed loops, contact numbers, matching 31-joint USD bindings, `usdchecker` and passing iOS UI tests did not make the pet visibly run. The normal-speed phone recording exposed the failure. Every report must state separate structural, visual, runtime and device verdicts.
3. **Renderer diagnosis continued after independent probes gave the same answer.** A prior two-frame static-mesh probe, `RealityView` and SceneKit comparison already showed brief movement followed by a held image in the simulator. The later 25-frame entity-toggle and model-swap experiments confirmed irregular or frozen presentation but did not create a shippable route. Stop timing and component-switch variants until a physical iPhone or a materially different import path gives new evidence.
4. **Exploration spread across too many fronts.** Run, jump, hind topology, mouth, ears and several interactions advanced together, so many rejected candidates and diagnostic commits accumulated while the product checklist barely moved. Between Dec 7 and Dec 11, 58 commit subjects include roughly 40 diagnostic or rejection records and only a few explicit integration records; that classification is based on subject wording, not a measure of engineering hours.
5. **The UniMate experiment answered a narrower question than the product needed.** Two prompts ran on its example robot on this Mac, but neither gave a readable quadruped gait. Forest Spirit was never preprocessed or retargeted. With no commercial license, the result is only an internal research reference; it did not produce the run or jump shipped in Wildbound.

## Changed work order

1. Freeze one user-visible outcome at a time and write its phone-size acceptance pose before implementation.
2. Check the source mesh in neutral and deepest required bend. If the outer skin cannot form the intended silhouette, repair that source before adding keys, USDZ packages or App code.
3. For a candidate that passes the source visual gate, make one complete clip and review it at normal speed. After one failed direct correction with the same cause, stop parameter variants and change the underlying surface or presentation path.
4. Validate the exported package against the formal mother, then check the actual product scene on a phone-size capture. Use known-good shipped motion as a control. Only after visible playback passes should full regression, interruption and real-device checks run.
5. Keep an explicit accepted/failed/untested table for each D06/D07/D08 item. A Debug preview, diagnostic recording or passing callback cannot advance an item to production.

The immediate production dependency is the connected, visible hind-leg surface and its deformation under a deep bend. Separately, continuous playback needs a trustworthy target-device path. The next candidate should be judged against those two gates before any new run timing work.

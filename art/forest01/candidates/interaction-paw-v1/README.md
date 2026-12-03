# Forest Spirit paw touch candidate

`RaisePawV3` is an editable, animation-only candidate. Its recipe is `raise-paw-recipe-v3.json`, Blender source is `raise-paw-v3.blend`, and exported package is `raise-paw-v3.usdz`. It was authored locally without UniMate weights or generated motion.

The iOS Debug probe projects the resting front-right paw tip into the live view and classifies a short tap near that point. Two iPhone 17 simulator UI tests passed: direct front touch and fixed three-quarter touch. They measured the front-right lower-leg response, idle recovery, and preservation of the adjacent body tap. The six full-screen frames are in [`simulator-touch-v1`](simulator-touch-v1/manifest.json).

**Visual decision: rejected for production.** Front view shows lift and recovery, but in the three-quarter phone view the lifted paw overlaps the dark chest leaf and the other foreleg. The pose reads as doubled feet rather than an offered paw. Bone-angle assertions and a valid touch classification cannot resolve this. The asset stays Debug-only; Release excludes it.

Next revision should separate the raised paw from both chest leaves and the planted foreleg in the phone silhouette. Review continuous front and three-quarter playback and the return seam, then repeat live touch, interruption, Reduce Motion, and device checks before promotion.

# Connected-mouth opening study, 2026-12-11

**Decision: visual reject. Do not export or integrate.** The starting point was the neutral-parity `connected-face-base-v1.blend` (31 bones, 14,958 triangles). A cut centered at local y=-0.040 m landed under the cheek. Fixed-camera surface landmarks moved the cut to y=-0.085 m, z=0.084 m below the nose.

The connected cut created a `MouthOpen` Shape Key and a closed cavity. Front-ray UV transfer put dark atlas stripes on the neutral lip; a single cream sample removed those stripes. Recessing the moving lip and changing its full-open edge from a straight band to a rounded arc reduced the side protrusion, but the [front neutral](front-neutral.jpg) retains a fine crossed seam and the [front open](front-open.jpg) and [side open](side-open.jpg) show a pointed dark hole and exposed black tip. The generated boundary has only 14 uneven vertices, and the result reaches 15,150 triangles, above the 15,000 budget.

This rules out more position, UV or amplitude tuning of the same oval face cut. The next editable mouth needs an intentional lip loop on the actual visible muzzle silhouette, a side-safe cavity, and room in the triangle budget. Recheck neutral, half, full and recovery from front, side and three-quarter cameras at phone size before any USDZ packaging.

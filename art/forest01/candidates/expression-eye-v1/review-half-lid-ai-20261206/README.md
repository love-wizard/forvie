# Half eyelid shape study — rejected UV atlas

Status: **concept reference only**. Nothing here is a production texture or an approved D06 expression.

The front and side concepts show a curved cream upper lid covering most of the amber iris, with a small lower iris crescent. They communicate a clearer half blink than the current hard horizontal line. They were generated from the existing front/side half-eye closeups and the approved mobile character image. The concepts are illustrations, so their facial geometry and markings are not exact representations of the rigged asset.

`rejected-atlas.png` is an image-generated edit of `../half-eye-3d-v3.png` using those concepts as references. The [atlas audit](atlas-audit.json) rejects it immediately: the source is 1024 × 1024, while the edit is 1254 × 1254. Visual inspection also shows changed face boundaries and extra color outside the UV island. Its eye appearance must **not** be imported into the USDZ or iOS app from this PNG.

Next: create the eyelid on a registered 1024 × 1024 atlas or as connected 3D lid geometry. Require exact source dimensions, alpha, and pixels outside the two eye masks before rendering front, side, 3/4 and phone-size open → half → closed → open states. The shape target is a curved, attached lid rather than a straight iris cutoff or a floating cream patch. Keep the shipped half-eye asset unchanged until that visual and device review passes.

# Rig reference fox

`bake3d-fox-animated.glb` is a **reference asset**, selectable only by setting `WILDBOUND_REFERENCE_FOX=1` before launching the Godot demo. Forest 01 remains the default pet.

Source: [Bake3D free 3D models](https://bake3d.ai/free-3d-models), downloaded 2026-11-25. The creator lists the fox under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with commercial use permitted and attribution required. Required credit: “Fox” by Bake3D (https://bake3d.ai), licensed under CC BY 4.0. The GLB is unmodified.

The reference has one skinned fox mesh, 29 bones, and `Walk`, `Tail wag`, and `Look around` clips. The matching Godot captures are in `art/forest01/bake3d-rig-reference-preview.png` and `bake3d-rig-reference-return.mp4`. Its topology and deformation are cleaner than the Pixal3D Forest 01 mesh, but its simple cartoon styling, sharp colour contrast, and lack of a jump animation make it unsuitable as the final Forest 01 character. The return capture uses Godot's root hop and yaw, not a native jump clip.

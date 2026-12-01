# Forest 01 terrain assets

`leafy_grass_*_2k.jpg` comes from [Poly Haven Leafy Grass](https://polyhaven.com/a/leafy_grass), authored by Charlotte Baglioni, under CC0. The Godot ground shader fades the photographed material into the distant forest plate. The ground plane receives the fox's real-time shadow.

`rock_moss_set_01/` contains the 2K glTF rock set from [Poly Haven Rock Moss Set 01](https://polyhaven.com/a/rock_moss_set_01), authored by Kless Gyzen, under CC0. `moss-rock-prop.glb` extracts one of its six rocks through `script/build-forest-rock-prop.py` for foreground placement.

`fern_02/` contains the 1K glTF fern set from [Poly Haven Fern 02](https://polyhaven.com/a/fern_02), under [Poly Haven's CC0 license](https://polyhaven.com/license). `fern-prop.glb` extracts the `fern_02_b` clump through `script/build-forest-fern-prop.py`; four instances add foreground and midground parallax around the fox.

The 3D terrain and props improve contact and depth in the current demo. The distant trees remain a 2D image, and the Forest 01 character mesh still needs production retopology and skinning before its animation can reach final game quality.

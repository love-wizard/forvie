# UniMate as an internal motion reference

Use UniMate only when the project has a specific motion question that rendered reference poses could answer. Its published v3 checkpoint is CC BY-NC 4.0; Wildbound has no commercial authorization for the weights as of 2026-12-09. Keep checkpoints and generated motions outside the App, Release bundle and production asset tree. Record the exact prompt, seed, checkpoint, source rig, license and visual decision. Until a compatible license is secured, author production motion independently from licensed references; do not trace or retarget a generated clip into the product.

## Apple Silicon inference check (2026-12-09)

The official repository was cloned to `/tmp/wildbound-unimate`, and the recommended `unimate_uniml3d_f60_v3` checkpoint (`checkpoint_step_150000.pt`) ran in an isolated `unimate-mac` Conda environment on an M4 with 16 GB unified memory. The repository's CUDA-pinned `requirements.txt` was not installed wholesale. PyTorch MPS generated a 60-frame, 18-joint result for the bundled `unitree_go2` asset with batch size 1. Sampling itself took about 91 seconds for one motion after T5 initialization.

`torchdiffeq`'s adaptive solver defaults its time tensors to float64, which Apple MPS rejects. The **temporary external clone only** changed `unimate/models/flow/integrators.py` so `odeint(..., options={"dtype": torch.float32})` is used when `device.type == "mps"`. Do not silently modify a production dependency or assume this is a verified upstream fix. The prompt probe can be reproduced with:

```bash
PYTORCH_ENABLE_MPS_FALLBACK=1 conda run -n unimate-mac python -m unimate.inference.sample \
  --exp-dir outputs/unimate_uniml3d_f60_v3 \
  --asset assets/examples/unitree_go2 \
  --prompt 'An object trots forward.' \
  --num-repetitions 1 --batch-size 1 --only-save-motion \
  --seed 20261209 --output-dir outputs/samples/wildbound-internal-go2
```

The first sample (`An object trots forward.`, seed `20261209`) and a second (`An object runs forward.`, seed `20261210`) both produced finite 60×18×12 feature arrays. Decoding with the repository's `recover_unimate_joint_pos_from_rot` and inspecting fixed side-view frames 0/10/20/30/40/50 showed no stable quadruped support or readable trot/run. The recovered root moved about 5.18 and 6.65 canonical units over 59 frame intervals, respectively; these are diagnostic values in the model's canonical frame, not pet speeds. Both samples were visually rejected as references. This is **two prompts on the example robot**, not a conclusion that UniMate fails on every rig or seed. The Forest Spirit rig has not been preprocessed for UniMate and no UniMate motion has been retargeted to it.

The official `scripts/run_animate_motion.sh` mesh-driving step did not complete on this Mac because Blender 5.3's separate Python 3.13 environment lacked `loguru`. The skeleton review is sufficient to reject these two candidates; installing more Blender dependencies to render rejected motion would not change that decision. For any future candidate, validate the actual skinned mesh and normal-speed video before treating the model's feature array as usable motion direction.

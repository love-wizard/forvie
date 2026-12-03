# Happy expression decal review — 2026-12-04

Status: **rejected visual probe**. Do not export this shader or count it as D06 Happy.

The target is a rounded, open smile with raised cheeks and relaxed closed eyes, readable on a 390 × 844 phone frame. The existing cheek Shape Key raises the mouth corners while preserving the source's 14,958 triangles and 31 bones. Its closed-eye combination still looks too similar to the existing comfort face at phone size. A stronger eye/cheek displacement did not resolve that distinction.

The transparent mouth illustration was projected onto the existing 31-triangle skinned mouth panel. The image is only a shape/color reference; the Blender node material has not been baked or exported to RealityKit.

| Probe | Front closeup | Side closeup | Decision |
| --- | --- | --- | --- |
| v1: plain projection | [front](review-happy-decal-v1/close/happycheek-front-open.png) | [side](review-happy-decal-v1/close/happycheek-side-open.png) | Smile reads from the front, but a dark vertical decal hangs off the muzzle in profile. |
| v2: camera-facing fade | — | — | The fade sign removed the smile even from the front. |
| v3: reversed camera-facing fade | — | — | Front mouth became pale while the side patch returned. |
| v4: local X-normal fade | [front](review-happy-decal-v4/close/happycheek-front-open.png) | [side](review-happy-decal-v4/close/happycheek-side-open.png) | Front lip breaks and side decal remains; rejected. |

The source panel's narrow, folded muzzle topology maps a broad open-mouth graphic across surfaces visible at different yaw angles. A facing mask cannot supply a real mouth boundary or maintain a consistent silhouette. The next pass needs an intentional rounded mouth-and-cheek region with continuous UVs and a side-safe cavity. Check neutral parity, front/three-quarter/side closeups, phone framing, half/peak/recovery, then imported USDZ and device playback. Keep the existing production model and expression states intact until those gates pass.

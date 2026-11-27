# Thakur Child — Reference Refinement Report

Visual authority: `Divine Glow in a Village Garden.png` and `05_Scene_Compositions/SC01_Refinement/IMAGE_B_MASTER_REF.jpg`.

Blender used: **5.3.0** (EEVEE). Blender 5.0 is not installed on this machine. The project pipeline already targets 5.3.

The original file was not overwritten.

## Files

| File | Role |
| :--- | :--- |
| `01_3D_Models/Base_Meshes/thakur_child_finished.blend` | Untouched source (1,316,716 bytes) |
| `01_3D_Models/Base_Meshes/thakur_child_finished_BACKUP_pre_reference_refine.blend` | Full backup taken before any edit |
| `01_3D_Models/Base_Meshes/thakur_child_reference_refined.blend` | Working result |
| `01_3D_Models/Base_Meshes/thakur_child_reference_refined_v1_geometry.blend` | Geometry snapshot before shading |
| `01_3D_Models/Base_Meshes/thakur_child_reference_refined_v2_pass1.blend` | Recoverable copy after the first edit pass |
| `05_Scene_Compositions/SC01_Refinement/inventory_finished.json` | Technical inventory of the original scene |
| `05_Scene_Compositions/SC01_Refinement/reference_refine/` | Comparison history and final renders |

Final renders in `reference_refine/`:

- `00_before_front.png` — front view before edits
- `01_pass1_front.png`, `01_pass1_face.png`, `01_pass1_side.png` — first pass, kept for history
- `front_reference_comparison.png` — final front, neutral background
- `front_vs_reference.png` — illustration beside the final front view
- `face_closeup.png`
- `three_quarter.png`
- `side.png`
- `cinematic_garden.png`

## Inventory of the original scene

Inspected in Blender before editing. 222 objects. One collection, `VillageGarden`, plus objects on the scene collection.

- **No armature.** No vertex groups. No shape keys. Toes are parented to the hidden feet, and the legacy fingers are parented to the hidden hands. Everything else is unparented, with mesh coordinates stored in the vertex data (object location is the origin).
- **Cameras kept:** `Cam_Face`, `Cam_Hero`, `Cam_ThreeQuarter`. Empties `Focus_Face` and `Focus_Hero`.
- **Lights kept:** `Light_Key`, `Light_Fill`, `Light_Halo`, `Light_Chest`.
- **Visible character** is a posed assembly, not a bound rig: head, hair, eyes, brows, nose, mouth, ears, neck, uttoriyo panels, dhoti, forearms, lap hands, lap fingers, front foot and five toes, plus inverted-hull ink shells (`ThakurInk_*`).
- **Hidden and preserved:** `Thakur_Arm_L/R`, `Thakur_Leg_L/R`, `Thakur_Torso`, `Thakur_Hand_*`, `Thakur_Finger_*`, `Thakur_Foot_*`, `Thakur_Toe_*`, `Thakur_Dhoti`, `Thakur_Uttoriyo`. These are the older body pieces. They were not deleted.
- **Modifiers:** `SOLIDIFY` on the shawl panels, dhoti pieces that use it, brows, lashes, hair swoop and locks. No cloth simulation.
- **Materials:** Ghibli cel set (`M_Ghibli_Skin`, `M_Ghibli_Cloth_White`, `M_Ghibli_Hair`, eye, mouth, and garden materials).
- The 68-bone rig and facial morphs live in `02_Rigs_And_Armatures/`, not in this finished seated file.

## What changed

Edits were made on copies of the existing meshes. The face was not replaced with a new primitive head.

**Face.** The head, eyes, brows, nose, mouth, ears and neck were warped together into a slightly longer oval with a narrower chin and a soft cheek. Iris patches were enlarged slightly. Catchlights were reduced. The eyes are offset by about a millimetre so the pair is not a perfect mirror. Brows sit a little lower, with a small outer lift. Ears were scaled down and tucked back. The nose was reduced in the first pass until it disappeared on the close-up, then restored from the original mesh.

**Hair.** A strand-and-fringe displacement was tried on `Thakur_Hair_Cap`. It split the surface and opened a bald notch, so the cap, swoop and temple locks were restored from the original and only the smooth head warp was reapplied. The hairline is closed again. It is still a smooth cap, not layered strands.

**Body and clothing.** The neck was shortened slightly. The inner wrap’s neckline was lifted so the chest opening stays a V. Shawl panels were pulled in at the side and the tall back collar was lowered. A later pass had flattened the cloth into boards, so the uttoriyo, dhoti, hands, forearms and foot were restored from the original and the smaller collar and wrap edits were reapplied.

**Hands and foot.** Finger thinning collapsed the lap fingers into flecks. Those meshes were restored. Hands and fingers were then shifted onto the lap so the fingers read as a resting pair. The front foot and toes were brought forward of the dhoti, and the toes were scaled up so the five pads read in the garden view.

**Shading.** Skin, cloth and hair cel ramps were softened: warmer skin, cheek blush, ivory cloth with a visible fold shadow, dark brown hair, smaller eye highlights, and a thinner warm-brown ink shell. Eyes, mouth and fingers are no longer inked as separate outlines. Garden, cameras and lights were kept. The cinematic render still uses `Cam_Hero` and the existing garden.

**Organisation and animation hooks.** New collections: `Character_Head`, `Character_Cloth`, `Character_HandsFeet`, `Character_Ink`, `Validation`. New cameras: `Cam_Ref_Front` (orthographic), `Cam_Ref_Side` (orthographic), `Cam_Ref_ThreeQuarter`, `Cam_Ref_Face`. Empty `Thakur_FaceControls` drives blink shape keys on the lashes and creases, and a smile shape key on the mouth. There is still no body armature in this file.

## Five differences found after the first render, and what was done

1. **Lap fingers had collapsed** into unreadable skin marks. Restored from the original and seated on the lap.
2. **The chest opening had become a rectangular slot**, and the side view showed the shawl as flat sheets. Cloth was restored and the neckline lift was reduced. The front view is a wrapped V again. The side gap is still there.
3. **Hair fringe displacement opened a hole** in the forehead. Restored and re-aligned to the reshaped head. The hole is closed.
4. **The nose had been scaled away.** Restored to the original nose, nostrils and accent.
5. **The front foot was buried in the dhoti.** Moved forward, with the toes enlarged.

## Five differences that remain

These were judged from the final renders, not from the script log.

1. **Hair is still a smooth cap.** A side part, swept fringe and strand breakup cannot be cut into this closed mesh without opening holes. The controlled next step is sculpting, or a few separate hair cards parented to the head, approved before they are added.
2. **The shawl is still separate panels.** From the front the silhouette matches the seated wrap. From the side there is a gap and a bare forearm. A continuous wrapped garment needs a retopology pass. Further vertex nudges on these panels already made the cloth worse once, so that was reverted.
3. **The neck is longer and barer** than the illustration, where the cloth sits close under the jaw.
4. **The eyes are rounder and slightly larger** than the illustration. The expression is calm, with blush and a small smile, but it is not a sculpt match of that face.
5. **Fingers and toes are simple tapered forms.** They read in the pose, and they are not jointed anatomy. This file also has no armature, so limb deformation is not yet possible here. The existing 68-bone rig is in `02_Rigs_And_Armatures/` and was not bound onto this seated mesh, because an automatic bind of these separate pieces would not survive animation.

The character is the same seated child, in the same clothes and pose, with a softer painted-film shading. It is not yet a high-resolution likeness of the illustration. That remaining likeness is a sculpt and garment-retopology job, not another procedural pass.

# 📦 Reusable 3D Asset Library Catalog

Organized library of ready-made 3D environments, village props, and tropical foliage ready for **Blender 5.3** (`File -> Link` / `File -> Append` or `bpy.data.libraries.load()`).

---

## 📁 Directory Layout

```text
01_3D_Models/Asset_Library/
├── ASSET_CATALOG.md                              # This index & reuse guide
├── Environments/
│   └── Rural_Village_Set/
│       ├── RuralVillageSet.blend                 # Master modular village asset pack (73 objects)
│       ├── RuralVillageSetDemo.blend             # Pre-staged village demo scene (186 objects)
│       ├── Exchange_Formats/                     # RuralVillageSet.fbx, .obj, .mtl
│       └── Textures/                             # 80 extracted textures (from Textures.rar)
├── Foliage/
│   └── Howea_Forsteriana_Palm/
│       ├── Blender/Hoewa_Forsteriana_BLEND/
│       │   └── hoewa_Forsteriana.blend           # 2 tropical palm variants (Howea_f__A001, A002)
│       └── Max_VRay/                             # Hoewa_Forsteriana_MAXVRAY.zip (3ds Max archive)
└── _Archives/
    ├── Textures.rar                              # Original village textures archive
    ├── Hoewa_Forsteriana_BLEND.zip               # Original Blender palm archive
    └── Non_Blender_Tools/
        └── BepInEx_win_x64_5.4.23.6.zip          # Unity plugin loader (not a Blender asset)
```

---

## 🏡 1. Rural Village Set (`Environments/Rural_Village_Set/`)

| Asset File | Collections | Key Reusable Objects | Best Used For |
| :--- | :--- | :--- | :--- |
| **`RuralVillageSet.blend`** | `Fence`, `House3`, `House4`, `Rocks`, `Trees and Plants` | `House1`, `House2`, `Fence*`, `Handpump`, `Kart`, `Lamp`, `LampGlass`, `Bench`, `Bed*`, `Bricks*`, `Door*`, `Grass*` | Modular Ujanchar village huts, fences, courtyard props, street/pathway dressing |
| **`RuralVillageSetDemo.blend`** | `Fence`, `Rocks`, `Trees and Plants` | 186 arranged objects | Full village establishing shots & background reference layouts |
| **`Textures/`** | — | 80 image maps | Wood, thatch, mud wall, brick, and foliage maps (pair with Ghibli NPR cel-shader conversion) |

---

## 🌴 2. Howea Forsteriana Palm (`Foliage/Howea_Forsteriana_Palm/`)

| Asset File | Collections | Reusable Objects | Best Used For |
| :--- | :--- | :--- | :--- |
| **`Blender/.../hoewa_Forsteriana.blend`** | `Collection` | `Howea_f__A001`, `Howea_f__A002` | Tropical courtyard palms, veranda framing, multiplane foreground/midground foliage |
| **`Max_VRay/Hoewa_Forsteriana_MAXVRAY.zip`** | — | 3ds Max V-Ray source | Reference backup only |

---

## ⚡ Quick Reuse in Blender Python (`bpy.data.libraries.load`)

To append any reusable asset (e.g., `Handpump`, `Fence`, `House1`, or `Howea_f__A001`) into a scene script and apply the Studio Ghibli NPR look:

```python
import bpy
from pathlib import Path

ASSET = Path("01_3D_Models/Asset_Library/Environments/Rural_Village_Set/RuralVillageSet.blend")
with bpy.data.libraries.load(str(ASSET), link=False) as (data_from, data_to):
    data_to.objects = [name for name in data_from.objects if name in ("Handpump", "Kart", "Fence")]

for obj in data_to.objects:
    if obj is not None:
        bpy.context.scene.collection.objects.link(obj)
```

> **Tip**: After appending photoreal assets into a Balak Thakur shot, run `polish_look()` or convert their materials to the 3-stop Ghibli `ShaderToRGB` cel ramp so they blend seamlessly with the hand-painted courtyard aesthetic.

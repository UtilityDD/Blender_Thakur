"""Export browser-ready GLBs with glTF-native Studio Ghibli colors and warm-sepia ink outlines
(does NOT overwrite the .blend files' EEVEE NPR shaders).

Exports:
  1. 06_Render_Outputs/thakur_child_finished.glb (static hero character + woven mat)
  2. 06_Render_Outputs/thakur_animated_departure.glb (288-frame animated character + 3D village garden)

Runs inside Blender 5.3:
  blender -b -P 09_Automation_Scripts/export_thakur_glb.py
"""

from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent.parent
HERO_BLEND = ROOT / "01_3D_Models" / "Base_Meshes" / "thakur_child_finished.blend"
ANIM_BLEND = ROOT / "05_Scene_Compositions" / "SC01_Courtyard_Departure" / "THAKUR_SCENE_DEPARTURE_V001.blend"
OUT_HERO = ROOT / "06_Render_Outputs" / "thakur_child_finished.glb"
OUT_ANIM = ROOT / "06_Render_Outputs" / "thakur_animated_departure.glb"

# glTF 2.0-compatible Principled BSDF colors matching Divine Glow in a Village Garden.png
GLTF_PALETTE = {
    "M_Ghibli_Skin": ((0.88, 0.56, 0.34), 0.62, False),
    "M_Ghibli_Cloth_White": ((0.96, 0.92, 0.84), 0.82, False),
    "M_Ghibli_Hair": ((0.08, 0.045, 0.025), 0.50, False),
    "M_Brow": ((0.08, 0.045, 0.025), 0.60, False),
    "M_Lash": ((0.05, 0.028, 0.018), 0.50, False),
    "M_Eye_Sclera": ((0.97, 0.95, 0.90), 0.25, False),
    "M_Eye_Iris": ((0.14, 0.068, 0.030), 0.25, False),
    "M_Eye_Iris_Dark": ((0.07, 0.032, 0.015), 0.22, False),
    "M_Eye_Iris_Glow": ((0.38, 0.20, 0.078), 0.25, False),
    "M_Eye_Pupil": ((0.018, 0.012, 0.010), 0.20, False),
    "M_Eye_Highlight": ((1.0, 0.99, 0.96), 0.10, True),
    "M_Mouth": ((0.46, 0.21, 0.15), 0.55, False),
    "M_Lip_Soft": ((0.80, 0.48, 0.36), 0.60, False),
    "M_Nose_Shadow": ((0.64, 0.36, 0.21), 0.65, False),
    "M_Ear_Detail": ((0.66, 0.38, 0.22), 0.65, False),
    "M_Mat": ((0.76, 0.54, 0.24), 0.85, False),
    "M_Ink": ((0.14, 0.07, 0.04), 1.0, True),
    # Village garden environment materials
    "M_Earth": ((0.72, 0.54, 0.28), 0.95, False),
    "M_Plinth_Earth": ((0.66, 0.48, 0.25), 0.92, False),
    "M_Bamboo": ((0.64, 0.50, 0.22), 0.65, False),
    "M_Bamboo_Node": ((0.42, 0.31, 0.14), 0.72, False),
    "M_Bamboo_Fence": ((0.60, 0.46, 0.22), 0.75, False),
    "M_Thatch": ((0.62, 0.45, 0.20), 0.92, False),
    "M_Door": ((0.36, 0.24, 0.12), 0.85, False),
    "M_Leaf": ((0.34, 0.58, 0.16), 0.60, False),
    "M_Banana_Leaf": ((0.46, 0.70, 0.18), 0.50, False),
    "M_Leaf_Deep": ((0.20, 0.42, 0.11), 0.65, False),
    "M_Tree_Bark": ((0.34, 0.23, 0.13), 0.90, False),
    "M_Mango_Fruit": ((0.94, 0.68, 0.16), 0.38, False),
}

# EEVEE-only procedural alpha planes that would render as opaque cards in glTF
SKIP_GLTF_PREFIXES = (
    "Garden_Divine_Halo",
    "Garden_Sunbeam_",
    "Garden_Bokeh_",
    "Garden_Backdrop",
)


def _convert_to_gltf_material(mat, rgb, roughness, unlit):
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    if unlit:
        emit = nodes.new("ShaderNodeEmission")
        emit.inputs["Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        emit.inputs["Strength"].default_value = 1.0
        links.new(emit.outputs["Emission"], out.inputs["Surface"])
    else:
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = 0.0
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.15
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def _apply_gltf_palette():
    for name, (rgb, rough, unlit) in GLTF_PALETTE.items():
        mat = bpy.data.materials.get(name)
        if mat is not None:
            _convert_to_gltf_material(mat, rgb, rough, unlit)
            if name == "M_Ink":
                mat.use_backface_culling = True


def export_hero():
    if not HERO_BLEND.exists():
        return
    bpy.ops.wm.open_mainfile(filepath=str(HERO_BLEND))
    _apply_gltf_palette()
    for obj in bpy.data.objects:
        keep = (
            obj.type == "MESH"
            and not obj.hide_render
            and (obj.name.startswith("Thakur_") or obj.name.startswith("ThakurInk_"))
        )
        obj.select_set(keep)

    OUT_HERO.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_HERO),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
    )
    print("exported hero:", OUT_HERO, OUT_HERO.stat().st_size)


def export_animated():
    if not ANIM_BLEND.exists():
        return
    bpy.ops.wm.open_mainfile(filepath=str(ANIM_BLEND))
    _apply_gltf_palette()
    for obj in bpy.data.objects:
        if obj.hide_render or any(obj.name.startswith(p) for p in SKIP_GLTF_PREFIXES):
            obj.select_set(False)
            continue
        keep = (
            obj.type == "ARMATURE"
            or (
                obj.type == "MESH"
                and (
                    obj.name.startswith("Thakur_")
                    or obj.name.startswith("ThakurInk_")
                    or obj.name.startswith("Garden_")
                )
            )
        )
        obj.select_set(keep)

    OUT_ANIM.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_ANIM),
        export_format="GLB",
        use_selection=True,
        export_animations=True,
        export_frame_range=True,
        export_skins=True,
        export_morph=True,
        export_apply=False,
    )
    print("exported animated:", OUT_ANIM, OUT_ANIM.stat().st_size)


def main():
    export_hero()
    export_animated()


if __name__ == "__main__":
    main()

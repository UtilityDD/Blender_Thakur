"""Export the finished seated child to a browser-ready GLB with glTF-native Ghibli colors
and warm-sepia ink outlines (does NOT overwrite the .blend file's EEVEE NPR shaders).
"""

from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "06_Render_Outputs" / "thakur_child_finished.glb"

# glTF 2.0-compatible Principled BSDF colors matching Divine Glow in a Village Garden.png
GLTF_PALETTE = {
    "M_Ghibli_Skin": ((0.88, 0.56, 0.34), 0.62, False),
    "M_Ghibli_Cloth_White": ((0.96, 0.92, 0.84), 0.82, False),
    "M_Ghibli_Hair": ((0.14, 0.08, 0.045), 0.50, False),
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
}


def _convert_to_gltf_material(mat, rgb, roughness, unlit):
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    if unlit:
        # glTF KHR_materials_unlit exports cleanly from Background/Emission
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


for name, (rgb, rough, unlit) in GLTF_PALETTE.items():
    mat = bpy.data.materials.get(name)
    if mat is not None:
        _convert_to_gltf_material(mat, rgb, rough, unlit)
        if name == "M_Ink":
            mat.use_backface_culling = True

# Export only visible character meshes, woven cane mat, and warm sepia ink shells
for obj in bpy.data.objects:
    keep = (
        obj.type == "MESH"
        and not obj.hide_render
        and (obj.name.startswith("Thakur_") or obj.name.startswith("ThakurInk_"))
    )
    obj.select_set(keep)

bpy.ops.export_scene.gltf(
    filepath=str(OUT),
    export_format="GLB",
    use_selection=True,
    export_apply=True,
)
print("exported", OUT, OUT.stat().st_size)

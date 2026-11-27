"""Export the Baradi Lokenath / Jogesh scene as a glTF the HTML viewer can orbit.

Opens the cinematic blend, converts EEVEE cel shaders to glTF materials in
memory, and does not save the blend.

Run:
  blender -b EP01_Cin_Lokenath_Jogesh.blend -P 09_Automation_Scripts/export_ep01_lokenath_glb.py
"""

from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "06_Render_Outputs" / "ep01_lokenath_jogesh.glb"

PALETTE = {
    "M_SaffronRobe": (0.86, 0.36, 0.07),
    "M_SkinWarm": (0.82, 0.52, 0.30),
    "M_HairSilver": (0.78, 0.76, 0.72),
    "M_HairBlack": (0.07, 0.045, 0.03),
    "M_JogeshCotton": (0.90, 0.84, 0.70),
    "M_WhiteCotton": (0.94, 0.90, 0.82),
    "M_Gerua": (0.90, 0.42, 0.08),
    "M_Backrest": (0.45, 0.28, 0.13),
    "M_Ghibli_Skin": (0.86, 0.56, 0.34),
    "M_Ghibli_Cloth_White": (0.94, 0.90, 0.82),
    "M_Ghibli_Hair": (0.78, 0.76, 0.72),
}


def _find_image(mat):
    if mat is None or not mat.use_nodes or mat.node_tree is None:
        return None
    for node in mat.node_tree.nodes:
        if node.type == "TEX_IMAGE" and node.image is not None:
            return node.image
    return None


def _solid(mat, rgb):
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def _image_emission(mat, image):
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.extension = "CLIP"
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    links.new(tex.outputs["Color"], emit.inputs["Color"])
    links.new(emit.outputs["Emission"], out.inputs["Surface"])


def _lokenath_face_uv(mesh):
    uv = mesh.uv_layers.get("UVMap") or mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv = (0.50 + co.x * 0.70, 0.55 + co.z * 0.48)


def main():
    head = bpy.data.objects.get("Thakur_Head")
    if head is not None and head.type == "MESH":
        _lokenath_face_uv(head.data)

    for mat in bpy.data.materials:
        image = _find_image(mat)
        if image is not None:
            _image_emission(mat, image)
            continue
        rgb = PALETTE.get(mat.name)
        if rgb is None:
            low = mat.name.lower()
            if "skin" in low:
                rgb = (0.82, 0.52, 0.30)
            elif "hair" in low or "beard" in low:
                rgb = (0.78, 0.76, 0.72)
            elif "saffron" in low or "gerua" in low:
                rgb = (0.86, 0.36, 0.07)
            else:
                rgb = (0.75, 0.62, 0.42)
        _solid(mat, rgb)

    for obj in bpy.data.objects:
        obj.select_set(False)
    chosen = None
    for obj in bpy.data.objects:
        if obj.hide_render:
            continue
        if obj.type not in {"MESH", "EMPTY"}:
            continue
        if obj.type == "MESH" and obj.hide_get():
            continue
        obj.select_set(True)
        chosen = obj
    if chosen is not None:
        bpy.context.view_layer.objects.active = chosen

    OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT),
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_animations=True,
        export_yup=True,
        export_image_format="AUTO",
    )
    print("GLB", OUT, OUT.stat().st_size)


if __name__ == "__main__":
    main()

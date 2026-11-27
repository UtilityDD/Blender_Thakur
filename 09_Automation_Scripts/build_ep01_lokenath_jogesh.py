"""Episode 1 — Baradi Ashram: Baba Lokenath speaks with disciple Jogesh.

Painted cinematic plate (empty night veranda) plus 3D models of the two men.
Story beat: Lokenath offers the folded gerua cloth; Jogesh receives it.

Outputs:
  05_Scene_Compositions/EP01_Blender_Clip/EP01_Cin_Lokenath_Jogesh.blend
  05_Scene_Compositions/EP01_Blender_Clip/cin_lokenath_jogesh_preview.png

Run:
  blender -b -P 09_Automation_Scripts/build_ep01_lokenath_jogesh.py
"""

import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_ep01_cinematic_3d as cin

ROOT = Path(__file__).resolve().parent.parent
PLATES = Path(r"E:\Codes\Balak_Thakur_Production\remotion_studio\public\images\s2_ep01")
PLATE_DHUNI = PLATES / "plate_1b1_ashram_dhuni.jpg"
FACE_JOG = PLATES / "plate_1f_jogesh_clean.jpg"
LOKENATH_REF = ROOT / "lokenath.jpg"
THAKUR_BLEND = ROOT / "01_3D_Models" / "Base_Meshes" / "thakur_child_reference_refined.blend"
OUT_DIR = ROOT / "05_Scene_Compositions" / "EP01_Blender_Clip"
BLEND_OUT = OUT_DIR / "EP01_Cin_Lokenath_Jogesh.blend"
STILL = OUT_DIR / "cin_lokenath_jogesh_preview.png"

FPS = 24
FRAME_END = 144


def _smooth(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True


def _mesh_sphere(name, loc, scale, mat, parent, rot=(0.0, 0.0, 0.0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=1.0)
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = Vector(loc)
    obj.scale = Vector(scale)
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    _smooth(obj)
    obj.parent = parent
    return obj


def _cel(name, shadow, mid, light):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    diff = n.new("ShaderNodeBsdfDiffuse")
    s2r = n.new("ShaderNodeShaderToRGB")
    bw = n.new("ShaderNodeRGBToBW")
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (*shadow, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (*light, 1.0)
    mid_el = ramp.color_ramp.elements.new(0.55)
    mid_el.color = (*mid, 1.0)
    emit = n.new("ShaderNodeEmission")
    l.new(diff.outputs["BSDF"], s2r.inputs["Shader"])
    l.new(s2r.outputs["Color"], bw.inputs["Color"])
    l.new(bw.outputs["Val"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], emit.inputs["Color"])
    l.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def _face_material(name, image_path, strength=1.05):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    tex = n.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(image_path), check_existing=True)
    tex.extension = "CLIP"
    emit = n.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = strength
    l.new(tex.outputs["Color"], emit.inputs["Color"])
    l.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def _project_face(mesh, u0, v0, su, sv):
    uv = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            if co.y < 0.15:
                u = u0 + co.x * su
                v = v0 + co.z * sv
                uv.data[li].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, v)))
            else:
                uv.data[li].uv = (u0, min(0.98, v0 + 0.05))


def _figure(prefix, loc, yaw_deg, cloth, skin, hair, face_img, face_uv, beard=False, kneel=False):
    root = bpy.data.objects.new(prefix + "_Root", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(loc)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))

    if kneel:
        _mesh_sphere(prefix + "_Thigh", (0.0, 0.04, 0.14), (0.13, 0.16, 0.08), cloth, root)
        _mesh_sphere(prefix + "_Shin", (0.0, -0.12, 0.07), (0.08, 0.12, 0.055), cloth, root)
        _mesh_sphere(prefix + "_Foot", (0.0, -0.22, 0.035), (0.05, 0.08, 0.03), skin, root)
    else:
        _mesh_sphere(prefix + "_Leg_L", (0.11, 0.02, 0.09), (0.12, 0.09, 0.065), cloth, root)
        _mesh_sphere(prefix + "_Leg_R", (-0.11, 0.02, 0.09), (0.12, 0.09, 0.065), cloth, root)
        _mesh_sphere(prefix + "_Foot", (0.0, -0.10, 0.04), (0.055, 0.09, 0.03), skin, root)

    torso = _mesh_sphere(prefix + "_Torso", (0.0, 0.0, 0.38), (0.13, 0.09, 0.18), skin if beard else cloth, root)
    shawl_x = 0.08 if beard else 0.0
    _mesh_sphere(prefix + "_Shawl", (shawl_x, 0.02, 0.42), (0.10, 0.09, 0.14), cloth, root)
    _mesh_sphere(prefix + "_Neck", (0.0, -0.02, 0.58), (0.04, 0.04, 0.045), skin, root)
    head = _mesh_sphere(prefix + "_Head", (0.0, -0.02, 0.72), (0.10, 0.095, 0.12), skin, root)
    _project_face(head.data, *face_uv)
    head.data.materials.clear()
    head.data.materials.append(_face_material("M_" + prefix + "_Face", face_img))
    if not beard:
        _mesh_sphere(prefix + "_Hair", (0.0, 0.06, 0.82), (0.09, 0.05, 0.04), hair, root)

    reach = math.radians(-75.0 if beard else 75.0)
    side = 0.18 if beard else -0.16
    _mesh_sphere(prefix + "_Arm", (side, -0.06, 0.40), (0.035, 0.14, 0.035), skin if beard else cloth, root, (0.0, 0.0, reach))
    _mesh_sphere(prefix + "_Hand", (side * 1.7, -0.08, 0.38), (0.04, 0.035, 0.028), skin, root)

    # Quiet breathing and a small turn toward the other speaker.
    for frame in (1, 72, 144):
        breath = math.sin(frame / 24.0 * math.tau * 0.5)
        nod = math.radians(3.5 * math.sin(frame / 144.0 * math.pi))
        head.rotation_euler = (nod, 0.0, 0.0)
        head.keyframe_insert(data_path="rotation_euler", frame=frame)
        torso.scale = Vector((0.13, 0.09, 0.18 * (1.0 + 0.02 * breath)))
        torso.keyframe_insert(data_path="scale", frame=frame)
    return root


LOKENATH_KEEP = (
    "Thakur_Head",
    "Thakur_Neck",
    "Thakur_Ear",
    "Thakur_Uttoriyo_Back",
    "Thakur_Uttoriyo_Shawl_L",
    "Thakur_Uttoriyo_Tail_L",
    "Thakur_Torso",
    "Thakur_Dhoti_Center",
    "Thakur_Dhoti_Knee",
    "Thakur_Forearm",
    "Thakur_LapHand",
    "Thakur_LapFinger",
    "Thakur_FrontFoot",
    "Thakur_FrontToe",
)


def _kept(name):
    return any(name.startswith(prefix) for prefix in LOKENATH_KEEP)


def _assign(obj, mat):
    if obj.type != "MESH":
        return
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def _reference_face_material(image_path):
    """Project lokenath.jpg onto the front of the head. Sides stay skin."""
    mat = bpy.data.materials.new("M_Lokenath_FaceRef")
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    out = n.new("ShaderNodeOutputMaterial")
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(tc.outputs["Object"], sep.inputs["Vector"])

    u = n.new("ShaderNodeMath")
    u.operation = "MULTIPLY_ADD"
    u.inputs[1].default_value = 0.70
    u.inputs[2].default_value = 0.50
    l.new(sep.outputs["X"], u.inputs[0])

    v = n.new("ShaderNodeMath")
    v.operation = "MULTIPLY_ADD"
    v.inputs[1].default_value = 0.48
    v.inputs[2].default_value = 0.55
    l.new(sep.outputs["Z"], v.inputs[0])

    comb = n.new("ShaderNodeCombineXYZ")
    l.new(u.outputs["Value"], comb.inputs["X"])
    l.new(v.outputs["Value"], comb.inputs["Y"])

    tex = n.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(image_path), check_existing=True)
    tex.extension = "CLIP"
    l.new(comb.outputs["Vector"], tex.inputs["Vector"])

    photo = n.new("ShaderNodeEmission")
    photo.inputs["Strength"].default_value = 1.2
    l.new(tex.outputs["Color"], photo.inputs["Color"])

    skin = n.new("ShaderNodeEmission")
    skin.inputs["Color"].default_value = (0.78, 0.52, 0.32, 1.0)
    skin.inputs["Strength"].default_value = 1.0

    neg_y = n.new("ShaderNodeMath")
    neg_y.operation = "MULTIPLY"
    neg_y.inputs[1].default_value = -1.0
    l.new(sep.outputs["Y"], neg_y.inputs[0])
    front = n.new("ShaderNodeMapRange")
    front.inputs[1].default_value = 0.035
    front.inputs[2].default_value = 0.07
    front.inputs[3].default_value = 0.0
    front.inputs[4].default_value = 1.0
    front.clamp = True
    l.new(neg_y.outputs["Value"], front.inputs["Value"])

    abs_x = n.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    l.new(sep.outputs["X"], abs_x.inputs[0])
    center = n.new("ShaderNodeMapRange")
    center.inputs[1].default_value = 0.035
    center.inputs[2].default_value = 0.06
    center.inputs[3].default_value = 1.0
    center.inputs[4].default_value = 0.0
    center.clamp = True
    l.new(abs_x.outputs["Value"], center.inputs["Value"])

    face = n.new("ShaderNodeMath")
    face.operation = "MULTIPLY"
    l.new(front.outputs["Result"], face.inputs[0])
    l.new(center.outputs["Result"], face.inputs[1])

    mix = n.new("ShaderNodeMixShader")
    l.new(face.outputs["Value"], mix.inputs["Fac"])
    l.new(skin.outputs["Emission"], mix.inputs[1])
    l.new(photo.outputs["Emission"], mix.inputs[2])
    l.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _tame_hair(obj):
    """Pull the child hair cap in so it reads as hair drawn up to the topknot."""
    if obj is None or obj.type != "MESH":
        return
    for vert in obj.data.vertices:
        vert.co.x *= 0.62
        if vert.co.y < 0.02 and vert.co.z < 0.66:
            vert.co.z += 0.035
            vert.co.y += 0.015
        elif abs(vert.co.x) > 0.035:
            vert.co.y += 0.025
    obj.data.update()


def _place_lokenath(saffron, skin, hair_white):
    if not THAKUR_BLEND.exists():
        raise FileNotFoundError(THAKUR_BLEND)
    if not LOKENATH_REF.exists():
        raise FileNotFoundError(LOKENATH_REF)

    with bpy.data.libraries.load(str(THAKUR_BLEND), link=False) as (data_from, data_to):
        data_to.objects = [n for n in data_from.objects if n.startswith("Thakur_") and "Ink" not in n]

    root = bpy.data.objects.new("Baba_Lokenath_Root", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector((-0.36, 0.10, 0.0))
    root.rotation_euler = (0.0, 0.0, math.radians(-8.0))
    root.scale = Vector((1.02, 1.02, 1.02))

    for obj in data_to.objects:
        if obj is None:
            continue
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = root
        show = _kept(obj.name)
        obj.hide_render = not show
        obj.hide_set(not show)
        if not show:
            continue
        if obj.name.startswith(("Thakur_Uttoriyo", "Thakur_Dhoti")) or obj.name == "Thakur_Forearm_L":
            _assign(obj, saffron)
        elif obj.name.startswith("Thakur_Hair"):
            _assign(obj, hair_white)
        elif obj.name in ("Thakur_Torso", "Thakur_Arm_R", "Thakur_Forearm_R", "Thakur_Neck"):
            _assign(obj, skin)

    head = bpy.data.objects.get("Thakur_Head")
    if head is not None:
        _assign(head, _reference_face_material(LOKENATH_REF))
    _tame_hair(bpy.data.objects.get("Thakur_Hair_Cap"))
    hair_cap = bpy.data.objects.get("Thakur_Hair_Cap")
    if hair_cap is not None:
        _assign(hair_cap, hair_white)

    # Topknot and beard in the child mesh's own coordinates, so they scale with him.
    _mesh_sphere("Lokenath_Topknot", (0.0, 0.008, 0.745), (0.028, 0.026, 0.038), hair_white, root)
    _mesh_sphere("Lokenath_Bun", (0.0, 0.004, 0.712), (0.042, 0.036, 0.016), hair_white, root)
    _mesh_sphere("Lokenath_Beard", (0.0, -0.055, 0.46), (0.055, 0.028, 0.08), hair_white, root)

    wood = _cel("M_Backrest", (0.28, 0.16, 0.08), (0.48, 0.30, 0.14), (0.72, 0.50, 0.26))
    _mesh_sphere("Lokenath_Backrest", (0.0, 0.16, 0.36), (0.055, 0.025, 0.28), wood, root)
    return root


def _ochre_cloth(parent_loc):
    mat = _cel("M_Gerua", (0.45, 0.16, 0.04), (0.86, 0.42, 0.10), (1.0, 0.72, 0.28))
    obj = _mesh_sphere("Gerua_Bastra", parent_loc, (0.16, 0.07, 0.045), mat, bpy.context.scene.collection)
    # _mesh_sphere parents to a collection if we pass it — don't. Create unparented.
    return obj


def main():
    for path in (PLATE_DHUNI, FACE_JOG, LOKENATH_REF, THAKUR_BLEND):
        if not path.exists():
            raise FileNotFoundError(path)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = FRAME_END
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.exposure = 0.15
    except Exception:
        pass
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("World")
        scene.world = world
    world.use_nodes = True
    for node in world.node_tree.nodes:
        if node.type == "BACKGROUND":
            node.inputs["Color"].default_value = (0.10, 0.12, 0.22, 1.0)
            node.inputs["Strength"].default_value = 0.35

    cam_y = -2.20
    cin._make_backdrop_card(
        "Cin_Baradi_Veranda",
        PLATE_DHUNI,
        cam_y,
        y_pos=1.35,
        width_at_y0=2.15,
        aspect=16.0 / 9.0,
        strength=1.05,
        z_center=0.48,
    )

    saffron = _cel("M_SaffronRobe", (0.42, 0.14, 0.03), (0.86, 0.36, 0.07), (0.98, 0.62, 0.22))
    cloth = _cel("M_WhiteCotton", (0.55, 0.48, 0.38), (0.90, 0.86, 0.76), (1.0, 0.97, 0.90))
    cloth_jog = _cel("M_JogeshCotton", (0.42, 0.36, 0.28), (0.82, 0.74, 0.60), (0.98, 0.94, 0.84))
    skin = _cel("M_SkinWarm", (0.45, 0.24, 0.12), (0.78, 0.48, 0.28), (0.98, 0.72, 0.50))
    hair_white = _cel("M_HairSilver", (0.62, 0.60, 0.56), (0.78, 0.76, 0.72), (0.90, 0.88, 0.84))
    hair_dark = _cel("M_HairBlack", (0.03, 0.02, 0.015), (0.08, 0.05, 0.03), (0.16, 0.10, 0.06))

    _place_lokenath(saffron, skin, hair_white)
    _figure(
        "Jogesh_Chowdhury",
        (0.36, 0.04, 0.0),
        32.0,
        cloth_jog,
        skin,
        hair_dark,
        FACE_JOG,
        (0.68, 0.70, 0.08, 0.09),
        kneel=True,
    )

    gerua = _mesh_sphere("Gerua_Bastra", (-0.22, -0.16, 0.15), (0.055, 0.028, 0.018), _cel("M_Gerua", (0.42, 0.14, 0.03), (0.90, 0.45, 0.08), (1.0, 0.78, 0.30)), None)
    for frame, x in ((1, -0.24), (72, -0.10), (144, 0.02)):
        gerua.location = (x, -0.16, 0.15)
        gerua.keyframe_insert(data_path="location", frame=frame)

    cin._add_soft_ground_shadow("Shadow_Lokenath", loc=(-0.46, 0.02, 0.012), rx=0.34, ry=0.18, darkness=0.55)
    cin._add_soft_ground_shadow("Shadow_Jogesh", loc=(0.28, -0.02, 0.012), rx=0.28, ry=0.20, darkness=0.55)
    cin._add_glowing_motes("VerandaEmber", 18, (1.0, 0.72, 0.28), 2.6, (0.35, 0.85), (-0.15, 0.45), (0.15, 0.70), FRAME_END, seed=1919, rise=0.35)

    fire = bpy.data.lights.new("Light_Dhuni", "POINT")
    fire.color = (1.0, 0.55, 0.22)
    fire.energy = 120.0
    fire_ob = bpy.data.objects.new("Light_Dhuni", fire)
    fire_ob.location = (0.72, 0.15, 0.28)
    scene.collection.objects.link(fire_ob)
    lantern = bpy.data.lights.new("Light_Lantern", "POINT")
    lantern.color = (1.0, 0.78, 0.42)
    lantern.energy = 40.0
    lan_ob = bpy.data.objects.new("Light_Lantern", lantern)
    lan_ob.location = (-0.85, -0.35, 0.95)
    scene.collection.objects.link(lan_ob)

    cam_data = bpy.data.cameras.new("Cam_Lokenath_Jogesh")
    cam_data.lens = 42.0
    cam = bpy.data.objects.new("Cam_Lokenath_Jogesh", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    for frame, loc in ((1, (-0.05, -2.55, 0.62)), (144, (-0.06, -2.28, 0.58))):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector((-0.08, 0.08, 0.38)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert(data_path="location", frame=frame)
        cam.keyframe_insert(data_path="rotation_euler", frame=frame)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    scene.frame_set(72)
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(STILL)
    bpy.ops.render.render(write_still=True)
    print("STILL", STILL)


if __name__ == "__main__":
    main()

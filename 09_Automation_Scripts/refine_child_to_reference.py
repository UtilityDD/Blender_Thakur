"""Reference refinement of thakur_child_finished.blend.

Opens the finished character, saves a separate working file, and never writes
back to the original. Refines the existing meshes (face, hair, cloth, hands,
foot), softens the painted-film shading, rebuilds a thinner ink shell, adds
blink and mouth shape keys, and renders the validation cameras.

Run:
  blender -b thakur_child_finished.blend -P 09_Automation_Scripts/refine_child_to_reference.py
"""

import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "09_Automation_Scripts"))
import scene_look  # noqa: E402

ORIGINAL_NAME = "thakur_child_finished.blend"
WORKING = ROOT / "01_3D_Models" / "Base_Meshes" / "thakur_child_reference_refined.blend"
GEOMETRY_SNAPSHOT = ROOT / "01_3D_Models" / "Base_Meshes" / "thakur_child_reference_refined_v1_geometry.blend"
OUT = ROOT / "05_Scene_Compositions" / "SC01_Refinement" / "reference_refine"

HEAD = Vector((0.0, -0.020, 0.598))
INK_PUSH = 0.00105
INK_RGB = (0.20, 0.11, 0.055)
INK_PREFIXES = (
    "Thakur_Head",
    "Thakur_Neck",
    "Thakur_Hair_Cap",
    "Thakur_Hair_Swoop",
    "Thakur_Ear_L",
    "Thakur_Ear_R",
    "Thakur_Uttoriyo_",
    "Thakur_Dhoti_",
    "Thakur_Forearm_",
    "Thakur_LapHand_",
    "Thakur_FrontFoot_",
)

FACE_PREFIXES = (
    "Thakur_Head",
    "Thakur_Hair_",
    "Thakur_Eye_",
    "Thakur_Brow_",
    "Thakur_Crease_",
    "Thakur_Lash_",
    "Thakur_LowerLid_",
    "Thakur_Nose",
    "Thakur_Nostril_",
    "Thakur_Mouth_",
    "Thakur_Ear",
)


def _smoothstep(edge0, edge1, x):
    if edge1 == edge0:
        return 0.0
    t = min(1.0, max(0.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _edit(obj, fn):
    if obj is None or obj.type != "MESH":
        return
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for vert in bm.verts:
        vert.co = fn(vert.co.copy())
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def _centroids(obj):
    verts = obj.data.vertices
    acc = Vector()
    for vert in verts:
        acc += vert.co
    return acc / max(1, len(verts))


def _matches(name, prefixes):
    return any(name.startswith(prefix) for prefix in prefixes)


def _face_warp(co):
    """Slightly longer oval, narrower chin, softer cheeks. Applied to existing face meshes together."""
    delta = co - HEAD
    if delta.length > 0.24:
        return co
    jaw = _smoothstep(0.015, -0.115, delta.z)
    delta.x *= 1.0 - 0.11 * (jaw ** 1.15)
    delta.z *= 1.035
    if delta.z > 0.045:
        crown = _smoothstep(0.045, 0.12, delta.z)
        delta.x *= 1.0 - 0.02 * crown
    cheek = math.exp(-((delta.z + 0.005) ** 2) / 0.0035) * math.exp(-((abs(delta.x) - 0.052) ** 2) / 0.0016)
    if delta.y < 0.0:
        delta.y -= 0.007 * cheek
    if delta.z < -0.07 and abs(delta.x) < 0.035:
        chin = _smoothstep(-0.07, -0.12, delta.z)
        delta.y -= 0.004 * chin
        delta.z -= 0.004 * chin
    return HEAD + delta


def _hair_detail(co):
    """Side part on character-left (+X), swept fringe, and a soft strand break so the cap is not a helmet."""
    co = _face_warp(co)
    delta = co - HEAD
    x, y, z = co.x, co.y, co.z
    dist = max(delta.length, 1e-5)
    normal = delta / dist

    part_x = 0.010 + max(0.0, delta.z) * 0.08
    groove = math.exp(-((x - part_x) ** 2) / 0.00055) * _smoothstep(-0.02, 0.06, delta.z)
    theta = math.atan2(delta.x, delta.z + 0.02)
    strand = 0.0026 * math.sin(theta * 9.0 + y * 28.0) * _smoothstep(-0.03, 0.05, delta.z)
    inward = 0.0055 * groove
    x -= normal.x * (inward - strand)
    y -= normal.y * (inward * 0.35)
    z -= normal.z * (inward * 0.25)

    if delta.z > 0.055:
        z += 0.007 * _smoothstep(0.055, 0.11, delta.z)

    # Open a forehead and lay the fringe across it, longer on the swept side (-X).
    if y < HEAD.y - 0.006 and -0.015 < delta.z < 0.055 and abs(x) < 0.085:
        sweep = _smoothstep(0.05, -0.06, x)
        z += 0.010 * (1.0 - sweep)
        z -= 0.006 * sweep
        y -= 0.005 * sweep
    return Vector((x, y, z))


def _swoop_detail(co):
    co = _face_warp(co)
    sweep = _smoothstep(0.04, -0.07, co.x)
    co.z += 0.004 * (1.0 - sweep)
    co.z -= 0.007 * sweep
    co.y -= 0.006 * sweep
    return co


def _brow_detail(co, sign):
    co = _face_warp(co)
    co.z -= 0.0035
    outer = max(0.0, sign * (co.x - sign * 0.02))
    co.z += 0.004 * min(1.0, outer / 0.02)
    co.y -= 0.0015
    return co


def _feature_scale(obj, factor):
    center = _centroids(obj)

    def _fn(co):
        return center + (co - center) * factor

    _edit(obj, _fn)


def _eye_asymmetry(obj, dz):
    def _fn(co):
        co = co.copy()
        co.z += dz
        return co

    _edit(obj, _fn)


def _tuck_wrist(co):
    t = _smoothstep(-0.09, -0.20, co.y)
    co = co.copy()
    co.y += 0.022 * t
    co.z -= 0.010 * t
    co.x *= 1.0 - 0.06 * t
    return co


def _close_neckline(co):
    """Lift the deep chest V so only a small neck opening remains, and ridge the diagonal wrap."""
    co = co.copy()
    front = _smoothstep(0.0, -0.06, co.y)
    center = 1.0 - min(1.0, abs(co.x) / 0.10)
    if co.z < 0.40:
        co.z += (0.40 - co.z) * 0.48 * center * front
    band = math.exp(-((co.z - (0.33 - co.x * 0.55)) ** 2) / 0.0018)
    co.y -= 0.007 * band * front
    return co


def _drape_sleeve(co):
    co = co.copy()
    if abs(co.x) > 0.09 and co.z < 0.30:
        t = _smoothstep(0.30, 0.14, co.z)
        co.z -= 0.016 * t
        co.x *= 1.0 + 0.05 * t
        co.y -= 0.008 * t * _smoothstep(0.08, 0.16, abs(co.x))
    if co.z > 0.40 and abs(co.x) < 0.08:
        co.z += 0.012
    return co


def _seat_dhoti(co):
    co = co.copy()
    co.x *= 1.045
    if co.z < 0.055:
        co.z = max(0.020, co.z - 0.008)
    return co


def _thin_minor_axes(obj, factor):
    verts = obj.data.vertices
    if not verts:
        return
    center = _centroids(obj)
    spans = []
    for axis in range(3):
        values = [vert.co[axis] for vert in verts]
        spans.append(max(values) - min(values))
    long_axis = spans.index(max(spans))

    def _fn(co):
        out = co.copy()
        for axis in range(3):
            if axis != long_axis:
                out[axis] = center[axis] + (co[axis] - center[axis]) * factor
        return out

    _edit(obj, _fn)


def _plant_foot():
    names = ["Thakur_FrontFoot_Main"] + ["Thakur_FrontToe_%d" % i for i in range(1, 6)]
    objs = [bpy.data.objects.get(name) for name in names]
    objs = [obj for obj in objs if obj is not None]
    if not objs:
        return
    min_z = min(vert.co.z for obj in objs for vert in obj.data.vertices)
    drop = min_z - 0.020
    if abs(drop) < 0.001:
        return

    def _fn(co):
        co = co.copy()
        co.z -= drop
        return co

    for obj in objs:
        _edit(obj, _fn)
    print("planted front foot, drop", round(drop, 4))


def _refine_face_and_hair():
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or obj.hide_render:
            continue
        name = obj.name
        if name == "Thakur_Hair_Cap":
            _edit(obj, _hair_detail)
        elif name == "Thakur_Hair_Swoop":
            _edit(obj, _swoop_detail)
        elif name.startswith("Thakur_Brow_"):
            sign = 1.0 if name.endswith("_L") else -1.0
            _edit(obj, lambda co, sign=sign: _brow_detail(co, sign))
        elif _matches(name, FACE_PREFIXES):
            _edit(obj, _face_warp)

    for side, dz in (("L", 0.0008), ("R", -0.0014)):
        for obj in bpy.data.objects:
            if obj.name.startswith("Thakur_Eye_%s_" % side):
                _eye_asymmetry(obj, dz)

    for obj in bpy.data.objects:
        if obj.name.startswith("Thakur_Eye_") and ("_Hi1" in obj.name or "_Hi2" in obj.name):
            _feature_scale(obj, 0.52)
        elif "_Iris" in obj.name and obj.name.startswith("Thakur_Eye_"):
            _feature_scale(obj, 1.07)
        elif obj.name.startswith("Thakur_Nose"):
            _feature_scale(obj, 0.86)
        elif obj.name.startswith("Thakur_Nostril_"):
            _feature_scale(obj, 0.90)
        elif obj.name.startswith("Thakur_Mouth_"):
            _feature_scale(obj, 0.90)
        elif obj.name.startswith("Thakur_Ear"):
            _feature_scale(obj, 0.90)
            _edit(obj, lambda co: Vector((co.x, co.y + 0.005, co.z - 0.003)))


def _refine_neck():
    obj = bpy.data.objects.get("Thakur_Neck")
    if obj is None:
        return
    pivot_z = 0.50

    def _fn(co):
        co = co.copy()
        co.z = pivot_z + (co.z - pivot_z) * 0.90
        co.x *= 0.96
        return co

    _edit(obj, _fn)


def _refine_cloth_and_limbs():
    inner = bpy.data.objects.get("Thakur_Uttoriyo_Inner")
    _edit(inner, _close_neckline)
    for name in ("Thakur_Uttoriyo_Shawl_L", "Thakur_Uttoriyo_Shawl_R", "Thakur_Uttoriyo_Back"):
        _edit(bpy.data.objects.get(name), _drape_sleeve)
    for name in ("Thakur_Dhoti_Center", "Thakur_Dhoti_Knee_L", "Thakur_Dhoti_Knee_R"):
        _edit(bpy.data.objects.get(name), _seat_dhoti)
    for obj in bpy.data.objects:
        if obj.name.startswith("Thakur_Forearm_") or obj.name.startswith("Thakur_LapHand_") or obj.name.startswith("Thakur_LapFinger_"):
            _edit(obj, _tuck_wrist)
        if obj.name.startswith("Thakur_LapFinger_"):
            _thin_minor_axes(obj, 0.72)
    _plant_foot()


def _delete_ink():
    for obj in list(bpy.data.objects):
        if not obj.name.startswith("ThakurInk_"):
            continue
        mesh = obj.data if obj.type == "MESH" else None
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh is not None and mesh.users == 0:
            bpy.data.meshes.remove(mesh)


def _rebuild_ink():
    ink = bpy.data.materials.get("M_Ink") or bpy.data.materials.new("M_Ink")
    scene_look._build_flat_emit(ink, INK_RGB, 1.0)
    if hasattr(ink, "use_backface_culling"):
        ink.use_backface_culling = True
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or obj.hide_render:
            continue
        if not _matches(obj.name, INK_PREFIXES):
            continue
        if obj.name.startswith("ThakurInk_"):
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        temp = eval_obj.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(temp)
        eval_obj.to_mesh_clear()
        bm.normal_update()
        push = INK_PUSH * (0.75 if "Head" in obj.name or "Ear" in obj.name or "Hair" in obj.name else 1.0)
        for vert in bm.verts:
            vert.co += vert.normal * push
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        shell_mesh = bpy.data.meshes.new("ThakurInk_" + obj.name[len("Thakur_"):] + "_Mesh")
        bm.to_mesh(shell_mesh)
        bm.free()
        shell_mesh.update()
        shell = bpy.data.objects.new("ThakurInk_" + obj.name[len("Thakur_"):], shell_mesh)
        bpy.context.scene.collection.objects.link(shell)
        shell.data.materials.append(ink)
        try:
            shell.visible_shadow = False
        except Exception:
            pass


def _soften_materials():
    scene_look._build_ghibli_cel_shader(
        _mat("M_Ghibli_Skin"),
        shadow_rgb=(0.66, 0.40, 0.26),
        mid_rgb=(0.88, 0.62, 0.44),
        light_rgb=(0.99, 0.86, 0.72),
        rim_rgb=(1.0, 0.93, 0.72),
        rim_strength=0.18,
        grain_amount=0.028,
        cheek_blush=True,
        ao_weight=0.36,
    )
    scene_look._build_ghibli_cel_shader(
        _mat("M_Ghibli_Cloth_White"),
        shadow_rgb=(0.74, 0.67, 0.55),
        mid_rgb=(0.93, 0.89, 0.82),
        light_rgb=(0.99, 0.97, 0.93),
        rim_rgb=(1.0, 0.95, 0.82),
        rim_strength=0.10,
        grain_amount=0.045,
        cheek_blush=False,
        ao_weight=0.50,
    )
    scene_look._build_ghibli_cel_shader(
        _mat("M_Ghibli_Hair"),
        shadow_rgb=(0.035, 0.018, 0.010),
        mid_rgb=(0.09, 0.048, 0.026),
        light_rgb=(0.18, 0.10, 0.055),
        rim_rgb=(0.55, 0.36, 0.18),
        rim_strength=0.12,
        grain_amount=0.04,
        cheek_blush=False,
        ao_weight=0.28,
    )
    scene_look._build_flat_emit(_mat("M_Eye_Highlight"), (1.0, 0.98, 0.94), 0.55)
    scene_look._build_flat_emit(_mat("M_Eye_Iris"), (0.16, 0.07, 0.030), 1.0)
    scene_look._build_flat_emit(_mat("M_Eye_Pupil"), (0.015, 0.010, 0.008), 1.0)
    scene_look._build_flat_emit(_mat("M_Brow"), (0.07, 0.035, 0.018), 1.0)
    scene_look._build_flat_emit(_mat("M_Lash"), (0.08, 0.04, 0.022), 1.0)
    scene_look._build_flat_emit(_mat("M_Mouth"), (0.55, 0.28, 0.22), 1.0)
    scene_look._build_flat_emit(_mat("M_Lip_Soft"), (0.84, 0.52, 0.42), 1.0)


def _mat(name):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    return mat


def _add_shape_key(obj, name, mover):
    if obj is None or obj.type != "MESH":
        return None
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis", from_mix=False)
    block = obj.data.shape_keys.key_blocks.get(name)
    if block is None:
        block = obj.shape_key_add(name=name, from_mix=False)
    for index, vert in enumerate(obj.data.vertices):
        block.data[index].co = mover(vert.co.copy())
    block.value = 0.0
    return block


def _drive_key(obj, key_name, control, prop):
    block = obj.data.shape_keys.key_blocks.get(key_name)
    if block is None:
        return
    fcurve = block.driver_add("value")
    driver = fcurve.driver
    driver.type = "SCRIPTED"
    driver.expression = "blink" if prop == "blink" else "smile"
    var = driver.variables.new()
    var.name = "blink" if prop == "blink" else "smile"
    var.type = "SINGLE_PROP"
    var.targets[0].id = control
    var.targets[0].data_path = '["%s"]' % prop


def _add_expression_controls():
    control = bpy.data.objects.new("Thakur_FaceControls", None)
    control.empty_display_type = "SPHERE"
    control.empty_display_size = 0.02
    control.location = (0.0, -0.16, 0.72)
    bpy.context.scene.collection.objects.link(control)
    control["blink"] = 0.0
    control["smile"] = 0.0
    try:
        control.id_properties_ui("blink").update(min=0.0, max=1.0, description="Close both eyes")
        control.id_properties_ui("smile").update(min=0.0, max=1.0, description="Widen the peaceful smile")
    except Exception:
        pass

    for name in ("Thakur_Lash_L", "Thakur_Lash_R", "Thakur_Crease_L", "Thakur_Crease_R"):
        obj = bpy.data.objects.get(name)

        def _blink(co, name=name):
            co = co.copy()
            co.z -= 0.0065 if "Lash" in name else 0.004
            return co

        _add_shape_key(obj, "blink", _blink)
        if obj is not None:
            _drive_key(obj, "blink", control, "blink")

    for name in ("Thakur_Mouth_Line", "Thakur_Mouth_LowerLip"):
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        center_x = _centroids(obj).x

        def _smile(co, center_x=center_x):
            co = co.copy()
            corner = min(1.0, abs(co.x - center_x) / 0.018)
            co.z += 0.0032 * corner
            co.y -= 0.0012 * corner
            return co

        _add_shape_key(obj, "smile", _smile)
        _drive_key(obj, "smile", control, "smile")
    return control


def _organize():
    groups = {
        "Character_Head": ("Thakur_Head", "Thakur_Hair_", "Thakur_Eye_", "Thakur_Brow_", "Thakur_Crease_", "Thakur_Lash_", "Thakur_LowerLid_", "Thakur_Nose", "Thakur_Nostril_", "Thakur_Mouth_", "Thakur_Ear", "Thakur_Neck"),
        "Character_Cloth": ("Thakur_Uttoriyo", "Thakur_Dhoti"),
        "Character_HandsFeet": ("Thakur_Forearm_", "Thakur_Lap", "Thakur_Front", "Thakur_Hand_", "Thakur_Finger_", "Thakur_Foot_", "Thakur_Toe_", "Thakur_Arm_", "Thakur_Leg_", "Thakur_Torso"),
        "Character_Ink": ("ThakurInk_",),
        "Validation": ("Cam_Ref_", "Thakur_FaceControls"),
    }
    collections = {}
    for name in groups:
        col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if col.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(col)
        collections[name] = col

    for obj in list(bpy.data.objects):
        target = None
        for col_name, prefixes in groups.items():
            if _matches(obj.name, prefixes):
                target = collections[col_name]
                break
        if target is None:
            continue
        for col in list(obj.users_collection):
            col.objects.unlink(obj)
        target.objects.link(obj)


def _look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _ensure_camera(name, location, target, ortho=False, ortho_scale=1.45, lens=50.0):
    obj = bpy.data.objects.get(name)
    if obj is None:
        data = bpy.data.cameras.new(name)
        obj = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    _look_at(obj, target)
    obj.data.type = "ORTHO" if ortho else "PERSP"
    obj.data.ortho_scale = ortho_scale
    obj.data.lens = lens
    obj.data.clip_start = 0.01
    obj.data.clip_end = 50.0
    return obj


def _setup_cameras():
    _ensure_camera("Cam_Ref_Front", (0.0, -2.6, 0.40), (0.0, 0.0, 0.38), ortho=True, ortho_scale=1.28)
    _ensure_camera("Cam_Ref_Side", (2.6, 0.12, 0.40), (0.0, 0.0, 0.38), ortho=True, ortho_scale=1.28)
    _ensure_camera("Cam_Ref_ThreeQuarter", (0.92, -1.95, 0.52), (0.0, 0.0, 0.40), lens=48.0)
    _ensure_camera("Cam_Ref_Face", (0.0, -0.62, 0.63), (0.0, -0.02, 0.605), lens=62.0)


def _set_garden_visible(visible):
    for obj in bpy.data.objects:
        if obj.name.startswith("Garden_"):
            obj.hide_render = not visible
            obj.hide_viewport = not visible


def _world_color(color, strength):
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("World")
        bpy.context.scene.world = world
    world.use_nodes = True
    for node in world.node_tree.nodes:
        if node.type == "BACKGROUND":
            node.inputs["Color"].default_value = (*color, 1.0)
            node.inputs["Strength"].default_value = strength


def _prepare_render():
    scene = bpy.context.scene
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.use_file_extension = True
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = 0.0
    except Exception:
        pass
    eevee = getattr(scene, "eevee", None)
    if eevee is not None and hasattr(eevee, "taa_render_samples"):
        eevee.taa_render_samples = 24


def _render(camera_name, path):
    scene = bpy.context.scene
    cam = bpy.data.objects.get(camera_name)
    if cam is None:
        print("missing camera", camera_name)
        return
    scene.camera = cam
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print("rendered", path)


def _write_notes():
    text = bpy.data.texts.get("REFERENCE_REFINEMENT_NOTES") or bpy.data.texts.new("REFERENCE_REFINEMENT_NOTES")
    text.clear()
    text.write(
        "Working file refined from thakur_child_finished.blend.\n"
        "Original was not overwritten. Backup: thakur_child_finished_BACKUP_pre_reference_refine.blend.\n"
        "Geometry snapshot: thakur_child_reference_refined_v1_geometry.blend.\n"
        "Visual authority: Divine Glow in a Village Garden.png and IMAGE_B_MASTER_REF.jpg.\n"
        "This blend has no armature. Expression hooks live on Thakur_FaceControls (blink, smile).\n"
        "Hidden legacy body meshes (arms, legs, torso, old dhoti) were preserved and not deleted.\n"
    )


def _guard_original():
    current = Path(bpy.data.filepath)
    if current.name != ORIGINAL_NAME:
        raise RuntimeError("Refusing to edit %s" % current)
    WORKING.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(WORKING))
    if Path(bpy.data.filepath).name == ORIGINAL_NAME:
        raise RuntimeError("save_as did not switch off the original file")


def main():
    _guard_original()
    OUT.mkdir(parents=True, exist_ok=True)
    _setup_cameras()
    _prepare_render()

    halo = bpy.data.objects.get("Light_Halo")
    halo_energy = halo.data.energy if halo else 0.0
    _set_garden_visible(False)
    if halo:
        halo.data.energy = 0.0
    _world_color((0.80, 0.78, 0.74), 1.0)
    _render("Cam_Ref_Front", OUT / "00_before_front.png")

    _refine_face_and_hair()
    _refine_neck()
    _refine_cloth_and_limbs()
    _set_garden_visible(True)
    if halo:
        halo.data.energy = halo_energy
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(GEOMETRY_SNAPSHOT), copy=True)

    _soften_materials()
    _delete_ink()
    _rebuild_ink()
    _add_expression_controls()
    _organize()
    _setup_cameras()
    _write_notes()
    bpy.context.view_layer.update()
    bpy.ops.wm.save_mainfile()

    _set_garden_visible(False)
    if halo:
        halo.data.energy = 0.0
    _world_color((0.80, 0.78, 0.74), 1.0)
    _render("Cam_Ref_Front", OUT / "front_reference_comparison.png")
    _render("Cam_Ref_Face", OUT / "face_closeup.png")
    _render("Cam_Ref_ThreeQuarter", OUT / "three_quarter.png")
    _render("Cam_Ref_Side", OUT / "side.png")

    _set_garden_visible(True)
    if halo:
        halo.data.energy = halo_energy
    _world_color((0.96, 0.88, 0.60), 0.42)
    try:
        bpy.context.scene.view_settings.exposure = -0.08
    except Exception:
        pass
    _render("Cam_Hero", OUT / "cinematic_garden.png")
    bpy.ops.wm.save_mainfile()
    print("WORKING", WORKING)


if __name__ == "__main__":
    main()

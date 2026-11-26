"""
Village garden, inverted-hull ink, divine backlight, and cameras for Blender 5.3.

Call finish_scene() after build_head() and build_body() inside an open file.
This module does not build the character, does not render, and does not run on import.

Character faces -Y. Floor is z=0. Head is near z=0.66.
Camera at -Y looks toward +Y, so the viewer's right is +X.
"""

import math

try:
    import bpy
    import bmesh
    import mathutils
except ImportError:
    bpy = None
    bmesh = None
    mathutils = None


# Portrait cameras. Hero is the seated close view; both track Focus_Hero.
HERO_LOC = (0.05, -1.55, 0.62)
THREE_QUARTER_LOC = (0.85, -1.35, 0.7)
FOCUS_LOC = (0.0, 0.0, 0.42)
LENS_MM = 50.0

# Sun energy is W/m^2. Area and point energies are watts, so the halo is
# higher than the sun key or it would not rim the hair at this distance.
KEY_COLOR = (1.0, 0.93, 0.78)
KEY_ENERGY = 3.5
KEY_FROM = (1.7, -2.3, 2.5)
HALO_COLOR = (1.0, 0.85, 0.55)
HALO_ENERGY = 90.0
HALO_LOC = (0.0, 1.1, 1.15)
HALO_SIZE = 1.5
HALO_AIM = (0.0, 0.0, 0.72)
FILL_COLOR = (0.98, 0.93, 0.84)
FILL_ENERGY = 0.65
FILL_FROM = (-0.9, -2.2, 1.5)
CHEST_COLOR = (1.0, 0.94, 0.84)
CHEST_ENERGY = 3.0
CHEST_LOC = (0.0, -0.40, 0.48)

WORLD_COLOR = (0.85, 0.78, 0.55, 1.0)
INK_RGB = (0.12, 0.07, 0.05)
INK_THICKNESS = -0.0035

MAT_RGB = (0.72, 0.55, 0.32)
MAT_RING_RGB = (0.46, 0.32, 0.16)
EARTH_RGB = (0.62, 0.48, 0.30)
BAMBOO_RGB = (0.62, 0.58, 0.32)
BAMBOO_NODE_RGB = (0.48, 0.44, 0.22)
THATCH_RGB = (0.76, 0.62, 0.32)
DOOR_RGB = (0.40, 0.28, 0.16)
LEAF_RGB = (0.30, 0.52, 0.22)
LEAF_DEEP_RGB = (0.20, 0.40, 0.16)
BACKDROP_RGB = (0.42, 0.52, 0.32)


def finish_scene():
    """Add inverted-hull ink, a woven mat, a simple village garden, divine backlight, and cameras. Do not render."""
    if bpy is None:
        raise RuntimeError("finish_scene() must be called inside Blender.")

    scene = bpy.context.scene
    _configure_scene(scene)
    _set_world(scene)

    ink = _ink_material()
    shell_count = _add_ink_shells(ink)
    _build_mat()
    _build_garden()
    focus = _ensure_empty("Focus_Hero", FOCUS_LOC)
    _build_lights()
    _build_cameras(focus)
    scene.camera = bpy.data.objects["Cam_Hero"]

    print(
        "scene_finish: %d ink shells, Thakur_Mat, village garden, "
        "Light_Key / Light_Halo / Light_Fill / Light_Chest, "
        "Cam_Hero %s, Cam_ThreeQuarter %s. No render."
        % (shell_count, HERO_LOC, THREE_QUARTER_LOC)
    )


def _configure_scene(scene):
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except Exception:
        try:
            scene.render.engine = "BLENDER_EEVEE_NEXT"
        except Exception:
            pass
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.film_transparent = False
    try:
        scene.view_settings.view_transform = "Standard"
    except Exception:
        pass
    try:
        scene.view_settings.look = "None"
    except Exception:
        pass


def _set_world(scene):
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("World_Village")
        scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    bg = next((n for n in nodes if n.type == "BACKGROUND"), None)
    out = next((n for n in nodes if n.type == "OUTPUT_WORLD"), None)
    if bg is None:
        bg = nodes.new("ShaderNodeBackground")
        bg.location = (0, 0)
    if out is None:
        out = nodes.new("ShaderNodeOutputWorld")
        out.location = (280, 0)
    # Drop an HDRI plugged into the sky so the pale gold-green shows.
    color_in = bg.inputs["Color"]
    for link in list(links):
        if link.to_socket == color_in:
            links.remove(link)
    color_in.default_value = WORLD_COLOR
    bg.inputs["Strength"].default_value = 1.0
    already = any(link.from_node == bg and link.to_node == out for link in links)
    if not already:
        links.new(bg.outputs["Background"], out.inputs["Surface"])


def _material(name):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    return mat


def _set_input(node, names, value):
    for name in names:
        sock = node.inputs.get(name)
        if sock is not None:
            sock.default_value = value
            return


def _principled(name, rgb, roughness=0.8, specular=0.25):
    mat = _material(name)
    if hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = False
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    _set_input(bsdf, ("Base Color",), (rgb[0], rgb[1], rgb[2], 1.0))
    _set_input(bsdf, ("Roughness",), roughness)
    _set_input(bsdf, ("Metallic",), 0.0)
    _set_input(bsdf, ("Specular IOR Level", "Specular"), specular)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _ink_material():
    """Unlit warm black. Backface culling keeps only the silhouette outline."""
    mat = _material("M_Ink")
    if hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = True
    if hasattr(mat, "use_backface_culling_shadow"):
        mat.use_backface_culling_shadow = True
    if hasattr(mat, "surface_render_method"):
        try:
            mat.surface_render_method = "DITHERED"
        except Exception:
            pass
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (280, 0)
    emit = nodes.new("ShaderNodeEmission")
    emit.location = (0, 0)
    emit.inputs["Color"].default_value = (INK_RGB[0], INK_RGB[1], INK_RGB[2], 1.0)
    emit.inputs["Strength"].default_value = 1.0
    links.new(emit.outputs["Emission"], out.inputs["Surface"])
    return mat


def _assign_material(obj, mat):
    slots = obj.data.materials
    if len(slots) == 0:
        slots.append(mat)
    else:
        slots[0] = mat


def _put_ink_in_slot1(obj, ink):
    slots = obj.data.materials
    if len(slots) == 0:
        return False
    if len(slots) == 1:
        slots.append(ink)
    else:
        slots[1] = ink
    return True


def _add_ink_shells(ink):
    """Inverted hull on each Thakur_ mesh except eye highlights and the mat."""
    sources = []
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        name = obj.name
        if not name.startswith("Thakur_"):
            continue
        if name.startswith("ThakurInk_") or name.startswith("Thakur_Mat"):
            continue
        if "_Hi" in name:
            continue
        if len(obj.material_slots) < 1:
            continue
        sources.append(obj)

    count = 0
    for src in sources:
        if _add_one_shell(src, ink):
            count += 1
    return count


def _add_one_shell(src, ink):
    shell_name = "ThakurInk_" + src.name[len("Thakur_"):]
    if bpy.data.objects.get(shell_name) is not None:
        return False

    shell = src.copy()
    shell.data = src.data.copy()
    shell.name = shell_name
    shell.data.name = shell_name + "_Mesh"
    _link_like(src, shell)

    shell.parent = src
    shell.parent_type = "OBJECT"
    shell.matrix_parent_inverse = mathutils.Matrix.Identity(4)
    shell.rotation_mode = "XYZ"
    shell.location = (0.0, 0.0, 0.0)
    shell.rotation_euler = (0.0, 0.0, 0.0)
    shell.scale = (1.0, 1.0, 1.0)
    if hasattr(shell, "delta_location"):
        shell.delta_location = (0.0, 0.0, 0.0)
        shell.delta_rotation_euler = (0.0, 0.0, 0.0)
        shell.delta_scale = (1.0, 1.0, 1.0)

    if not _put_ink_in_slot1(shell, ink):
        return False

    mod = shell.modifiers.new(name="InkOutline", type="SOLIDIFY")
    # Negative thickness pushes the shell outward. Flip normals plus backface
    # culling on M_Ink (slot 1) leaves only the silhouette.
    if hasattr(mod, "thickness"):
        mod.thickness = INK_THICKNESS
    if hasattr(mod, "offset"):
        mod.offset = 1.0
    if hasattr(mod, "use_flip_normals"):
        mod.use_flip_normals = True
    if hasattr(mod, "material_offset"):
        mod.material_offset = 1
    if hasattr(mod, "material_offset_rim"):
        mod.material_offset_rim = 1
    if hasattr(mod, "use_rim"):
        mod.use_rim = True
    try:
        shell.visible_shadow = False
    except Exception:
        pass
    return True


def _link_like(src, obj):
    linked = False
    for col in src.users_collection:
        if obj.name not in col.objects:
            col.objects.link(obj)
        linked = True
    if not linked:
        _link_scene(obj)


def _link_scene(obj):
    col = bpy.context.scene.collection
    if obj.name not in col.objects:
        col.objects.link(obj)


def _garden_collection():
    name = "VillageGarden"
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
    root = bpy.context.scene.collection
    if col.name not in root.children:
        try:
            root.children.link(col)
        except RuntimeError:
            pass
    return col


def _new_mesh(name, verts, faces, outward=True):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.validate(verbose=False, clean_customdata=False)
    mesh.update(calc_edges=True)
    if outward:
        _recalc_normals(mesh)
    return mesh


def _recalc_normals(mesh):
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()


def _plane_mesh(name, width, height):
    hx = width * 0.5
    hy = height * 0.5
    verts = [(-hx, -hy, 0.0), (hx, -hy, 0.0), (hx, hy, 0.0), (-hx, hy, 0.0)]
    return _new_mesh(name, verts, [(0, 1, 2, 3)], outward=False)


def _box_mesh(name, sx, sy, sz):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    verts = [
        (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
        (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz),
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    return _new_mesh(name, verts, faces, outward=True)


def _cylinder_mesh(name, radius, depth, segments):
    h = depth * 0.5
    verts = []
    for i in range(segments):
        a = math.tau * i / segments
        verts.append((radius * math.cos(a), radius * math.sin(a), -h))
    for i in range(segments):
        a = math.tau * i / segments
        verts.append((radius * math.cos(a), radius * math.sin(a), h))
    bottom_c = len(verts)
    verts.append((0.0, 0.0, -h))
    top_c = len(verts)
    verts.append((0.0, 0.0, h))
    faces = []
    for i in range(segments):
        n = (i + 1) % segments
        faces.append((i, n, n + segments, i + segments))
        faces.append((bottom_c, n, i))
        faces.append((top_c, i + segments, n + segments))
    return _new_mesh(name, verts, faces, outward=True)


def _cone_mesh(name, radius, depth, segments):
    h = depth * 0.5
    verts = []
    for i in range(segments):
        a = math.tau * i / segments
        verts.append((radius * math.cos(a), radius * math.sin(a), -h))
    base_c = len(verts)
    verts.append((0.0, 0.0, -h))
    apex = len(verts)
    verts.append((0.0, 0.0, h))
    faces = []
    for i in range(segments):
        n = (i + 1) % segments
        faces.append((i, n, apex))
        faces.append((base_c, n, i))
    return _new_mesh(name, verts, faces, outward=True)


def _torus_mesh(name, major, minor, major_seg, minor_seg):
    verts = []
    for i in range(major_seg):
        a = math.tau * i / major_seg
        ca, sa = math.cos(a), math.sin(a)
        for j in range(minor_seg):
            b = math.tau * j / minor_seg
            cb, sb = math.cos(b), math.sin(b)
            ring = major + minor * cb
            verts.append((ring * ca, ring * sa, minor * sb))
    faces = []
    for i in range(major_seg):
        ni = (i + 1) % major_seg
        for j in range(minor_seg):
            nj = (j + 1) % minor_seg
            a = i * minor_seg + j
            b = ni * minor_seg + j
            c = ni * minor_seg + nj
            d = i * minor_seg + nj
            faces.append((a, b, c, d))
    return _new_mesh(name, verts, faces, outward=True)


def _annulus_mesh(name, radius, width, segments):
    inner = radius - width * 0.5
    outer = radius + width * 0.5
    verts = []
    for i in range(segments):
        a = math.tau * i / segments
        ca, sa = math.cos(a), math.sin(a)
        verts.append((inner * ca, inner * sa, 0.0))
        verts.append((outer * ca, outer * sa, 0.0))
    faces = []
    for i in range(segments):
        n = (i + 1) % segments
        i_in, i_out = i * 2, i * 2 + 1
        n_in, n_out = n * 2, n * 2 + 1
        faces.append((i_in, n_in, n_out, i_out))
    return _new_mesh(name, verts, faces, outward=False)


def _ensure_mesh(name, collection, builder):
    obj = bpy.data.objects.get(name)
    if obj is not None and obj.type == "MESH":
        return obj
    mesh = builder()
    obj = bpy.data.objects.new(name, mesh)
    if obj.name not in collection.objects:
        collection.objects.link(obj)
    return obj


def _shade_smooth(obj):
    mesh = obj.data
    polys = mesh.polygons
    edges = mesh.edges
    try:
        polys.foreach_set("use_smooth", [True] * len(polys))
    except Exception:
        for poly in polys:
            try:
                poly.use_smooth = True
            except Exception:
                break
    try:
        edges.foreach_set("use_edge_sharp", [False] * len(edges))
    except Exception:
        pass
    attrs = getattr(mesh, "attributes", None)
    if attrs is not None and "sharp_face" in attrs:
        try:
            attrs["sharp_face"].data.foreach_set("value", [False] * len(polys))
        except Exception:
            pass
    mesh.update()


def _build_mat():
    """Round cane mat under the seated child, with a few darker weave rings."""
    col = _garden_collection()
    mat_m = _principled("M_Mat", MAT_RGB, roughness=0.72, specular=0.2)
    ring_m = _principled("M_Mat_Ring", MAT_RING_RGB, roughness=0.85, specular=0.1)

    mat = _ensure_mesh(
        "Thakur_Mat",
        col,
        lambda: _cylinder_mesh("Thakur_Mat", 0.55, 0.015, 48),
    )
    mat.location = (0.0, 0.0, 0.008)
    mat.rotation_euler = (0.0, 0.0, 0.0)
    mat.scale = (1.0, 1.0, 1.0)
    _assign_material(mat, mat_m)
    _shade_smooth(mat)

    for index, radius in enumerate((0.18, 0.34, 0.48), start=1):
        ring_name = "Thakur_Mat_Ring_%d" % index
        ring = _ensure_mesh(
            ring_name,
            col,
            lambda r=radius: _annulus_mesh(ring_name, r, 0.012, 48),
        )
        ring.parent = mat
        ring.parent_type = "OBJECT"
        ring.matrix_parent_inverse = mathutils.Matrix.Identity(4)
        ring.location = (0.0, 0.0, 0.009)
        ring.rotation_euler = (0.0, 0.0, 0.0)
        ring.scale = (1.0, 1.0, 1.0)
        _assign_material(ring, ring_m)


def _build_garden():
    col = _garden_collection()
    earth = _principled("M_Earth", EARTH_RGB, roughness=0.95, specular=0.08)
    bamboo = _principled("M_Bamboo", BAMBOO_RGB, roughness=0.62, specular=0.18)
    node_m = _principled("M_Bamboo_Node", BAMBOO_NODE_RGB, roughness=0.7, specular=0.12)
    thatch = _principled("M_Thatch", THATCH_RGB, roughness=0.9, specular=0.08)
    door_m = _principled("M_Door", DOOR_RGB, roughness=0.8, specular=0.1)
    leaf = _principled("M_Leaf", LEAF_RGB, roughness=0.55, specular=0.15)
    leaf_deep = _principled("M_Leaf_Deep", LEAF_DEEP_RGB, roughness=0.6, specular=0.12)
    backdrop_m = _principled("M_Backdrop", BACKDROP_RGB, roughness=1.0, specular=0.0)

    ground = _ensure_mesh(
        "Garden_Ground",
        col,
        lambda: _plane_mesh("Garden_Ground", 8.0, 8.0),
    )
    ground.location = (0.0, 0.0, 0.0)
    ground.rotation_euler = (0.0, 0.0, 0.0)
    ground.scale = (1.0, 1.0, 1.0)
    _assign_material(ground, earth)

    _bamboo_post(col, "Garden_Bamboo_L", -1.3, -0.2, bamboo, node_m)
    _bamboo_post(col, "Garden_Bamboo_R", 1.3, -0.2, bamboo, node_m)
    _build_hut(col, bamboo, thatch, door_m)
    _build_leaves(col, leaf, leaf_deep)

    # Vertical foliage wall. Plane normal +Z, rotated +90 X, faces the camera (-Y).
    drop = _ensure_mesh(
        "Garden_Backdrop",
        col,
        lambda: _plane_mesh("Garden_Backdrop", 7.5, 3.4),
    )
    drop.location = (0.0, 2.5, 1.7)
    drop.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    drop.scale = (1.0, 1.0, 1.0)
    _assign_material(drop, backdrop_m)


def _bamboo_post(col, name, x, y, bamboo, node_m):
    post = _ensure_mesh(
        name,
        col,
        lambda: _cylinder_mesh(name, 0.045, 2.2, 12),
    )
    post.location = (x, y, 1.1)
    post.rotation_euler = (0.0, 0.0, 0.0)
    post.scale = (1.0, 1.0, 1.0)
    _assign_material(post, bamboo)

    for index, z in enumerate((0.40, 0.90, 1.40, 1.90)):
        node_name = "%s_Node_%d" % (name, index)
        node = _ensure_mesh(
            node_name,
            col,
            lambda n=node_name: _torus_mesh(n, 0.060, 0.012, 12, 6),
        )
        node.location = (x, y, z)
        node.rotation_euler = (0.0, 0.0, 0.0)
        node.scale = (1.0, 1.0, 0.55)
        _assign_material(node, node_m)


def _build_hut(col, bamboo, thatch, door_m):
    # Viewer's right when the camera looks from -Y.
    wall = _ensure_mesh(
        "Garden_Hut_Wall",
        col,
        lambda: _box_mesh("Garden_Hut_Wall", 1.30, 0.95, 1.05),
    )
    wall.location = (1.6, 1.2, 0.525)
    wall.rotation_euler = (0.0, 0.0, 0.0)
    wall.scale = (1.0, 1.0, 1.0)
    _assign_material(wall, bamboo)

    roof = _ensure_mesh(
        "Garden_Hut_Roof",
        col,
        lambda: _cone_mesh("Garden_Hut_Roof", 0.98, 0.52, 10),
    )
    roof.location = (1.6, 1.2, 1.28)
    roof.rotation_euler = (0.0, 0.0, 0.0)
    roof.scale = (1.0, 1.0, 1.0)
    _assign_material(roof, thatch)

    door = _ensure_mesh(
        "Garden_Hut_Door",
        col,
        lambda: _box_mesh("Garden_Hut_Door", 0.36, 0.04, 0.62),
    )
    door.location = (1.6, 0.70, 0.36)
    door.rotation_euler = (0.0, 0.0, 0.0)
    door.scale = (1.0, 1.0, 1.0)
    _assign_material(door, door_m)

    step = _ensure_mesh(
        "Garden_Hut_Step",
        col,
        lambda: _box_mesh("Garden_Hut_Step", 0.70, 0.32, 0.08),
    )
    step.location = (1.6, 0.58, 0.04)
    step.rotation_euler = (0.0, 0.0, 0.0)
    step.scale = (1.0, 1.0, 1.0)
    _assign_material(step, bamboo)


def _build_leaves(col, leaf, leaf_deep):
    # Large cards behind and to the viewer's left. No image textures.
    cards = [
        ("Garden_Leaf_1", (-1.55, 1.20, 1.20), (70, 8, 28), (0.42, 0.95, 1.0), leaf),
        ("Garden_Leaf_2", (-1.85, 0.35, 1.15), (66, -14, -24), (0.38, 0.82, 1.0), leaf_deep),
        ("Garden_Leaf_3", (-0.75, 1.70, 1.40), (58, 16, 48), (0.48, 1.05, 1.0), leaf),
        ("Garden_Leaf_4", (-2.15, 1.40, 1.45), (78, 6, -8), (0.36, 0.78, 1.0), leaf_deep),
        ("Garden_Leaf_5", (-0.20, 1.90, 1.25), (62, -10, 18), (0.40, 0.90, 1.0), leaf),
    ]
    for name, loc, rot_deg, scale, mat in cards:
        card = _ensure_mesh(name, col, lambda n=name: _plane_mesh(n, 1.0, 1.0))
        card.location = loc
        card.rotation_euler = tuple(math.radians(v) for v in rot_deg)
        card.scale = scale
        _assign_material(card, mat)
        _shade_smooth(card)


def _ensure_empty(name, location):
    obj = bpy.data.objects.get(name)
    if obj is None or obj.type != "EMPTY":
        obj = bpy.data.objects.new(name, None)
        _link_scene(obj)
    obj.empty_display_type = "SPHERE"
    obj.empty_display_size = 0.06
    obj.location = location
    return obj


def _ensure_light(name, light_type):
    obj = bpy.data.objects.get(name)
    if obj is not None and obj.type == "LIGHT" and obj.data.type == light_type:
        return obj
    data = bpy.data.lights.new(name + "_Data", light_type)
    obj = bpy.data.objects.new(name, data)
    _link_scene(obj)
    return obj


def _aim_neg_z(obj, target):
    direction = mathutils.Vector(target) - mathutils.Vector(obj.location)
    if direction.length < 1.0e-6:
        return
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _build_lights():
    key = _ensure_light("Light_Key", "SUN")
    key.data.color = KEY_COLOR
    key.data.energy = KEY_ENERGY
    key.location = KEY_FROM
    _aim_neg_z(key, (0.0, 0.0, 0.52))
    if hasattr(key.data, "angle"):
        key.data.angle = math.radians(2.5)
    if hasattr(key.data, "use_shadow"):
        key.data.use_shadow = True

    halo = _ensure_light("Light_Halo", "AREA")
    halo.data.color = HALO_COLOR
    halo.data.energy = HALO_ENERGY
    halo.data.shape = "SQUARE"
    halo.data.size = HALO_SIZE
    halo.location = HALO_LOC
    _aim_neg_z(halo, HALO_AIM)
    # Glow only. A shadow from this lamp would dump a dark pool on the mat.
    if hasattr(halo.data, "use_shadow"):
        halo.data.use_shadow = False

    fill = _ensure_light("Light_Fill", "SUN")
    fill.data.color = FILL_COLOR
    fill.data.energy = FILL_ENERGY
    fill.location = FILL_FROM
    _aim_neg_z(fill, (0.0, 0.0, 0.42))
    if hasattr(fill.data, "angle"):
        fill.data.angle = math.radians(14.0)
    if hasattr(fill.data, "use_shadow"):
        fill.data.use_shadow = False

    chest = _ensure_light("Light_Chest", "POINT")
    chest.data.color = CHEST_COLOR
    chest.data.energy = CHEST_ENERGY
    chest.location = CHEST_LOC
    if hasattr(chest.data, "shadow_soft_size"):
        chest.data.shadow_soft_size = 0.35
    if hasattr(chest.data, "use_shadow"):
        chest.data.use_shadow = False


def _ensure_camera(name, location):
    obj = bpy.data.objects.get(name)
    if obj is None or obj.type != "CAMERA":
        data = bpy.data.cameras.new(name + "_Data")
        obj = bpy.data.objects.new(name, data)
        _link_scene(obj)
    obj.data.lens = LENS_MM
    obj.data.clip_start = 0.05
    obj.data.clip_end = 80.0
    obj.location = location
    return obj


def _track_to(obj, target):
    tracks = [c for c in obj.constraints if c.type == "TRACK_TO"]
    track = tracks[0] if tracks else obj.constraints.new(type="TRACK_TO")
    for extra in tracks[1:]:
        obj.constraints.remove(extra)
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    track.influence = 1.0


def _build_cameras(focus):
    hero = _ensure_camera("Cam_Hero", HERO_LOC)
    quarter = _ensure_camera("Cam_ThreeQuarter", THREE_QUARTER_LOC)
    _track_to(hero, focus)
    _track_to(quarter, focus)

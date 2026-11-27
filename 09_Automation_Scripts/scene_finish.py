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


def _banana_frond_mesh(name, length=1.25, width=0.28, arch=0.38, segs_u=16, segs_v=8):
    """Sculpted 3D arched banana leaf frond with central midrib and soft ribbed blade."""
    bm = bmesh.new()
    grid = []
    for j in range(segs_u):
        u = j / (segs_u - 1)  # 0 = stem base, 1 = tapered tip
        # Graceful upward-then-drooping arch
        y_len = u * length
        z_arch = math.sin(u * math.pi * 0.78) * arch - (u ** 2.4) * (arch * 0.45)
        # Tapered banana leaf blade width (narrow stem -> wide mid-blade -> pointed tip)
        w_prof = math.sin(min(1.0, max(0.0, (u - 0.08) / 0.92)) * math.pi) ** 0.75
        half_w = width * 0.5 * (0.08 + 0.92 * w_prof)
        row = []
        for i in range(segs_v):
            v = (i / (segs_v - 1)) * 2.0 - 1.0  # -1..+1 across leaf width
            x = v * half_w
            # Gentle V-trough along midrib + subtle transverse banana-leaf ribs
            trough = abs(v) * 0.022 * w_prof
            rib = 0.005 * math.sin(u * 26.0) * abs(v) * w_prof
            row.append(bm.verts.new((x, y_len, z_arch + trough + rib)))
        grid.append(row)
    for j in range(segs_u - 1):
        for i in range(segs_v - 1):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def _foliage_cluster_mesh(name, radius=0.32, seed=1):
    """Organic bumpy Studio Ghibli foliage bush/canopy puff."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=radius)
    for v in bm.verts:
        nx, ny, nz = v.co.x / radius, v.co.y / radius, v.co.z / radius
        bump = (
            1.0
            + 0.16 * math.sin(nx * 4.5 + seed) * math.cos(ny * 4.2 - seed)
            + 0.12 * math.sin(nz * 5.0 + seed * 1.7)
        )
        v.co = (v.co.x * bump, v.co.y * bump, v.co.z * bump * 0.85)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def _build_garden():
    """Rich Studio Ghibli Bengal village garden matching Divine Glow in a Village Garden.png:
    - Foreground segmented bamboo pillars (left & right)
    - Lush 3D arched banana tree fronds (left)
    - Traditional bamboo & thatched-roof hut on raised earthen plinth with steps (right)
    - Overhanging mango tree with golden-yellow mangoes (upper right)
    - Midground bamboo garden fence & sunlit bush foliage clusters
    - Radial golden divine sunbeams & floating golden bokeh motes
    """
    col = _garden_collection()
    earth = _principled("M_Earth", EARTH_RGB, roughness=0.95, specular=0.08)
    plinth_m = _principled("M_Plinth_Earth", (0.58, 0.44, 0.25), roughness=0.92, specular=0.06)
    bamboo = _principled("M_Bamboo", BAMBOO_RGB, roughness=0.62, specular=0.18)
    fence_m = _principled("M_Bamboo_Fence", (0.58, 0.46, 0.24), roughness=0.72, specular=0.12)
    node_m = _principled("M_Bamboo_Node", BAMBOO_NODE_RGB, roughness=0.7, specular=0.12)
    thatch = _principled("M_Thatch", THATCH_RGB, roughness=0.9, specular=0.08)
    door_m = _principled("M_Door", DOOR_RGB, roughness=0.8, specular=0.1)
    leaf = _principled("M_Leaf", LEAF_RGB, roughness=0.55, specular=0.15)
    banana_m = _principled("M_Banana_Leaf", (0.42, 0.66, 0.18), roughness=0.45, specular=0.18)
    leaf_deep = _principled("M_Leaf_Deep", LEAF_DEEP_RGB, roughness=0.6, specular=0.12)
    bark_m = _principled("M_Tree_Bark", (0.34, 0.24, 0.14), roughness=0.9, specular=0.06)
    mango_m = _principled("M_Mango_Fruit", (0.95, 0.72, 0.18), roughness=0.35, specular=0.25)
    backdrop_m = _principled("M_Backdrop", BACKDROP_RGB, roughness=1.0, specular=0.0)
    sunbeam_m = _principled("M_Sunbeam", (1.0, 0.94, 0.62), roughness=1.0, specular=0.0)
    bokeh_m = _principled("M_Bokeh", (1.0, 0.95, 0.65), roughness=1.0, specular=0.0)

    # 1. Courtyard earthen ground
    ground = _ensure_mesh(
        "Garden_Ground",
        col,
        lambda: _plane_mesh("Garden_Ground", 10.0, 10.0),
    )
    ground.location = (0.0, 0.5, 0.0)
    ground.rotation_euler = (0.0, 0.0, 0.0)
    ground.scale = (1.0, 1.0, 1.0)
    _assign_material(ground, earth)

    # 2. Foreground framing bamboo posts (clearly framing left & right edges like reference)
    _bamboo_post(col, "Garden_Bamboo_L", -0.82, -0.20, bamboo, node_m, radius=0.048)
    _bamboo_post(col, "Garden_Bamboo_R", 0.86, -0.18, bamboo, node_m, radius=0.050)

    # 3. Traditional Bengal bamboo & thatch hut on raised earthen plinth (right)
    _build_hut(col, bamboo, node_m, thatch, door_m, plinth_m)

    # 4. Lush 3D arched banana tree fronds (left)
    _build_banana_grove(col, banana_m, leaf_deep, bark_m)

    # 5. Overhanging mango tree with golden-yellow mangoes (upper right)
    _build_mango_tree(col, bark_m, leaf, leaf_deep, mango_m)

    # 6. Midground bamboo garden fence & lush sunlit foliage bushes
    _build_fence_and_bushes(col, fence_m, leaf, leaf_deep)

    # 7. Radial golden divine sunbeams & floating bokeh dust motes
    _build_sunbeams_and_bokeh(col, sunbeam_m, bokeh_m)

    # 8. Soft sunlit watercolor foliage backdrop
    drop = _ensure_mesh(
        "Garden_Backdrop",
        col,
        lambda: _plane_mesh("Garden_Backdrop", 9.5, 4.5),
    )
    drop.location = (0.0, 3.2, 2.0)
    drop.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    drop.scale = (1.0, 1.0, 1.0)
    _assign_material(drop, backdrop_m)


def _bamboo_post(col, name, x, y, bamboo, node_m, radius=0.052, height=2.4):
    post = _ensure_mesh(
        name,
        col,
        lambda: _cylinder_mesh(name, radius, height, 18),
    )
    post.location = (x, y, height * 0.5)
    post.rotation_euler = (0.0, 0.0, 0.0)
    post.scale = (1.0, 1.0, 1.0)
    _assign_material(post, bamboo)
    _shade_smooth(post)

    for index, z in enumerate((0.26, 0.68, 1.12, 1.56, 2.00)):
        if z > height - 0.1:
            continue
        node_name = "%s_Node_%d" % (name, index)
        node = _ensure_mesh(
            node_name,
            col,
            lambda n=node_name, r=radius * 1.12: _torus_mesh(n, r, radius * 0.18, 16, 8),
        )
        node.location = (x, y, z)
        node.rotation_euler = (0.0, 0.0, 0.0)
        node.scale = (1.0, 1.0, 0.55)
        _assign_material(node, node_m)
        _shade_smooth(node)


def _build_hut(col, bamboo, node_m, thatch, door_m, plinth_m):
    """Authentic Bengal bamboo-and-thatch hut on a raised earthen plinth with steps (right)."""
    # Raised earthen plinth
    plinth = _ensure_mesh("Garden_Hut_Plinth", col, lambda: _box_mesh("Garden_Hut_Plinth", 1.55, 1.45, 0.24))
    plinth.location = (1.62, 1.15, 0.12)
    _assign_material(plinth, plinth_m)

    # Two earthen steps on the left-front corner of the plinth (matching reference)
    step1 = _ensure_mesh("Garden_Hut_Step_1", col, lambda: _box_mesh("Garden_Hut_Step_1", 0.36, 0.34, 0.11))
    step1.location = (0.82, 0.72, 0.055)
    _assign_material(step1, plinth_m)

    step2 = _ensure_mesh("Garden_Hut_Step_2", col, lambda: _box_mesh("Garden_Hut_Step_2", 0.24, 0.28, 0.17))
    step2.location = (0.94, 0.74, 0.085)
    _assign_material(step2, plinth_m)

    # Woven bamboo hut walls
    wall = _ensure_mesh("Garden_Hut_Wall", col, lambda: _box_mesh("Garden_Hut_Wall", 1.18, 1.15, 1.18))
    wall.location = (1.76, 1.18, 0.83)
    _assign_material(wall, bamboo)

    # Veranda bamboo corner posts resting on the plinth
    _bamboo_post(col, "Garden_Hut_Post_1", 0.96, 0.56, bamboo, node_m, radius=0.028, height=1.22)
    _bamboo_post(col, "Garden_Hut_Post_2", 1.24, 0.56, bamboo, node_m, radius=0.032, height=1.24)
    _bamboo_post(col, "Garden_Hut_Post_3", 1.04, 1.28, bamboo, node_m, radius=0.028, height=1.22)

    # Sloped overhanging straw thatch roof (pitched toward viewer-left like reference)
    roof = _ensure_mesh("Garden_Hut_Roof", col, lambda: _box_mesh("Garden_Hut_Roof", 1.85, 1.75, 0.16))
    roof.location = (1.42, 1.05, 1.46)
    roof.rotation_euler = (math.radians(6.0), math.radians(-26.0), math.radians(-6.0))
    _assign_material(roof, thatch)

    # Secondary lower thatch eaves layer for lush hand-drawn thickness
    eaves = _ensure_mesh("Garden_Hut_Eaves", col, lambda: _box_mesh("Garden_Hut_Eaves", 1.92, 1.82, 0.08))
    eaves.location = (1.38, 1.02, 1.38)
    eaves.rotation_euler = (math.radians(6.0), math.radians(-26.0), math.radians(-6.0))
    _assign_material(eaves, door_m)


def _build_banana_grove(col, banana_m, leaf_deep, bark_m):
    """Lush 3D curved banana tree stem and fanning fronds framing the left side of the shot."""
    stem = _ensure_mesh("Garden_Banana_Stem", col, lambda: _cylinder_mesh("Garden_Banana_Stem", 0.075, 0.95, 14))
    stem.location = (-0.94, 0.32, 0.45)
    stem.rotation_euler = (math.radians(4.0), math.radians(-8.0), 0.0)
    _assign_material(stem, leaf_deep)
    _shade_smooth(stem)

    # 7 gracefully arched banana fronds fanning across the left & upper-left behind the bamboo pillar
    fronds = [
        ("Garden_Banana_1", (-0.92, 0.28, 0.62), (22, -16, -68), 1.15, 0.26, 0.34, banana_m),
        ("Garden_Banana_2", (-0.90, 0.30, 0.72), (16, -8, -42), 1.12, 0.25, 0.38, banana_m),
        ("Garden_Banana_3", (-0.94, 0.34, 0.78), (12, 6, -15), 1.05, 0.24, 0.34, banana_m),
        ("Garden_Banana_4", (-0.96, 0.36, 0.54), (26, -20, -88), 1.05, 0.24, 0.28, leaf_deep),
        ("Garden_Banana_5", (-0.98, 0.38, 0.68), (18, 16, 22), 1.02, 0.23, 0.30, leaf_deep),
        ("Garden_Banana_6", (-0.88, 0.42, 0.48), (30, -10, -108), 0.95, 0.22, 0.24, banana_m),
        ("Garden_Banana_7", (-1.04, 0.22, 0.40), (32, -26, -54), 0.98, 0.22, 0.26, leaf_deep),
    ]
    for name, loc, rot_deg, flen, fw, farch, mat in fronds:
        f = _ensure_mesh(
            name,
            col,
            lambda n=name, l=flen, w=fw, a=farch: _banana_frond_mesh(n, l, w, a),
        )
        f.location = loc
        f.rotation_euler = tuple(math.radians(v) for v in rot_deg)
        _assign_material(f, mat)
        _shade_smooth(f)


def _build_mango_tree(col, bark_m, leaf, leaf_deep, mango_m):
    """Overhanging mango tree on the upper right with lush canopy & golden mangoes."""
    trunk = _ensure_mesh("Garden_Mango_Trunk", col, lambda: _cylinder_mesh("Garden_Mango_Trunk", 0.095, 1.65, 14))
    trunk.location = (0.96, 1.35, 0.80)
    trunk.rotation_euler = (math.radians(-6.0), math.radians(-16.0), 0.0)
    _assign_material(trunk, bark_m)
    _shade_smooth(trunk)

    # Canopy foliage clusters overhanging upper right inside Hero camera frame
    canopy_specs = [
        ("Garden_Canopy_1", (0.44, 0.85, 1.08), 0.28, 1, leaf),
        ("Garden_Canopy_2", (0.72, 0.78, 1.15), 0.32, 2, leaf_deep),
        ("Garden_Canopy_3", (0.20, 0.96, 1.12), 0.24, 3, leaf),
        ("Garden_Canopy_4", (0.60, 1.05, 0.96), 0.26, 4, leaf_deep),
        ("Garden_Canopy_5", (0.95, 0.85, 1.10), 0.30, 5, leaf),
        ("Garden_Canopy_6", (0.34, 1.08, 0.94), 0.22, 6, leaf),
    ]
    for name, loc, rad, seed, mat in canopy_specs:
        c = _ensure_mesh(name, col, lambda n=name, r=rad, s=seed: _foliage_cluster_mesh(n, r, s))
        c.location = loc
        _assign_material(c, mat)
        _shade_smooth(c)

    # 8 hanging golden-yellow mangoes peeking cleanly from the upper-right canopy
    mango_locs = [
        (0.28, 0.72, 0.96),
        (0.40, 0.68, 0.86),
        (0.52, 0.72, 0.94),
        (0.64, 0.70, 0.82),
        (0.48, 0.78, 0.79),
        (0.74, 0.74, 0.92),
        (0.35, 0.82, 0.90),
        (0.58, 0.76, 1.02),
    ]
    for idx, loc in enumerate(mango_locs, start=1):
        mname = "Garden_Mango_%d" % idx
        m = _ensure_mesh(mname, col, lambda n=mname: _foliage_cluster_mesh(n, 0.032, idx))
        m.location = loc
        m.scale = (0.78, 0.78, 1.28)
        _assign_material(m, mango_m)
        _shade_smooth(m)


def _build_fence_and_bushes(col, fence_m, leaf, leaf_deep):
    """Midground bamboo garden fence (right) and sunlit layered village bushes (left/center)."""
    # Traditional bamboo fence behind the right courtyard
    fence_panel = _ensure_mesh("Garden_Fence_Panel", col, lambda: _box_mesh("Garden_Fence_Panel", 1.35, 0.04, 0.62))
    fence_panel.location = (0.85, 1.85, 0.31)
    _assign_material(fence_panel, fence_m)

    for idx, fx in enumerate((0.22, 0.54, 0.86, 1.18, 1.48), start=1):
        pname = "Garden_Fence_Post_%d" % idx
        p = _ensure_mesh(pname, col, lambda n=pname: _cylinder_mesh(n, 0.022, 0.74, 10))
        p.location = (fx, 1.83, 0.37)
        _assign_material(p, fence_m)

    # Sunlit layered foliage bushes along the left & center midground
    bushes = [
        ("Garden_Bush_1", (-0.85, 1.35, 0.38), 0.42, 11, leaf),
        ("Garden_Bush_2", (-0.42, 1.65, 0.48), 0.46, 12, leaf),
        ("Garden_Bush_3", (-1.28, 1.15, 0.32), 0.38, 13, leaf_deep),
        ("Garden_Bush_4", (-0.65, 1.78, 0.72), 0.44, 14, leaf),
        ("Garden_Bush_5", (0.58, 1.55, 0.24), 0.28, 15, leaf_deep),
        ("Garden_Bush_6", (0.85, 1.45, 0.22), 0.26, 16, leaf),
        ("Garden_Bush_7", (-1.52, 0.55, 0.22), 0.32, 17, leaf_deep),
    ]
    for name, loc, rad, seed, mat in bushes:
        b = _ensure_mesh(name, col, lambda n=name, r=rad, s=seed: _foliage_cluster_mesh(n, r, s))
        b.location = loc
        _assign_material(b, mat)
        _shade_smooth(b)


def _build_sunbeams_and_bokeh(col, sunbeam_m, bokeh_m):
    """Radial golden divine sunbeams behind Balak Thakur's head + floating golden bokeh motes."""
    # 10 soft radial sunbeam shafts fanning from behind the head (0.0, 0.74, 0.62)
    beam_angles = (-62, -45, -30, -16, -4, 10, 24, 38, 52, 66)
    for idx, ang_deg in enumerate(beam_angles, start=1):
        bname = "Garden_Sunbeam_%d" % idx
        beam = _ensure_mesh(bname, col, lambda n=bname: _plane_mesh(n, 0.14, 1.45))
        ang = math.radians(ang_deg)
        beam.location = (math.sin(ang) * 0.55, 0.82, 0.62 + math.cos(ang) * 0.55)
        beam.rotation_euler = (math.radians(90.0), ang, 0.0)
        _assign_material(beam, sunbeam_m)
        try:
            beam.visible_shadow = False
        except Exception:
            pass

    # 18 soft camera-facing golden bokeh light discs (smooth radial falloff in scene_look.py)
    bokeh_coords = [
        (-0.62, 0.55, 0.62, 0.042), (-0.48, 0.48, 0.44, 0.032), (-0.38, 0.60, 0.34, 0.038),
        (-0.72, 0.42, 0.50, 0.028), (-0.44, 0.52, 0.76, 0.034), (-0.32, 0.68, 0.56, 0.026),
        (-0.56, 0.38, 0.28, 0.024), (-0.36, 0.42, 0.22, 0.028), (0.36, 0.62, 0.68, 0.032),
        (0.48, 0.54, 0.42, 0.036), (0.60, 0.65, 0.52, 0.028), (0.32, 0.58, 0.30, 0.024),
        (0.54, 0.48, 0.78, 0.034), (0.68, 0.52, 0.34, 0.026), (-0.68, 0.64, 0.84, 0.040),
        (-0.24, 0.72, 0.82, 0.032), (0.24, 0.72, 0.84, 0.028), (-0.52, 0.50, 0.56, 0.022),
    ]
    for idx, (bx, by, bz, brad) in enumerate(bokeh_coords, start=1):
        kname = "Garden_Bokeh_%d" % idx
        mote = _ensure_mesh(kname, col, lambda n=kname, r=brad * 2.0: _plane_mesh(n, r, r))
        mote.location = (bx, by, bz)
        mote.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        _assign_material(mote, bokeh_m)
        try:
            mote.visible_shadow = False
        except Exception:
            pass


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

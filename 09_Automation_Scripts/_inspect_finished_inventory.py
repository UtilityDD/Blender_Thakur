"""Read-only inventory of thakur_child_finished.blend. Does not save the blend."""
import json
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "05_Scene_Compositions" / "SC01_Refinement" / "inventory_finished.json"

objects = []
for obj in bpy.data.objects:
    mods = []
    for m in obj.modifiers:
        mods.append({
            "name": m.name,
            "type": m.type,
            "show_viewport": m.show_viewport,
            "show_render": m.show_render,
        })
    mats = [s.material.name if s.material else None for s in (obj.material_slots or [])]
    sk = []
    if obj.type == "MESH" and obj.data.shape_keys:
        sk = [k.name for k in obj.data.shape_keys.key_blocks]
    vg = [g.name for g in obj.vertex_groups] if obj.type == "MESH" else []
    entry = {
        "name": obj.name,
        "type": obj.type,
        "parent": obj.parent.name if obj.parent else None,
        "collections": [c.name for c in obj.users_collection],
        "location": [round(v, 4) for v in obj.location],
        "dimensions": [round(v, 4) for v in obj.dimensions],
        "hide_render": obj.hide_render,
        "modifiers": mods,
        "materials": mats,
        "shape_keys": sk,
        "vertex_groups": vg[:24],
        "vertex_group_count": len(vg),
    }
    if obj.type == "MESH":
        entry["verts"] = len(obj.data.vertices)
        entry["polygons"] = len(obj.data.polygons)
    if obj.type == "ARMATURE":
        entry["bones"] = [b.name for b in obj.data.bones]
    objects.append(entry)

payload = {
    "filepath": bpy.data.filepath,
    "scene": bpy.context.scene.name,
    "engine": bpy.context.scene.render.engine,
    "fps": bpy.context.scene.render.fps,
    "frame": [bpy.context.scene.frame_start, bpy.context.scene.frame_end],
    "collections": [c.name for c in bpy.data.collections],
    "materials": [m.name for m in bpy.data.materials],
    "cameras": [o.name for o in bpy.data.objects if o.type == "CAMERA"],
    "lights": [o.name for o in bpy.data.objects if o.type == "LIGHT"],
    "armatures": [o.name for o in bpy.data.objects if o.type == "ARMATURE"],
    "object_count": len(objects),
    "objects": objects,
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
print("WROTE", OUT, "objects", len(objects))

"""Reopen the four GLBs as editable Blender armatures with the run action selected."""

import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]


def save(name):
    src = ROOT / "assets" / "people" / (name + ".glb")
    info = json.loads(src.with_suffix(".json").read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 60
    bpy.ops.import_scene.gltf(filepath=str(src), merge_vertices=True, bone_heuristic="TEMPERANCE")
    arm = next(x for x in sc.objects if x.type == "ARMATURE")
    body = next(x for x in sc.objects if x.type == "MESH")
    me = body.data
    # Preserve the painted face corners across welding. Keep separate skin islands
    # for coincident points with different bind weights.
    ca = me.color_attributes.active_color
    if ca.domain == "POINT":
        vcol = [tuple(ca.data[l.vertex_index].color) for l in me.loops]
        attr = ca.name
        me.color_attributes.remove(ca)
        ca = me.color_attributes.new(attr, "FLOAT_COLOR", "CORNER")
        for el, c in zip(ca.data, vcol):
            el.color = c
        me.color_attributes.active_color = ca
    by_weight = {}
    for v in me.vertices:
        key = tuple(sorted((g.group, round(g.weight, 6)) for g in v.groups if g.weight > 0))
        by_weight.setdefault(key, []).append(v.index)
    bm = bmesh.new()
    bm.from_mesh(me)
    verts = bm.verts[:]
    for indices in by_weight.values():
        if len(indices) > 1:
            bmesh.ops.remove_doubles(bm, verts=[verts[j] for j in indices], dist=1e-7)
    bm.to_mesh(me)
    bm.free()
    me.update()
    assert len(me.loop_triangles) == int(info["triangles"])
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = body
    body.select_set(True)
    me.uv_layers[0].name = "BindProjection"
    me.uv_layers.new(name="Paint")
    me.uv_layers.active_index = 1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.1, island_margin=0.002)
    bpy.ops.object.mode_set(mode="OBJECT")
    body.select_set(False)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    arm.data.display_type = "STICK"
    for act in bpy.data.actions:
        act.use_fake_user = True
        act.use_cyclic = info["clips"][act.name]["loop"]
    for track in arm.animation_data.nla_tracks:
        track.mute = True
    arm.animation_data.action = bpy.data.actions["run"]
    sc.frame_start = 0
    sc.frame_end = round(info["clips"]["run"]["duration"] * 60) - 1
    sc.frame_set(0)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            sp = area.spaces.active
            sp.shading.type = "SOLID"
            sp.shading.color_type = "VERTEX"
            sp.shading.light = "STUDIO"
            sp.overlay.show_overlays = False
            sp.region_3d.view_distance = 2.95
            sp.region_3d.view_location = (0, 0, 0.84)
            sp.region_3d.view_rotation = Vector((0.56, -1, 0.12)).to_track_quat("Z", "Y")
            sp.region_3d.view_perspective = "ORTHO"
    dst = ROOT / "build" / "party" / "blender" / (name + ".blend")
    dst.parent.mkdir(exist_ok=True, parents=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(dst))
    arm = next(x for x in bpy.context.scene.objects if x.type == "ARMATURE")
    body = next(x for x in bpy.context.scene.objects if x.type == "MESH")
    assert body.find_armature() == arm and len(arm.data.bones) == info["bones"]
    assert set(bpy.data.actions.keys()) == set(info["clips"])
    assert len(body.data.loop_triangles) == info["triangles"]
    assert all(1 <= len(v.groups) <= 4 and abs(sum(g.weight for g in v.groups) - 1) < 0.001 for v in body.data.vertices)
    assert arm.animation_data.action.name == "run"
    start = arm.pose.bones["foot_l"].matrix.translation.copy()
    bpy.context.scene.frame_set(9)
    assert (arm.pose.bones["foot_l"].matrix.translation - start).length > 0.12
    print(
        name,
        len(arm.data.bones),
        "bones",
        len(bpy.data.actions),
        "actions",
        len(body.data.vertices),
        "weighted vertices",
        flush=True,
    )


if __name__ == "__main__":
    for actor in sys.argv[sys.argv.index("--") + 1 :]:
        save(actor)

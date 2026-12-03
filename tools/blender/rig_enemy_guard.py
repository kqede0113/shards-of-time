# 雑魚敵「錆びた衛兵」（SM_Enemy_RustedGuard、骨なし）に、UE のマネキンと同じ骨を入れる（2026-12-03）
#   - マネキン（SKM_Manny_Simple、UE から書き出した FBX）の骨と体を読み込み、衛兵をマネキンの正面（-Y）へ向ける（衛兵の正面は +X）
#   - 鎧はばらばらの部品が多く、自動の重み付けが失敗しやすいので、マネキンの体の重みを、いちばん近い面から鎧へ写す（Data Transfer）
#   - 骨と衛兵だけを FBX で書き出す。UE では SK_Mannequin の骨として取り込み、マネキンのアニメをそのまま使う（tools/unreal/setup_enemy_guard_anim.py）
# 使い方: blender -b --factory-startup --python tools/blender/rig_enemy_guard.py -- <マネキン FBX> <衛兵 FBX> <出力 FBX>
import math
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
manny_fbx, guard_fbx, out_fbx = argv
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=manny_fbx, automatic_bone_orientation=False, primary_bone_axis="Y", secondary_bone_axis="X")
arm = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"][0]
body = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.endswith("LOD0")][0]
# 単位: UE から書き出したマネキンの FBX は、アーマチュアの上に縮尺 0.01 の空の親（SKM_Manny_Simple）が付き、骨は cm の数字、体はメートルで読み込まれる。
#   親を外して縮尺を確定させ（骨もメートルの数字に）、体・衛兵はメートルのまま、書き出しで単位の換算をすべての変形に焼き込む（FBX_SCALE_ALL）。
#   アーマチュアの名前は「Armature」（UE は骨として扱わない）
#   （試したが駄目だった: 全体を 100 倍 → 骨だけ 100 倍、骨をメートルにしてふつうに書き出し → 骨だけ 1/100、単位の縮尺 0.01 → 骨が 1/100 のまま）
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
# UE の骨の長さ（基準ポーズの、親に対する位置）は cm の数字で入っていないと、アニメを当てたとき脚や腰が 1/100 に潰れた。
#   骨と体を cm の数字（100 倍）にそろえ、単位の縮尺を 0.01 にして書き出す
bpy.context.scene.unit_settings.scale_length = 0.01
for o in [arm] + [c for c in bpy.context.scene.objects if c.type == "MESH"]:
    if o.parent is None:
        o.scale = (100.0, 100.0, 100.0)
        o.location = o.location * 100.0
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
arm.name = "Armature"
# マネキンの FBX は、骨「root」がアーマチュアそのものとして読み込まれ、骨として残らない。root が無いと、アニメが当たったとき脚が骨盤の高さに潰れた
#   原点に root の骨を作り、親の無い骨をその子にする
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
tops = [b for b in eb if b.parent is None]
print("BONES", len(eb), "tops", [b.name for b in tops])
if "root" not in eb:
    r = eb.new("root")
    r.head = (0.0, 0.0, 0.0)
    r.tail = (0.0, 0.25, 0.0)
    for b in tops:
        b.parent = r
bpy.ops.object.mode_set(mode="OBJECT")
for o in list(bpy.context.scene.objects):
    if o.type == "MESH" and o is not body:
        bpy.data.objects.remove(o)
before = set(bpy.context.scene.objects)
bpy.ops.import_scene.fbx(filepath=guard_fbx)
for o in set(bpy.context.scene.objects) - before:
    if o.name.startswith("UCX_"):
        bpy.data.objects.remove(o)
guard = [o for o in set(bpy.context.scene.objects) - before if o.name in bpy.data.objects and o.type == "MESH"][0]
# 衛兵の正面（+X）をマネキンの正面（-Y）へ
guard.rotation_euler = (guard.rotation_euler.x, guard.rotation_euler.y, guard.rotation_euler.z - math.radians(90))
bpy.context.view_layer.objects.active = guard
guard.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
# マネキンの体の重みを写す
for vg in body.vertex_groups:
    if vg.name not in guard.vertex_groups:
        guard.vertex_groups.new(name=vg.name)
dt = guard.modifiers.new("DT", "DATA_TRANSFER")
dt.object = body
dt.use_vert_data = True
dt.data_types_verts = {"VGROUP_WEIGHTS"}
dt.vert_mapping = "POLYINTERP_NEAREST"
dt.layers_vgroup_select_src = "ALL"
dt.layers_vgroup_select_dst = "NAME"
bpy.ops.object.select_all(action="DESELECT")
guard.select_set(True)
bpy.context.view_layer.objects.active = guard
bpy.ops.object.datalayout_transfer(modifier="DT")
bpy.ops.object.modifier_apply(modifier="DT")
# 重みの無い頂点が残らないように、体の真ん中（spine_02）へ
for v in guard.data.vertices:
    if not v.groups:
        guard.vertex_groups["spine_02"].add([v.index], 1.0, "REPLACE")
print("ARM scale", tuple(arm.scale), "bone pelvis head", tuple(round(v, 3) for v in arm.data.bones["pelvis"].head_local))
mod = guard.modifiers.new("Armature", "ARMATURE")
mod.object = arm
guard.parent = arm
guard.matrix_parent_inverse = arm.matrix_world.inverted()
bpy.data.objects.remove(body)
print("RIGGED", guard.name, len(guard.data.vertices), "groups", len(guard.vertex_groups), "dims", tuple(round(d, 2) for d in guard.dimensions))
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
guard.select_set(True)
bpy.ops.export_scene.fbx(filepath=out_fbx, use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False,
                         primary_bone_axis="Y", secondary_bone_axis="X", apply_unit_scale=True, mesh_smooth_type="FACE",
                         bake_anim=False, armature_nodetype="NULL", apply_scale_options="FBX_SCALE_ALL")
print("EXPORTED", out_fbx)

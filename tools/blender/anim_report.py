# convert_tripo_anim.py と同じ引数で流し、変換したあとのアニメについて、コマごとに
#   体の根元（root）の回転の角度、腰の高さ、メッシュの一番低い点（足の裏。0 なら床に立っている）を書く
# 使い方（開いている Blender には触らない）:
#   blender.exe -b --factory-startup --python tools/blender/anim_report.py -- <convert_tripo_anim.py と同じ引数>
# 出力の FBX は捨ててよい場所を渡す
import bpy
import math
import os
import runpy

runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "convert_tripo_anim.py"), run_name="__main__")
sc = bpy.context.scene
arm = bpy.data.objects["Armature"]
meshes = [o for o in sc.objects if o.type == "MESH"]
fr = arm.animation_data.action.frame_range
step = 3
for f in range(int(fr[0]), int(math.ceil(fr[1])) + 1, step):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    low = 1e9
    for m in meshes:
        ev = m.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ev.matrix_world
        for v in me.vertices:
            z = (mw @ v.co).z
            if z < low:
                low = z
        ev.to_mesh_clear()
    q = arm.pose.bones["root"].rotation_quaternion
    ang = math.degrees(2 * math.acos(min(1.0, abs(q.w))))
    pz = (arm.matrix_world @ arm.pose.bones["pelvis"].head).z
    print("REPORT t %.2f root_deg %5.1f pelvis_z %6.1f mesh_low %6.1f" % (f / sc.render.fps, ang, pz, low))

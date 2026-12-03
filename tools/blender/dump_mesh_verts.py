# FBX の頂点の位置を UE の座標（cm、Y は UE の向き）で JSON に書き出す（Chiffon の塗り用。2026-12-03）
# 必ず別プロセスのバックグラウンドで: blender.exe -b --factory-startup --python tools/blender/dump_mesh_verts.py -- <in.fbx> <out.json>
#   開いている Blender（楓さんの ruins_kit など）には触れない。.blend は開かず保存もしない
import bpy, sys, json
src, dst = sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
dg=bpy.context.evaluated_depsgraph_get()
pts=[]
for o in bpy.context.scene.objects:
    if o.type=="MESH":
        m=o.matrix_world
        for v in o.data.vertices:
            p=m@v.co; pts.append((p.x*100,-p.y*100,p.z*100))
    if o.type=="ARMATURE":
        for b in ["head","pelvis","hand_l"]:
            p=o.matrix_world@o.data.bones[b].head_local; print("BONE",b,round(p.x*100,1),round(-p.y*100,1),round(p.z*100,1))
json.dump(pts,open(dst,"w"))
print("VERTS",len(pts))

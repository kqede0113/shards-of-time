import os
import unreal

out = []
pairs = [("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle", "manny"),
         ("/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/RTG_MM_Idle", "kaede")]
for path, tag in pairs:
    a = unreal.load_asset(path)
    for bone in ("root", "pelvis", "spine_01", "head", "hand_r"):
        try:
            t = unreal.AnimationLibrary.get_bone_pose_for_time(a, bone, 0.0, False)
            out.append("%s %s loc=%s rot=%s scale=%s" % (tag, bone, t.translation, t.rotation.rotator(), t.scale3d))
        except Exception as e:
            out.append("%s %s ERR %s" % (tag, bone, e))
mesh = unreal.load_asset("/Game/ShardsOfTime/Characters/Kaede2/SK_Kaede")
try:
    ref = mesh.get_editor_property("skeleton")
    out.append("skeleton %s" % ref.get_path_name())
except Exception as e:
    out.append("skel ERR %s" % e)
with open(os.path.join(unreal.Paths.project_saved_dir(), "debug_anim.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))

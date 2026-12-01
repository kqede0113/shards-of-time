# 人型の動きを見比べるための並び（開発用）。エディタ上の時報機の間（街の 200m 下）に、マネキンと人型を横一列に置き、
# 同じアニメの同じ瞬間の姿勢で止める。撮るのは MCP の CaptureViewport で、カメラは正面と横から。
#   Saved/review_lineup.txt に "<anim> <時刻>" を書いて流す。anim は walk / idle / jog / ref（バインドポーズ）/ clear（片付け）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/review_lineup.py
import os
import unreal

FOLDER = "Review/Lineup"
Z = -20000.0  # 時報機の間の床（明かりがある）。x = -1000 のあたり
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mode, t = (open(os.path.join(unreal.Paths.project_saved_dir(), "review_lineup.txt")).read().split() + ["0"])[:2]
t = float(t)
NPC = "/Game/ShardsOfTime/Characters/NPC"
MAN = "/Game/Characters/Mannequins"
ANIM_SRC = {"walk": MAN + "/Anims/Unarmed/Walk/MF_Unarmed_Walk_Fwd", "jog": MAN + "/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd",
            "idle": MAN + "/Anims/Unarmed/MM_Idle"}
# 名前, メッシュ, 取り込み済みのリターゲットアニメの場所（{name} はアニメの元の名前）
CHARS = [
    ("Manny", MAN + "/Meshes/SKM_Manny_Simple", None),
    ("Kaede", "/Game/ShardsOfTime/Characters/Kaede2/SK_Kaede", "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/RTG_{name}"),
    ("Rin", NPC + "/SK_Rin", NPC + "/Retarget/{name}_Rin"),
    ("Suzune", NPC + "/SK_Suzune", NPC + "/Retarget/{name}_Suzune"),
    ("Rin06", NPC + "/SK_Rin06", NPC + "/Retarget/{name}_Rin06"),
    ("Guardian", NPC + "/SK_Guardian_Future", "/Game/ShardsOfTime/Characters/Boss/Anims/{name}_Guardian"),
]
RTG = {"Rin": NPC + "/Retarget/RTG_Manny_to_Rin", "Suzune": NPC + "/Retarget/RTG_Manny_to_Suzune",
       "Rin06": NPC + "/Retarget/RTG_Manny_to_Rin06"}

for a in sub.get_all_level_actors():
    if str(a.get_folder_path()).startswith(FOLDER):
        sub.destroy_actor(a)
if mode == "clear":
    raise SystemExit

out = []
for i, (name, mesh_path, anim_fmt) in enumerate(CHARS):
    mesh = unreal.load_asset(mesh_path)
    anim = None
    if mode in ANIM_SRC:
        src = ANIM_SRC[mode]
        base = src.split("/")[-1]
        if anim_fmt is None:
            anim = unreal.load_asset(src)
        else:
            p = anim_fmt.format(name=base)
            if not eal.does_asset_exist(p) and name in RTG:      # NPC は待機しか無いので、見比べ用に歩きと走りもリターゲットする
                folder = p.rsplit("/", 1)[0]
                unreal.IKRetargetBatchOperation.duplicate_and_retarget(
                    [eal.find_asset_data(src)], unreal.load_asset(MAN + "/Meshes/SKM_Manny_Simple"), mesh, unreal.load_asset(RTG[name]),
                    search="", replace="", prefix="", suffix="_" + name, target_path=folder, use_source_path=False,
                    include_referenced_assets=False, overwrite_existing_files=True)
            anim = unreal.load_asset(p) if eal.does_asset_exist(p) else None
    a = sub.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(-1000, -500 + i * 200, Z), unreal.Rotator(0, 0, 0))
    a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False)
    c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(mesh)
    if anim:
        c.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        d = unreal.SingleAnimationPlayData()
        d.set_editor_property("anim_to_play", anim)
        d.set_editor_property("saved_position", t)
        d.set_editor_property("saved_playing", False)
        d.set_editor_property("saved_looping", True)
        c.set_editor_property("animation_data", d)
        c.set_animation(anim)
        c.set_position(t, False)
    a.set_actor_label("Lineup_%s" % name)
    a.set_folder_path(FOLDER)
    out.append("%s anim=%s" % (name, anim.get_name() if anim else None))
print("\n".join(out))

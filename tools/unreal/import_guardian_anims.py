# 番人「歯車の執行者」の攻撃アニメ（Art/Export/TripoAnim/A_Guardian_*.fbx、tools/blender/convert_tripo_anim.py で作る）を
# SK_Guardian_Future の骨に取り込み、技ごとのモンタージュ（スロット DefaultSlot）を作る
#   A_Guardian_Slash  → AM_Guardian_Slash  斬る
#   A_Guardian_Dash   → AM_Guardian_Dash   突進
#   A_Guardian_Ring   → AM_Guardian_Ring   時の環
# どこから再生するか・速さは BP_Boss_Guardian の BossTick（技に入った瞬間に PlayMontage）で決める
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/import_guardian_anims.py
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(REPO, "Art", "Export", "TripoAnim")
DEST = "/Game/ShardsOfTime/Characters/Boss/Anims"
SKEL = unreal.load_asset("/Game/ShardsOfTime/Characters/NPC/SK_Guardian_Future_Skeleton")
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary

tasks = []
for f in sorted(os.listdir(SRC)):
    if not (f.startswith("A_Guardian_") and f.endswith(".fbx")):
        continue
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, f)
    t.destination_path = DEST
    t.destination_name = os.path.splitext(f)[0]
    t.automated = True
    t.replace_existing = True
    t.save = True
    ui = unreal.FbxImportUI()
    ui.import_mesh = False
    ui.import_animations = True
    ui.import_materials = False
    ui.import_textures = False
    ui.skeleton = SKEL
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_ANIMATION
    ui.anim_sequence_import_data.set_editor_property("import_bone_tracks", True)
    ui.anim_sequence_import_data.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    t.options = ui
    tasks.append(t)
at.import_asset_tasks(tasks)

for t in tasks:
    for p in t.imported_object_paths or []:
        seq = unreal.load_asset(p)
        if not isinstance(seq, unreal.AnimSequence):
            continue
        # 足が滑らないよう、体の根元の移動は使わない（動きは BP の LaunchCharacter で出す）
        seq.set_editor_property("force_root_lock", True)
        eal.save_loaded_asset(seq)
        name = seq.get_name().replace("A_", "AM_", 1)
        mp = "%s/%s" % (DEST, name)
        if eal.does_asset_exist(mp):
            # 作り直さない（消すと BP_Boss_Guardian の BossTick からの参照が外れて、技の動きが流れなくなる。2026-12-01 に起きた）。
            # アニメは同じ名前で取り込み直しているので、モンタージュはそのまま新しい動きを使う
            print("anim", seq.get_name(), "len %.2f" % seq.get_play_length(), "-> keep", name)
            continue
        fac = unreal.AnimMontageFactory()
        fac.set_editor_property("source_animation", seq)
        fac.set_editor_property("target_skeleton", SKEL)
        m = at.create_asset(name, DEST, unreal.AnimMontage, fac)
        for prop, bt in (("blend_in", 0.12), ("blend_out", 0.25)):
            ab = m.get_editor_property(prop)
            ab.set_editor_property("blend_time", bt)
            m.set_editor_property(prop, ab)
        eal.save_loaded_asset(m)
        print("anim", seq.get_name(), "len %.2f" % seq.get_play_length(), "->", name)

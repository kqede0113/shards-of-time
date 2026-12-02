# r14 の NPC（Tripo で 3D 化して骨を入れた人）を取り込み、待機のアニメを付けて、各時代の地区に立たせる（2026-12-02）
#   FBX: Art/Export/TripoRiggedNPC/SK_NPC_*.fbx（tools/blender/convert_tripo_rigged.py、身長をそろえて正面 +Y）
#   テクスチャ: 同じ名前の _tex/（Color / NormalGL / ORM）→ MI_SK_NPC_*（M_TripoMaster の子、両面）
#   アニメ: マネキンの MM_Idle を、setup_npc_anim.py と同じ手順（IK リグ → リターゲッター → 複製）で移す
#   置き場所: docs/NPC案.md の「いる地区」。タグ Era_<時代> と Data Layer DL_Era_<時代>。フォルダ Slice/NPC
# 使い方: python tools/unreal/run_in_editor.py tools/unreal/import_npc_r14.py （PIE は止めておく）
import os
import traceback

import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
DEST = "/Game/ShardsOfTime/Characters/NPC"
TEX = "/Game/ShardsOfTime/Textures/TripoPro"
MAT = "/Game/ShardsOfTime/Materials/TripoPro"
FOLDER = "Slice/NPC"
D = {"A": (0, 0), "B": (-6000, 0), "C": (-30000, 0), "D": (0, -21500), "E": (23500, 0), "F": (0, 22800)}
# (SK の名前, 時代, 地区, 地区の中心からのずれ cm, ラベル)。向きは地区の中心を見る
NPCS = [("SK_NPC_PastHagiNagi", "Past", "F", (700, -600), "NPC_Past_HagiNagi"),
        ("SK_NPC_PastKaneshiroTaku", "Past", "C", (900, 700), "NPC_Past_KaneshiroTaku"),        # r16: 骨は rig_by_transfer.py（透から写した）
        ("SK_NPC_PastMinanashiMegumu", "Past", "D", (-700, 600), "NPC_Past_MinanashiMegumu"),    # r16: 湧から写した
        ("SK_NPC_PastTsuzuriAkari", "Past", "E", (-700, -700), "NPC_Past_TsuzuriAkari"),         # r16: 文から写した
        ("SK_NPC_FutureHagiSaki", "Future", "F", (-700, -600), "NPC_Future_HagiSaki"),
        ("SK_NPC_FutureMinanashiWaku", "Future", "D", (700, 600), "NPC_Future_MinanashiWaku"),
        ("SK_NPC_FutureTsuzuriAya", "Future", "E", (-700, -700), "NPC_Future_TsuzuriAya"),
        ("SK_NPC_FutureKaneshiroTooru", "Future", "A", (900, -1600), "NPC_Future_KaneshiroTooru"),
        # 現代の 4 人: 未来の体の白〜灰色の髪を濃い茶に染めた若い姿（r18、npc_variant.py hair。湧は白髪が少なく、ほぼそのまま）
        ("SK_NPC_PresentKaneshiroTooru", "Present", "B", (0, 650), "NPC_Present_KaneshiroTooru"),
        ("SK_NPC_PresentMinanashiWaku", "Present", "D", (700, 600), "NPC_Present_MinanashiWaku"),
        ("SK_NPC_PresentTsuzuriAya", "Present", "E", (-700, -700), "NPC_Present_TsuzuriAya"),
        ("SK_NPC_PresentHagiSaki", "Present", "F", (-700, -600), "NPC_Present_HagiSaki"),
        # 廃墟の 4 人の残響: 未来の体の下半身とところどころが結晶になった姿（r18、npc_variant.py echo）。止まったまま
        ("SK_NPC_RuinsKaneshiroTooruEcho", "Ruins", "A", (900, -1600), "NPC_Ruins_KaneshiroTooruEcho"),
        ("SK_NPC_RuinsMinanashiWakuEcho", "Ruins", "D", (700, 600), "NPC_Ruins_MinanashiWakuEcho"),
        ("SK_NPC_RuinsTsuzuriAyaEcho", "Ruins", "E", (-700, -700), "NPC_Ruins_TsuzuriAyaEcho"),
        ("SK_NPC_RuinsHagiSakiEcho", "Ruins", "F", (-700, -600), "NPC_Ruins_HagiSakiEcho")]
out = []

# setup_npc_anim.py のリターゲットの関数を借りる（下の実行部分は読まない）
_src = open(os.path.join(REPO, "tools", "unreal", "setup_npc_anim.py"), encoding="utf-8").read()
_ns = {}
exec(_src[:_src.index("\ntry:\n")], _ns)
retarget_idle = _ns["retarget_idle"]


def task(fn, dest, name, options=None, save=True):
    t = unreal.AssetImportTask()
    t.filename = fn
    t.destination_path = dest
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = save
    if options:
        t.options = options
    at.import_asset_tasks([t])
    return unreal.load_asset("%s/%s" % (dest, name))


def ground(era, x, y):
    for t in sub.get_all_level_actors():
        if t.get_actor_label() == "World_Terrain_" + era:
            return t.static_mesh_component.line_trace_component(unreal.Vector(x, y, 20000), unreal.Vector(x, y, -20000), True, False, False)[0].z
    return 0.0


master = unreal.load_asset("/Game/ShardsOfTime/Materials/M_TripoMaster")
for a in sub.get_all_level_actors():
    if str(a.get_folder_path()) == FOLDER:
        sub.destroy_actor(a)
dls = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem)
layers = {d.get_data_layer_short_name(): d for d in dls.get_all_data_layers()}
CRYSTAL_ECHO = "/Game/ShardsOfTime/Materials/Ruins/MI_RCrystalClear"


def place(sk, era, dk, ox, oy, label, mesh, anim):
    import math
    cx, cy = D[dk]
    x, y = cx + ox, cy + oy
    a = sub.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(x, y, ground(era, x, y) + 2), unreal.Rotator(0, 0, 0))
    yaw = math.degrees(math.atan2(cy - y, cx - x)) if (ox or oy) else 0.0
    a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)   # 静的のままだと向きが変わらなかった
    # 体の正面は +Y（convert_tripo_rigged.py）。スケルタルメッシュがアクタの根なので、アクタの向きに -90 度を足して正面を相手へ
    a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw - 90.0), True)
    c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(mesh)
    c.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    data = unreal.SingleAnimationPlayData()
    data.set_editor_property("anim_to_play", anim)
    data.set_editor_property("saved_looping", True)
    data.set_editor_property("saved_playing", era != "Ruins")   # 残響は止まったまま
    c.set_editor_property("animation_data", data)
    a.set_actor_label(label)
    a.set_folder_path(FOLDER)
    a.tags = [unreal.Name("Era_" + era), unreal.Name("NPC")]
    if ("DL_Era_" + era) in layers:
        dls.add_actor_to_data_layer(a, layers["DL_Era_" + era])
    out.append("%s %s/%s at (%d, %d) anim %s" % (label, era, dk, x, y, anim.get_name() if anim else None))


done = {}
for sk, era, dk, (ox, oy), label in NPCS:
    try:
        if sk in done:
            mesh, anim = done[sk]
            place(sk, era, dk, ox, oy, label, mesh, anim)
            continue
        fbx = os.path.join(REPO, "Art", "Export", "TripoRiggedNPC", sk + ".fbx")
        ui = unreal.FbxImportUI()
        ui.import_mesh = True
        ui.import_as_skeletal = True
        ui.import_materials = False
        ui.import_textures = False
        ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
        mesh = task(fbx, DEST, sk, ui)
        mi_name = "MI_" + sk
        mi = unreal.load_asset("%s/%s" % (MAT, mi_name)) if eal.does_asset_exist("%s/%s" % (MAT, mi_name)) else at.create_asset(
            mi_name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, master)
        td = os.path.join(REPO, "Art", "Export", "TripoRiggedNPC", sk + "_tex")
        for f in sorted(os.listdir(td)):
            key = os.path.splitext(f)[0].split("_")[-1]
            param = {"Color": "BaseColor", "NormalGL": "Normal", "ORM": "ORM"}.get(key)
            if not param:
                continue
            tx = task(os.path.join(td, f), TEX, os.path.splitext(f)[0], save=False)
            if key == "NormalGL":
                tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                tx.set_editor_property("flip_green_channel", True)
                tx.set_editor_property("srgb", False)
            elif key == "ORM":
                tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
                tx.set_editor_property("srgb", False)
            eal.save_loaded_asset(tx)
            mel.set_material_instance_texture_parameter_value(mi, param, tx)
        o = mi.get_editor_property("base_property_overrides")
        o.set_editor_property("override_two_sided", True)
        o.set_editor_property("two_sided", True)
        mi.set_editor_property("base_property_overrides", o)
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi)
        ms = mesh.get_editor_property("materials")
        for i in range(len(ms)):
            s = ms[i]
            slot = str(s.get_editor_property("material_slot_name"))
            if slot.startswith("Hair"):   # r18: 若い姿の髪（濃い茶）
                hm = unreal.load_asset("%s/MI_%s_Hair" % (MAT, sk)) if eal.does_asset_exist("%s/MI_%s_Hair" % (MAT, sk)) else at.create_asset(
                    "MI_%s_Hair" % sk, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
                mel.set_material_instance_parent(hm, unreal.load_asset(MAT + "/M_NPCHairTint"))
                mel.set_material_instance_texture_parameter_value(hm, "BaseColor", mi.get_texture_parameter_value("BaseColor") if hasattr(mi, "get_texture_parameter_value") else mel.get_material_instance_texture_parameter_value(mi, "BaseColor"))
                mel.update_material_instance(hm)
                eal.save_loaded_asset(hm)
                s.set_editor_property("material_interface", hm)
            elif slot.startswith("Crystal"):   # r18: 残響の結晶の部分
                s.set_editor_property("material_interface", unreal.load_asset(CRYSTAL_ECHO))
            else:
                s.set_editor_property("material_interface", mi)
            ms[i] = s
        mesh.set_editor_property("materials", ms)
        eal.save_loaded_asset(mesh)
        mesh, anim = retarget_idle(sk)
        done[sk] = (mesh, anim)
        place(sk, era, dk, ox, oy, label, mesh, anim)
    except Exception:
        out.append("%s FAILED %s" % (sk, traceback.format_exc()))


unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()   # r19: 外部アクタも確実に保存（再起動で戻っていた）
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print(chr(10).join(out))

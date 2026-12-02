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
        # r16 仮置き: 現代の 4 人は、Tripo のクレジットが戻るまで未来の同じ人の体を使う（文と咲は白髪のまま）
        ("SK_NPC_FutureKaneshiroTooru", "Present", "B", (0, 650), "NPC_Present_KaneshiroTooru"),
        ("SK_NPC_FutureMinanashiWaku", "Present", "D", (700, 600), "NPC_Present_MinanashiWaku"),
        ("SK_NPC_FutureTsuzuriAya", "Present", "E", (-700, -700), "NPC_Present_TsuzuriAya"),
        ("SK_NPC_FutureHagiSaki", "Present", "F", (-700, -600), "NPC_Present_HagiSaki"),
        # r16 仮置き: 廃墟の 4 人の残響は、未来の体を全身の結晶（MI_RCrystalClear）にして同じ座標に立たせる
        ("SK_NPC_FutureKaneshiroTooru", "Ruins", "A", (900, -1600), "NPC_Ruins_KaneshiroTooruEcho"),
        ("SK_NPC_FutureMinanashiWaku", "Ruins", "D", (700, 600), "NPC_Ruins_MinanashiWakuEcho"),
        ("SK_NPC_FutureTsuzuriAya", "Ruins", "E", (-700, -700), "NPC_Ruins_TsuzuriAyaEcho"),
        ("SK_NPC_FutureHagiSaki", "Ruins", "F", (-700, -600), "NPC_Ruins_HagiSakiEcho")]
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
    if era == "Ruins":
        echo = unreal.load_asset(CRYSTAL_ECHO)
        for i in range(len(mesh.get_editor_property("materials"))):
            c.set_material(i, echo)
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
            s.set_editor_property("material_interface", mi)
            ms[i] = s
        mesh.set_editor_property("materials", ms)
        eal.save_loaded_asset(mesh)
        mesh, anim = retarget_idle(sk)
        done[sk] = (mesh, anim)
        place(sk, era, dk, ox, oy, label, mesh, anim)
    except Exception:
        out.append("%s FAILED %s" % (sk, traceback.format_exc()))


unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print(chr(10).join(out))

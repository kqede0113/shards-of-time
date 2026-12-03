# 未来の塔の中・時報機の間の飾り付け（2026-12-03 決定: 凍った巨大な歯車、時計盤の裏、青いネオン、結晶が生えた機械、止まった粒子）
#   E02 の最後（目覚める場所）、E04（負け）、E08（リベンジ）で使う同じ部屋。何度流しても同じになる（前に置いた HallDress を消してから置く）
#   - 時計盤の裏: 奥の壁（+X）に、直径 9m のガラスの文字盤を裏から見たもの。光が透け、数字と目盛りは裏返しの影になる（M_DialBack）
#   - 凍った巨大な歯車: 壁の歯車（SM_TP_Future_WallGear）を大きくして、文字盤の手前に 2 つ。歯に結晶
#   - 結晶が生えた機械: 時報機の足もとと制御盤に、結晶の塊（CrystalSet）
#   - 止まった粒子: NS_Weather を止まった粒（Frozen = 1）で、部屋いっぱいに
#   - 青いネオン: 部屋のメッシュの白い光の筋とネオンを、この部屋だけ青く（MI_Hall_*。未来の通りの MI は変えない）。照明も青く、少し暗く
#   アクタのタグは TowerHall（時代で隠さない）と HallDress、Data Layer は未来（DL_Era_Future）。当たり判定なし
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_hall_dressing.py
import math

import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
dls = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem)
FLOOR = -20000.0
out = []

# ---------------------------------------------------------------- 前のを消す
for a in sub.get_all_level_actors():
    if "HallDress" in [str(t) for t in a.tags]:
        a.destroy_actor()

future_dl = None
for d in dls.get_all_data_layers():
    if "Future" in str(d.get_data_layer_short_name()):
        future_dl = d


def place(cls_or_asset, loc, rot=(0, 0, 0), scale=(1, 1, 1), label="HallDress"):
    if isinstance(cls_or_asset, unreal.StaticMesh):
        a = sub.spawn_actor_from_object(cls_or_asset, unreal.Vector(*loc), unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2]))   # Rotator の位置引数は (roll, pitch, yaw) なので名前で渡す
        smc = a.static_mesh_component
        smc.set_collision_profile_name("NoCollision")
        smc.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    else:
        a = sub.spawn_actor_from_class(cls_or_asset, unreal.Vector(*loc), unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2]))
    a.set_actor_scale3d(unreal.Vector(*scale))
    a.set_actor_label(label)
    a.tags = [unreal.Name("TowerHall"), unreal.Name("HallDress"), unreal.Name("NoCollision")]
    a.set_folder_path("Slice/TowerHall/Dress")
    if future_dl:
        dls.add_actor_to_data_layer(a, future_dl)
    return a


# ---------------------------------------------------------------- マテリアル
MAT = "/Game/ShardsOfTime/Materials/Hall"


def mi_from(src_path, name, color, emis):
    p = MAT + "/" + name
    mi = unreal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset(name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    src = unreal.load_asset(src_path)
    mel.set_material_instance_parent(mi, src.get_editor_property("parent"))
    for v in src.get_editor_property("scalar_parameter_values"):
        mel.set_material_instance_scalar_parameter_value(mi, v.parameter_info.name, v.parameter_value)
    mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(*color))
    mel.set_material_instance_scalar_parameter_value(mi, "Emissive", emis)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    return mi


glow = mi_from("/Game/ShardsOfTime/Materials/Future/MI_FGlowWhite", "MI_Hall_GlowBlue", (0.42, 0.66, 1.0, 1), 5.0)
neon = mi_from("/Game/ShardsOfTime/Materials/Future/MI_FNeonCyan", "MI_Hall_NeonBlue", (0.06, 0.38, 1.0, 1), 22.0)
line = mi_from("/Game/ShardsOfTime/Materials/Future/MI_FLineCyan", "MI_Hall_LineBlue", (0.06, 0.42, 1.0, 1), 7.0)

# 時計盤の裏 M_DialBack: 円の外は切る。ガラス越しの光（青白）と、裏返しの数字・目盛りの影
DP = MAT + "/M_DialBack"
m = unreal.load_asset(DP) if eal.does_asset_exist(DP) else at.create_asset("M_DialBack", MAT, unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(m)
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
m.set_editor_property("two_sided", True)


def E(cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def sc(x, y, v):
    e = E(unreal.MaterialExpressionConstant, x, y)
    e.set_editor_property("r", v)
    return e


def op(cls, x, y, a, b, ao="", bo=""):
    e = E(cls, x, y)
    mel.connect_material_expressions(a, ao, e, "A")
    mel.connect_material_expressions(b, bo, e, "B")
    return e


uv = E(unreal.MaterialExpressionTextureCoordinate, -1400, 0)
# 裏から見るので左右を返す（u → 1 - u）
flip = E(unreal.MaterialExpressionConstant2Vector, -1400, 120)
flip.set_editor_property("r", -1.0)
flip.set_editor_property("g", 1.0)
off = E(unreal.MaterialExpressionConstant2Vector, -1400, 220)
off.set_editor_property("r", 1.0)
off.set_editor_property("g", 0.0)
uvm = op(unreal.MaterialExpressionAdd, -1050, 60, op(unreal.MaterialExpressionMultiply, -1200, 60, uv, flip), off)
tex = E(unreal.MaterialExpressionTextureSample, -850, 60)
tex.set_editor_property("texture", unreal.load_asset("/Game/ShardsOfTime/Textures/Guardian/T_GuardianMask_Etch"))
tex.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
mel.connect_material_expressions(uvm, "", tex, "UVs")
c = E(unreal.MaterialExpressionConstant2Vector, -1400, 380)
c.set_editor_property("r", 0.5)
c.set_editor_property("g", 0.5)
r = E(unreal.MaterialExpressionLength, -1000, 380)
mel.connect_material_expressions(op(unreal.MaterialExpressionMultiply, -1150, 380, op(unreal.MaterialExpressionSubtract, -1250, 380, uv, c), sc(-1250, 460, 2.0)), "", r, "")
inside = E(unreal.MaterialExpressionOneMinus, -850, 380)
mel.connect_material_expressions(r, "", inside, "")
mask = E(unreal.MaterialExpressionCeil, -700, 380)
mel.connect_material_expressions(op(unreal.MaterialExpressionSubtract, -800, 460, inside, sc(-900, 520, 0.0)), "", mask, "")
mel.connect_material_property(mask, "", unreal.MaterialProperty.MP_OPACITY_MASK)
# 光: 中心ほど明るく、数字・目盛り（R）は影
center = op(unreal.MaterialExpressionAdd, -650, 300, sc(-800, 300, 0.35), op(unreal.MaterialExpressionMultiply, -800, 250, inside, sc(-950, 250, 0.9)))
shade = E(unreal.MaterialExpressionOneMinus, -650, 60)
mel.connect_material_expressions(op(unreal.MaterialExpressionMultiply, -720, 60, tex, sc(-850, 160, 0.92), "R"), "", shade, "")
col = E(unreal.MaterialExpressionConstant3Vector, -650, 520)
col.set_editor_property("constant", unreal.LinearColor(0.35, 0.62, 1.0, 1))
emis = op(unreal.MaterialExpressionMultiply, -250, 200, op(unreal.MaterialExpressionMultiply, -400, 200, shade, center), op(unreal.MaterialExpressionMultiply, -450, 520, col, sc(-600, 620, 3.2)))
mel.connect_material_property(emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
base = E(unreal.MaterialExpressionConstant3Vector, -250, -100)
base.set_editor_property("constant", unreal.LinearColor(0.02, 0.03, 0.05, 1))
mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
mel.connect_material_property(sc(-250, 0, 0.15), "", unreal.MaterialProperty.MP_ROUGHNESS)
mel.recompile_material(m)
eal.save_loaded_asset(m)
out.append("materials ok")

# ---------------------------------------------------------------- 部屋の光る筋と照明を青く
for a in sub.get_all_level_actors():
    lab = a.get_actor_label()
    if lab == "SM_Future_TowerHall":
        smc = a.static_mesh_component
        for i, sm in enumerate(smc.static_mesh.get_editor_property("static_materials")):
            nm = str(sm.get_editor_property("material_slot_name"))
            if nm == "M_FGlowWhite":
                smc.set_material(i, glow)
            elif nm == "M_FNeonCyan":
                smc.set_material(i, neon)
            elif nm == "M_FLineCyan":
                smc.set_material(i, line)
    if lab.startswith("HallLight"):
        lc = a.get_component_by_class(unreal.LightComponent)
        if lab.startswith("HallLight_Ring"):
            lc.set_intensity(200.0)
            lc.set_light_color(unreal.LinearColor(0.32, 0.56, 1.0, 1))
        elif lab == "HallLight_Top":
            lc.set_intensity(320.0)
            lc.set_light_color(unreal.LinearColor(0.55, 0.7, 1.0, 1))
        elif lab == "HallLight_TimeSignal":
            lc.set_intensity(900.0)
            lc.set_light_color(unreal.LinearColor(0.6, 0.75, 1.0, 1))

# ---------------------------------------------------------------- 時計盤の裏（奥の壁）
plane = unreal.load_asset("/Engine/BasicShapes/Plane")
dial = place(plane, (1640, 0, -19080), (90, 0, 0), (9.0, 9.0, 1.0), "HallDress_DialBack")
dial.static_mesh_component.set_material(0, m)
dial.static_mesh_component.set_editor_property("cast_shadow", False)
# 文字盤の裏から部屋へ落ちる、弱い青い光
rl = place(unreal.RectLight, (1560, 0, -19080), (0, 180, 0), (1, 1, 1), "HallDress_DialLight")
rlc = rl.get_component_by_class(unreal.RectLightComponent)
rlc.set_intensity(60.0)
rlc.set_light_color(unreal.LinearColor(0.4, 0.62, 1.0, 1))
rlc.set_editor_property("source_width", 800.0)
rlc.set_editor_property("source_height", 800.0)
rlc.set_editor_property("attenuation_radius", 3200.0)

# ---------------------------------------------------------------- 凍った巨大な歯車（文字盤の手前）
gear = unreal.load_asset("/Game/ShardsOfTime/Meshes/TripoPro/SM_TP_Future_WallGear")
gb = gear.get_bounding_box()
size = max(gb.max.y - gb.min.y, gb.max.z - gb.min.z)
out.append("gear bounds %s size %.0f" % (gb, size))
thin_x = (gb.max.x - gb.min.x) < (gb.max.y - gb.min.y)
grot = (0, 0, 0) if thin_x else (0, 90, 0)
g1 = place(gear, (1480, 420, -19560 - 500), (grot[0], grot[1], 14), (1000 / size,) * 3, "HallDress_GiantGear_A")   # 原点は歯車の下の端（直径 10m の中心を z -19560 に）
g2 = place(gear, (1420, -560, -19160 - 310), (grot[0], grot[1], -9), (620 / size,) * 3, "HallDress_GiantGear_B")

# ---------------------------------------------------------------- 結晶
CS = "/Game/ShardsOfTime/Meshes/CrystalSet/"
crys = {n: unreal.load_asset(CS + n) for n in ("SM_CrystalSet_Cluster", "SM_CrystalSet_Shards", "SM_CrystalSet_Pillar", "SM_CrystalSet_Mound")}
k = 0
# 大きさは高さ（cm）で決める（CrystalSet はそのままだと数 m ある）
def hscale(nm, h):
    b = crys[nm].get_bounding_box()
    return h / max(1.0, b.max.z - b.min.z)


# 時報機の足もと（半径 230 のまわり。機械の台から生える）
for ang, nm, h, tilt in ((25, "SM_CrystalSet_Cluster", 150, 14), (140, "SM_CrystalSet_Pillar", 120, -20), (215, "SM_CrystalSet_Cluster", 95, 10),
                         (300, "SM_CrystalSet_Shards", 80, 24), (95, "SM_CrystalSet_Mound", 55, 0), (330, "SM_CrystalSet_Pillar", 70, 30)):
    a_ = math.radians(ang)
    sc_ = hscale(nm, h)
    place(crys[nm], (math.cos(a_) * 230, math.sin(a_) * 230, FLOOR + 12), (tilt, ang, 0), (sc_, sc_, sc_), "HallDress_Crystal_%02d" % k)
    k += 1
# 時報機の胴（高い所に小さく）
for ang, z, h in ((60, 180, 45), (250, 260, 38), (160, 120, 50)):
    a_ = math.radians(ang)
    sc_ = hscale("SM_CrystalSet_Shards", h)
    place(crys["SM_CrystalSet_Shards"], (math.cos(a_) * 150, math.sin(a_) * 150, FLOOR + z), (35, ang, 0), (sc_, sc_, sc_), "HallDress_Crystal_%02d" % k)
    k += 1
# 制御盤（3 つ）
for (x, y) in ((0, -1150), (996, 575), (-996, 575)):
    sc_ = hscale("SM_CrystalSet_Shards", 55)
    place(crys["SM_CrystalSet_Shards"], (x * 0.93, y * 0.93, FLOOR + 110), (15, math.degrees(math.atan2(y, x)), 0), (sc_, sc_, sc_), "HallDress_Crystal_%02d" % k)
    k += 1
# 歯車の歯（凍って止まった）
for (y, z, h) in ((420 + 380, -19560 + 260, 110), (420 - 430, -19560 - 120, 90), (-560 + 250, -19160 + 240, 80), (-560 - 300, -19160 - 80, 70)):
    sc_ = hscale("SM_CrystalSet_Pillar", h)
    place(crys["SM_CrystalSet_Pillar"], (1440, y, z), (0, 180, 35), (sc_, sc_, sc_), "HallDress_Crystal_%02d" % k)
    k += 1
out.append("crystals %d" % k)

# ---------------------------------------------------------------- 止まった粒子
ns = unreal.load_asset("/Game/ShardsOfTime/FX/NS_Weather")
na = place(unreal.NiagaraActor, (-200, 0, -19350), (0, 0, 0), (1, 1, 1), "HallDress_FrozenMotes")
nc = na.get_component_by_class(unreal.NiagaraComponent)
nc.set_asset(ns)
nc.set_variable_float("Rate", 380.0)
nc.set_variable_float("Frozen", 1.0)
nc.set_variable_vec3("Box", unreal.Vector(3600, 3400, 1300))
nc.set_variable_linear_color("DropColor", unreal.LinearColor(0.5, 0.75, 1.0, 0.55))
nc.set_variable_float("FrozenSize", 1.3)
out.append("motes ok")
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
open(unreal.Paths.project_saved_dir() + "setup_hall_dressing.txt", "w", encoding="utf-8").write("\n".join(str(x) for x in out))

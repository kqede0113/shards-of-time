# E02「リンが消える」の Level Sequence（docs/イベントムービー.md の絵コンテ、2026-12-03 決定）
#   /Game/ShardsOfTime/Cinematics/LS_RinVanish（60fps、37.5 秒）。文字なし。セリフは鈴音「カエデ！」だけ（絵コンテ）
#   1) 0〜7 秒      カエデが手前。リンと時計台へ歩く（後ろから）。笑う表情は顔の動きが無いので出していない（仮）
#   2) 7〜11 秒     リンの手のアップ。透けていく（M_CharVanish: 手から広がる。MPC_Cinematic.VanishSpread）。5時59分で世界が少し暗く、街の音が引く
#   3) 11〜14.5 秒  リンが振り返って「カエデ！」（振り返りは体ごと回すだけ。振り返りの動きは仮）
#   4) 14.5〜17.5 秒 カエデが手を伸ばす（マネキンのパンチ RTG_MM_Attack_01 をゆっくり流し、伸びた所で止める。仮）
#   5) 17.5〜23.5 秒 手がすり抜け、リンは光の欠片になって散る（NS_PolyDecompose）。カエデは転ぶ（RTG_MM_Death_Front_01。仮）。
#                   散ったあと細い雨がゆっくり（NS_Weather を 2 段で。路面の濡れはわずか）。暗転
#   6) 25〜37.5 秒  未来の塔の中・時報機の間で目を覚ます。手にカケラ（一度だけ小さく鳴る）。目の前に仮面の番人（素顔は見せない）。
#                   起き上がりは、転ぶ動きの逆再生（仮）。最後は、試作の進行（過去へ）につながる、あたたかい白へ
#   天気と光は心情の表（E02）どおり、さりげなく。雷なし
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/build_e02_sequence.py
import math

import unreal

eal = unreal.EditorAssetLibrary
APE = unreal.AnimPoseExtensions
P = "/Game/ShardsOfTime/Cinematics"
NAME = "LS_RinVanish"
FPS = 60
END_T = 37.5
out = []


def F(t):
    return unreal.FrameNumber(int(round(t * FPS)))


# ---------------------------------------------------------------- シーケンス
if eal.does_asset_exist(P + "/" + NAME):
    seq = unreal.load_asset(P + "/" + NAME)
    for b in seq.get_bindings():
        b.remove()
    for t in seq.get_tracks():
        seq.remove_track(t)
else:
    seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, P, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
seq.set_display_rate(unreal.FrameRate(FPS, 1))
seq.set_tick_resolution(unreal.FrameRate(60000, 1))
seq.set_playback_start(0)
seq.set_playback_end(F(END_T).value)

# ---------------------------------------------------------------- 地面の高さ
world = unreal.EditorLevelLibrary.get_editor_world()


def ground(x, y, top=3000.0):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, top), unreal.Vector(x, y, top - 6000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple()[4].z if hit else 0.0


# ---------------------------------------------------------------- 動きの数値
V = 130.0                      # 二人の歩く速さ（cm/s）。カエデの歩きは 92、鈴音は 145 なので再生の速さで合わせる
K_RATE, R_RATE = V / 92.0, V / 145.0
X0R, X0K, YR, YK = -3000.0, -3060.0, 40.0, -45.0
T_STOP_K, T_STOP_R = 8.5, 9.6
xK = X0K + V * T_STOP_K
xR = X0R + V * T_STOP_R
gK, gR = ground(xK, YK), ground(xR, YR)
dx, dy = xK - xR, YK - YR
face_r = math.degrees(math.atan2(dy, dx))            # 鈴音 → カエデの向き
face_k = math.degrees(math.atan2(-dy, -dx))          # カエデ → 鈴音
R_YAW_END = -90.0 + (face_r - 0.0) if face_r < 0 else -90.0 + face_r - 360.0
LUNGE = 60.0
fk = (math.cos(math.radians(face_k)), math.sin(math.radians(face_k)))
xK2, yK2 = xK + fk[0] * LUNGE, YK + fk[1] * LUNGE
out.append("stop K (%.0f,%.0f,%.0f) R (%.0f,%.0f,%.0f) face_r %.1f face_k %.1f" % (xK, YK, gK, xR, YR, gR, face_r, face_k))

HALL_Z = ground(-1250, 0, top=-19000)
KH = (-1250.0, 0.0, HALL_Z)                          # 時報機の間で倒れているカエデ（頭は +X、番人の方）
out.append("hall floor %.1f" % HALL_Z)

A = "/Game/ShardsOfTime/Characters/"
WALK_K = unreal.load_asset(A + "Kaede2/Retarget/Anims/RTG_MF_Unarmed_Walk_Fwd")
IDLE_K = unreal.load_asset(A + "Kaede2/Retarget/Anims/RTG_MM_Idle")
REACH_K = unreal.load_asset(A + "Kaede2/Retarget/Anims/RTG_MM_Attack_01")
FALL_K = unreal.load_asset(A + "Kaede2/Retarget/Anims/RTG_MM_Death_Front_01")
WALK_R = unreal.load_asset(A + "NPC/Retarget/MF_Unarmed_Walk_Fwd_Suzune")
IDLE_R = unreal.load_asset(A + "NPC/Retarget/MM_Idle_Suzune")
FALL_LEN = FALL_K.get_play_length()


def bone_world(anim, t, bone, loc, yaw):
    """アニメのある時刻の骨の位置を、アクタ（位置 loc・向き yaw）の世界の位置へ"""
    pose = APE.get_anim_pose_at_time(anim, t, unreal.AnimPoseEvaluationOptions())
    p = APE.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD).translation
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return unreal.Vector(loc[0] + p.x * c - p.y * s, loc[1] + p.x * s + p.y * c, loc[2] + p.z)


HAND_R = bone_world(IDLE_R, 0.0, "hand_r", (xR, YR, gR), -90.0)
HAND_K_HALL = bone_world(FALL_K, FALL_LEN - 0.01, "hand_r", KH, -90.0)
out.append("rin hand %s, kaede hand (hall) %s" % (HAND_R, HAND_K_HALL))


# ---------------------------------------------------------------- 道具
def look(frm, to):
    ddx, ddy, ddz = to[0] - frm[0], to[1] - frm[1], to[2] - frm[2]
    return math.degrees(math.atan2(ddz, math.hypot(ddx, ddy))), math.degrees(math.atan2(ddy, ddx))


def spawn(cls, label):
    b = seq.add_spawnable_from_class(cls)
    b.set_display_name(label)
    return b


def spawn_range(b, t0, t1):
    """スポーンのトラックを t0〜t1 だけ出す"""
    trs = b.find_tracks_by_type(unreal.MovieSceneSpawnTrack)
    tr = trs[0] if trs else b.add_track(unreal.MovieSceneSpawnTrack)
    secs = tr.get_sections()
    sec = secs[0] if secs else tr.add_section()
    sec.set_range(0, F(END_T).value)
    ch = sec.get_all_channels()[0]
    for k in list(ch.get_keys()):
        ch.remove_key(k)
    ch.add_key(F(0.0), t0 <= 0.0)
    if t0 > 0.0:
        ch.add_key(F(t0), True)
    if t1 < END_T:
        ch.add_key(F(t1), False)


def xform(b, keys, t0=0.0, t1=END_T, interp="cubic"):
    """keys: [(t, (x,y,z), (pitch, yaw, roll))]"""
    tr = b.add_track(unreal.MovieScene3DTransformTrack)
    sec = tr.add_section()
    sec.set_range(F(t0).value, F(t1).value)
    ch = sec.get_all_channels()
    for t, pos, rot in keys:
        vals = (pos[0], pos[1], pos[2], rot[2], rot[0], rot[1])
        for c, v in zip(ch[:6], vals):
            k = c.add_key(F(t), v)
            try:
                k.set_interpolation_mode(unreal.RichCurveInterpMode.RCIM_CUBIC if interp == "cubic" else unreal.RichCurveInterpMode.RCIM_LINEAR)
                if interp == "cubic":
                    k.set_tangent_mode(unreal.RichCurveTangentMode.RCTM_AUTO)
            except Exception:
                pass
    return sec


def anim(b, seqasset, t0, t1, rate=1.0, start=0.0, reverse=False, row=0):
    tr = b.find_tracks_by_type(unreal.MovieSceneSkeletalAnimationTrack)
    tr = tr[0] if tr else b.add_track(unreal.MovieSceneSkeletalAnimationTrack)
    sec = tr.add_section()
    sec.set_range(F(t0).value, F(t1).value)
    sec.set_row_index(row)
    pr = sec.get_editor_property("params")
    pr.set_editor_property("animation", seqasset)
    tw = pr.get_editor_property("play_rate")          # UE 5.8: 再生の速さは MovieSceneTimeWarpVariant
    tw.set_fixed_play_rate(rate)
    pr.set_editor_property("play_rate", tw)
    pr.set_editor_property("reverse", reverse)
    tick = 60000
    if reverse:
        # 逆に流すときは、終わりの側を詰めて、start から逆へ
        pr.set_editor_property("end_frame_offset", unreal.FrameNumber(int(round((seqasset.get_play_length() - start) * tick))))
    else:
        pr.set_editor_property("start_frame_offset", unreal.FrameNumber(int(round(start * tick))))
    sec.set_editor_property("params", pr)
    return sec


def hold(b, seqasset, t_anim, t0, t1, row=0):
    """t_anim の姿勢のまま止める（ごく遅く流す）"""
    return anim(b, seqasset, t0, t1, rate=0.0005, start=t_anim, row=row)


def float_prop(b, prop, keys):
    tr = b.add_track(unreal.MovieSceneFloatTrack)
    tr.set_property_name_and_path(prop, prop)
    sec = tr.add_section()
    sec.set_range(0, F(END_T).value)
    ch = sec.get_all_channels()[0]
    for t, v in keys:
        ch.add_key(F(t), v)
    return tr


def attach(b, parent_binding, socket, t0, t1):
    tr = b.add_track(unreal.MovieScene3DAttachTrack)
    sec = tr.add_section()
    sec.set_range(F(t0).value, F(t1).value)
    bid = unreal.MovieSceneSequenceExtensions.get_portable_binding_id(seq, seq, parent_binding) if hasattr(unreal.MovieSceneSequenceExtensions, "get_portable_binding_id") else seq.get_binding_id(parent_binding)
    sec.set_constraint_binding_id(bid)
    sec.set_editor_property("attach_socket_name", socket)
    return sec


# ---------------------------------------------------------------- カエデ（街）
kaede = spawn(unreal.SkeletalMeshActor, "Kaede")
tk = kaede.get_object_template()
tk.skeletal_mesh_component.set_skeletal_mesh_asset(unreal.load_asset(A + "Kaede2/SK_Kaede"))
tk.skeletal_mesh_component.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
spawn_range(kaede, 0.0, 24.4)
xform(kaede, [(0.0, (X0K, YK, ground(X0K, YK)), (0, -90, 0)),
              (T_STOP_K, (xK, YK, gK), (0, -90, 0)),
              (13.0, (xK, YK, gK), (0, -90, 0)),
              (14.4, (xK, YK, gK), (0, face_k - 90.0, 0)),
              (16.0, (xK2, yK2, gK), (0, face_k - 90.0, 0)),
              (18.3, (xK2, yK2, gK), (0, face_k - 90.0, 0)),
              (19.5, (xK2 + fk[0] * 45, yK2 + fk[1] * 45, gK), (0, face_k - 90.0, 0))], interp="linear")
anim(kaede, WALK_K, 0.0, T_STOP_K, rate=K_RATE)
anim(kaede, IDLE_K, T_STOP_K, 14.6, rate=1.0)
anim(kaede, REACH_K, 14.6, 15.4, rate=0.35, start=0.05)
hold(kaede, REACH_K, 0.33, 15.4, 18.3)
anim(kaede, FALL_K, 18.3, 18.3 + FALL_LEN / 0.85, rate=0.85)
hold(kaede, FALL_K, FALL_LEN - 0.01, 18.3 + FALL_LEN / 0.85, 24.4)

# ---------------------------------------------------------------- 鈴音
rin = spawn(unreal.SkeletalMeshActor, "Suzune")
tr_ = rin.get_object_template()
tr_.skeletal_mesh_component.set_skeletal_mesh_asset(unreal.load_asset(A + "NPC/SK_Suzune"))
tr_.skeletal_mesh_component.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
tr_.skeletal_mesh_component.set_material(0, unreal.load_asset("/Game/ShardsOfTime/Materials/Cinematic/MI_SK_Suzune_Vanish"))
spawn_range(rin, 0.0, 17.9)
xform(rin, [(0.0, (X0R, YR, ground(X0R, YR)), (0, -90, 0)),
            (T_STOP_R, (xR, YR, gR), (0, -90, 0)),
            (11.6, (xR, YR, gR), (0, -90, 0)),
            (12.4, (xR, YR, gR), (0, R_YAW_END, 0))], interp="linear")
anim(rin, WALK_R, 0.0, T_STOP_R, rate=R_RATE)
anim(rin, IDLE_R, T_STOP_R, 17.9, rate=0.8)

# ---------------------------------------------------------------- 鈴音の光、散る光、雨
rl = spawn(unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_CineLight.BP_CineLight_C"), "RinLight")
tl = rl.get_object_template()
tl.set_editor_property("Scale", 90.0)
tl.set_editor_property("Color", unreal.LinearColor(1.0, 0.77, 0.47, 1.0))
tl.set_editor_property("Radius", 520.0)
spawn_range(rl, 7.0, 21.5)
xform(rl, [(7.0, (xR, YR + 10, gR + 110), (0, 0, 0))])
float_prop(rl, "Glow", [(7.0, 0.0), (8.5, 0.15), (10.6, 0.4), (14.5, 1.0), (17.6, 1.6), (17.9, 4.5), (19.2, 0.4), (21.0, 0.0)])

fx = spawn(unreal.NiagaraActor, "LightShards")
tf = fx.get_object_template()
nc = tf.niagara_component
nc.set_asset(unreal.load_asset("/Game/ShardsOfTime/FX/NS_PolyDecompose"))
unreal.NiagaraFunctionLibrary.override_system_user_variable_static_mesh(nc, "SourceMesh", unreal.load_asset("/Game/ShardsOfTime/Meshes/Tripo/SM_Char_Suzune"))
for k_, v_ in (("Mode", 0.0), ("Duration", 2.6), ("Spread", 160.0), ("Lift", 260.0), ("ShardSize", 4.0)):
    nc.set_variable_float(k_, v_)
nc.set_variable_int("Count", 1100)
nc.set_variable_linear_color("BaseColor", unreal.LinearColor(0.85, 0.72, 0.6, 1))
nc.set_variable_linear_color("GlowColor", unreal.LinearColor(2.4, 1.6, 0.7, 1))
spawn_range(fx, 17.9, 24.4)
xform(fx, [(17.9, (xR, YR, gR), (0, face_r, 0))])

for i, (t0, rate) in enumerate(((20.4, 300.0), (21.6, 500.0))):
    rn = spawn(unreal.NiagaraActor, "Rain%d" % i)
    rc = rn.get_object_template().niagara_component
    rc.set_asset(unreal.load_asset("/Game/ShardsOfTime/FX/NS_Weather"))
    rc.set_variable_float("Rate", rate)
    rc.set_variable_float("Frozen", 0.0)
    rc.set_variable_float("DropWidth", 0.8)
    rc.set_variable_vec3("Box", unreal.Vector(2600, 2600, 1300))
    rc.set_variable_linear_color("DropColor", unreal.LinearColor(0.62, 0.68, 0.75, 0.3))
    spawn_range(rn, t0, 24.4)
    xform(rn, [(t0, (xK + 300, 0.0, gK + 600), (0, 0, 0))])

# ---------------------------------------------------------------- 時報機の間のカエデとカケラ
kh = spawn(unreal.SkeletalMeshActor, "KaedeHall")
tkh = kh.get_object_template()
tkh.skeletal_mesh_component.set_skeletal_mesh_asset(unreal.load_asset(A + "Kaede2/SK_Kaede"))
tkh.skeletal_mesh_component.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
spawn_range(kh, 24.4, END_T)
xform(kh, [(24.4, KH, (0, -90, 0))])
hold(kh, FALL_K, FALL_LEN - 0.01, 24.4, 29.6)
RISE_TO = FALL_LEN * 0.45
anim(kh, FALL_K, 29.6, 29.6 + (FALL_LEN - RISE_TO) / 0.35, rate=0.35, start=RISE_TO, reverse=True)
hold(kh, FALL_K, RISE_TO, 29.6 + (FALL_LEN - RISE_TO) / 0.35, END_T)

kak = spawn(unreal.StaticMeshActor, "Kakera")
tkk = kak.get_object_template()
tkk.static_mesh_component.set_static_mesh(unreal.load_asset("/Game/ShardsOfTime/Meshes/Props/SM_Kakera"))
tkk.static_mesh_component.set_collision_profile_name("NoCollision")
tkk.static_mesh_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
spawn_range(kak, 24.4, END_T)
attach(kak, kh, "hand_r", 24.4, END_T)
xform(kak, [(24.4, (4.0, 2.0, -3.0), (0, 0, 70)), (END_T, (4.0, 2.0, -3.0), (0, 0, 70))])
kl = spawn(unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_CineLight.BP_CineLight_C"), "KakeraLight")
tkl = kl.get_object_template()
tkl.set_editor_property("Scale", 28.0)
tkl.set_editor_property("Color", unreal.LinearColor(1.0, 0.8, 0.52, 1.0))
tkl.set_editor_property("Radius", 260.0)
spawn_range(kl, 24.4, END_T)
attach(kl, kak, "", 24.4, END_T)
xform(kl, [(24.4, (0.0, 0.0, 8.0), (0, 0, 0)), (END_T, (0.0, 0.0, 8.0), (0, 0, 0))])
float_prop(kl, "Glow", [(24.4, 0.3), (27.2, 0.3), (27.45, 3.0), (28.6, 0.8), (END_T, 0.8)])

# ---------------------------------------------------------------- ポストプロセス（5時59分で少し暗く / 消えたあと寒色 / 時報機の間）
def ppv(label, bias, temp, sat, weights):
    b = spawn(unreal.PostProcessVolume, label)
    t = b.get_object_template()
    t.set_editor_property("unbound", True)
    t.set_editor_property("priority", 10.0)
    s = t.get_editor_property("settings")
    s.set_editor_property("override_auto_exposure_bias", True)
    s.set_editor_property("auto_exposure_bias", bias)
    s.set_editor_property("override_white_temp", True)
    s.set_editor_property("white_temp", temp)
    s.set_editor_property("override_color_saturation", True)
    s.set_editor_property("color_saturation", unreal.Vector4(sat, sat, sat, 1.0))
    t.set_editor_property("settings", s)
    t.set_editor_property("blend_weight", 0.0)
    float_prop(b, "BlendWeight", weights)
    return b


ppv("PP_559", -0.3, 6500.0, 1.0, [(0.0, 0.0), (8.2, 0.0), (9.6, 1.0), (17.6, 1.0), (19.0, 0.4), (24.3, 0.4), (24.4, 0.0)])
ppv("PP_After", 0.0, 7300.0, 0.92, [(0.0, 0.0), (19.0, 0.0), (22.0, 1.0), (24.3, 1.0), (24.4, 0.0)])
ppv("PP_Hall", -0.35, 7600.0, 0.95, [(0.0, 0.0), (24.39, 0.0), (24.4, 1.0), (END_T, 1.0)])

# ---------------------------------------------------------------- MPC（透ける・濡れる）
def mpc_track(path, keys_by_name):
    tr = seq.add_track(unreal.MovieSceneMaterialParameterCollectionTrack)
    tr.set_editor_property("mpc", unreal.load_asset(path))
    sec = tr.add_section()
    sec.set_range(0, F(END_T).value)
    for nm, keys in keys_by_name.items():
        for t, v in keys:
            sec.add_scalar_parameter_key(nm, F(t), v)


mpc_track("/Game/ShardsOfTime/Materials/Cinematic/MPC_Cinematic", {
    "VanishSpread": [(0.0, 0.0), (7.6, 0.0), (10.6, 28.0), (14.5, 52.0), (17.6, 85.0)],
    "VanishGlow": [(0.0, 0.0), (7.6, 0.0), (10.6, 0.12), (14.5, 0.3), (17.6, 0.6)],
})
mpc_track("/Game/ShardsOfTime/Materials/MPC_Weather", {
    "Wetness": [(0.0, 0.0), (20.6, 0.0), (23.5, 0.1), (24.3, 0.1), (24.4, 0.0)],
    "RainAmount": [(0.0, 0.0), (20.6, 0.0), (22.0, 0.25), (24.3, 0.25), (24.4, 0.0)],
})

# ---------------------------------------------------------------- 太陽（夜明け前: 時計台の向こうの低い光）
sun = [a for a in unreal.EditorLevelLibrary.get_all_level_actors() if isinstance(a, unreal.DirectionalLight)][0]
sb = seq.add_possessable(sun)
sl = sun.get_actor_location()
xform(sb, [(0.0, (sl.x, sl.y, sl.z), (-8.0, 180.0, 0.0)), (24.3, (sl.x, sl.y, sl.z), (-8.0, 180.0, 0.0))], t0=0.0, t1=24.4)

# ---------------------------------------------------------------- 音
def audio(path, t0, t1, vol_keys=None, loop=False):
    tr = seq.add_track(unreal.MovieSceneAudioTrack)
    sec = tr.add_section()
    sec.set_sound(unreal.load_asset(path))
    sec.set_range(F(t0).value, F(t1).value)
    try:
        sec.set_editor_property("looping", loop)
    except Exception:
        pass
    if vol_keys:
        for ch in sec.get_all_channels():
            if "Volume" in str(ch.get_name()):
                for t, v in vol_keys:
                    ch.add_key(F(t), v)
    return sec


AU = "/Game/ShardsOfTime/Audio/"
audio(AU + "Ambience/AMB_Dawn", 0.0, 19.5, [(0.0, 0.0), (1.0, 1.0), (8.3, 1.0), (9.6, 0.22), (17.5, 0.22), (19.5, 0.0)], loop=True)
audio(AU + "Voice/VO_suzune_05", 12.5, 13.5)
audio(AU + "Ambience/SFX_LightScatter", 17.9, 21.4)
audio(AU + "Ambience/AMB_RainLight", 20.3, 24.0, [(20.3, 0.0), (22.8, 0.7), (23.3, 0.7), (24.0, 0.0)], loop=True)
audio(AU + "Ambience/AMB_HallHum", 24.4, END_T, [(24.4, 0.0), (26.5, 0.8), (36.0, 0.8), (END_T, 0.0)], loop=True)
audio(AU + "Ambience/SFX_KakeraChime", 27.3, 30.3)

# ---------------------------------------------------------------- 暗転・あたたかい白
fade = seq.add_track(unreal.MovieSceneFadeTrack)
s1 = fade.add_section()
s1.set_range(0, F(27.6).value)
c1 = s1.get_all_channels()[0]
for t, v in ((0.0, 1.0), (1.2, 0.0), (22.3, 0.0), (23.5, 1.0), (25.0, 1.0), (27.0, 0.0)):
    c1.add_key(F(t), v)
s2 = fade.add_section()
s2.set_range(F(35.3).value, F(END_T).value)
s2.set_row_index(1)
s2.set_editor_property("fade_color", unreal.LinearColor(1.0, 0.92, 0.75, 1.0))
c2 = s2.get_all_channels()[0]
for t, v in ((35.3, 0.0), (37.3, 1.0)):
    c2.add_key(F(t), v)

# ---------------------------------------------------------------- カメラ
cut = seq.add_track(unreal.MovieSceneCameraCutTrack)


def camera(label, t0, t1, keys, focal, aperture, focus):
    """keys: [(t, from, to)]。focus: 焦点の距離（cm）"""
    b = spawn(unreal.CineCameraActor, label)
    t = b.get_object_template()
    cc = t.get_cine_camera_component() or t.get_editor_property("camera_component")
    fs = cc.get_editor_property("focus_settings")
    fs.set_editor_property("focus_method", unreal.CameraFocusMethod.MANUAL)
    fs.set_editor_property("manual_focus_distance", focus)
    cc.set_editor_property("focus_settings", fs)
    cc.set_editor_property("current_focal_length", focal)
    cc.set_editor_property("current_aperture", aperture)
    xs = []
    for tt, frm, to in keys:
        pitch, yaw = look(frm, to)
        xs.append((tt, frm, (pitch, yaw, 0.0)))
    xform(b, xs, t0, t1)
    sec = cut.add_section()
    sec.set_range(F(t0).value, F(t1).value)
    bid = unreal.MovieSceneSequenceExtensions.get_portable_binding_id(seq, seq, b) if hasattr(unreal.MovieSceneSequenceExtensions, "get_portable_binding_id") else seq.get_binding_id(b)
    sec.set_camera_binding_id(bid)
    return b


def kx(t):
    return X0K + V * min(t, T_STOP_K)


# 1) 後ろから。カエデが手前（左）、鈴音が右
camera("Cam1_Walk", 0.0, 7.0, [(0.0, (kx(0) - 250, -105, gK + 150), (kx(0) + 650, 15, gK + 140)),
                              (7.0, (kx(7) - 235, -95, gK + 152), (kx(7) + 650, 20, gK + 142))], 30.0, 4.0, 270.0)
# 2) 鈴音の手のアップ（右手の外側から）
H = HAND_R
camera("Cam2_Hand", 7.0, 11.0, [(7.0, (H.x - 60 - V * 2.6, H.y + 95, H.z + 12), (H.x - V * 2.6, H.y, H.z)),
                               (9.6, (H.x - 45, H.y + 88, H.z + 10), (H.x, H.y, H.z)),
                               (11.0, (H.x - 38, H.y + 78, H.z + 8), (H.x, H.y, H.z))], 70.0, 2.0, 95.0)
# 3) カエデの右肩越しに、振り返る鈴音
bk = (-fk[0], -fk[1])
rk = (-fk[1], fk[0])
c3a = (xK + bk[0] * 75 + rk[0] * 32, YK + bk[1] * 75 + rk[1] * 32, gK + 158)
c3b = (xK + bk[0] * 55 + rk[0] * 30, YK + bk[1] * 55 + rk[1] * 30, gK + 156)
camera("Cam3_Turn", 11.0, 14.5, [(11.0, c3a, (xR, YR, gR + 140)), (14.5, c3b, (xR, YR, gR + 142))], 50.0, 2.8, 290.0)
# 4) 横から、手を伸ばす
mid = ((xK2 + xR) / 2, (yK2 + YR) / 2)
camera("Cam4_Reach", 14.5, 17.5, [(14.5, (mid[0] + rk[0] * 340, mid[1] + rk[1] * 340, gK + 125), (mid[0], mid[1], gK + 115)),
                                (17.5, (mid[0] + rk[0] * 310, mid[1] + rk[1] * 310, gK + 120), (mid[0], mid[1], gK + 118))], 40.0, 3.2, 330.0)
# 5) 低く後ろから。散る光を見上げ、転ぶカエデ
camera("Cam5_Fall", 17.5, 24.4, [(17.5, (xK2 + bk[0] * 300 - rk[0] * 90, yK2 + bk[1] * 300 - rk[1] * 90, gK + 55), (xR, YR, gR + 150)),
                               (21.0, (xK2 + bk[0] * 330 - rk[0] * 95, yK2 + bk[1] * 330 - rk[1] * 95, gK + 60), (xR, YR, gR + 330)),
                               (24.4, (xK2 + bk[0] * 350 - rk[0] * 100, yK2 + bk[1] * 350 - rk[1] * 100, gK + 62), (xR, YR, gR + 420))], 28.0, 5.6, 340.0)
# 6a) 床の手とカケラ
HK = HAND_K_HALL
camera("Cam6a_Hand", 24.4, 29.6, [(24.4, (HK.x - 55, HK.y + 70, HK.z + 38), (HK.x, HK.y, HK.z + 3)),
                                (29.6, (HK.x - 45, HK.y + 60, HK.z + 32), (HK.x, HK.y, HK.z + 3))], 60.0, 2.0, 95.0)
# 6b) カエデの後ろの低い所から、目の前の仮面の番人を見上げる
camera("Cam6b_Guardian", 29.6, 33.6, [(29.6, (-1600, 85, HALL_Z + 55), (-560, 0, HALL_Z + 150)),
                                    (33.6, (-1560, 80, HALL_Z + 60), (-560, 0, HALL_Z + 158))], 32.0, 4.0, 1000.0)
# 6c) 仮面へ寄る
camera("Cam6c_Mask", 33.6, END_T, [(33.6, (-1010, 45, HALL_Z + 150), (-564, 0, HALL_Z + 150)),
                                 (END_T, (-850, 18, HALL_Z + 154), (-564, 0, HALL_Z + 153))], 70.0, 2.8, 380.0)

eal.save_asset(P + "/" + NAME, False)
out.append("ok %s bindings %d" % (seq.get_path_name(), len(seq.get_bindings())))
open(unreal.Paths.project_saved_dir() + "build_e02_sequence.txt", "w", encoding="utf-8").write("\n".join(str(x) for x in out))

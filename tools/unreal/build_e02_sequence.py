# E02「リンが消える」の Level Sequence（docs/イベントムービー.md の絵コンテ、2026-12-03 決定）
#   /Game/ShardsOfTime/Cinematics/LS_RinVanish（60fps、37.5 秒）。文字なし。セリフは鈴音「カエデ！」だけ（絵コンテ）
#   2026-12-05 直し: プレビューの問題（オープニングが重なる、手が届くタイミング、転ぶ向き、部屋の白い霧）と、MPC のキーの時刻
#   2026-12-05 再直し（楓さんがコマ送りで見た 5 点）: 街を明るく（露出 +1.35 段と人物だけのライト）、手は光らずに透ける、
#     手を伸ばす所と転ぶ所は右から全身を撮る、倒れた形が読めるように上から、最後の白へのフェードをやめる。
#     あわせて、歩きの再生の速さを足の裏が滑らない値に、踏み出しは突きの動きをやめて手をリンへまっすぐ伸ばす形に
#   1) 0〜7.9 秒     カエデが手前。リンと時計台へ歩く（後ろから）。カエデが先に止まり、リンは一歩先で止まる
#   2) 7.9〜11.3 秒  リンの手のアップ（右前の低い所から、手の向こうに通り。右腕を少し外へ開いた待機 AS_Suzune_E02_Idle）。
#                    手全体が少しずつ透けて、手の向こうの通りが見える（M_CharVanish: MPC_Cinematic.VanishSpread、Soft 30）。
#                    5時59分で世界が少し暗く、街の音が引く
#   3) 11.3〜14.5 秒 カエデの右肩越し。リンが振り返って「カエデ！」
#   4) 14.5〜16.2 秒 カエデの右から、引いた絵。カエデが踏み出して開いた右手を伸ばす（AS_Kaede_E02_Reach）。手がリンに届く瞬間にリンが光の欠片になって散る
#   5) 16.2〜23.6 秒 同じ右の少し高い所から。手がすり抜け、カエデは前へよろけて（AS_Kaede_E02_Stumble）うつぶせに倒れる（AS_Kaede_E02_Prone）。
#                    光は上へ。消えてから 6 秒ほどで細い雨。暗転
#   6) 23.6〜37.5 秒 未来の塔の中・時報機の間。床の手にカケラ（一度だけ鳴る）。両手をついて起き上がる（AS_Kaede_E02_PushUp）。
#                    目の前に仮面の番人（BP_GuardianCinematic。素顔は見せない）。最後まで部屋と番人を見せる（白へのフェードはしない）
#   天気と光は心情の表（E02）どおり、さりげなく。雷なし。高さフォグは時報機の間（地下 200m）で真っ白になるので、部屋の間は隠す
#   動きの元（tools/unreal/build_e02_poses.py）は根を動かさないので、前へ進む量は元のアニメの根の位置を読んでアクタを動かす
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/build_e02_sequence.py
import math

import unreal

eal = unreal.EditorAssetLibrary
APE = unreal.AnimPoseExtensions
P = "/Game/ShardsOfTime/Cinematics"
NAME = "LS_RinVanish"
FPS = 60
TICK = 60000
END_T = 37.5
out = []


def F(t):
    """表示のコマ（60fps）。セクションの範囲やチャンネルのキーはこちら"""
    return unreal.FrameNumber(int(round(t * FPS)))


def TK(t):
    """ティック（60000）。MPC のキー（add_scalar_parameter_key）と、アニメの開始のずれはこちら"""
    return unreal.FrameNumber(int(round(t * TICK)))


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
seq.set_tick_resolution(unreal.FrameRate(TICK, 1))
seq.set_playback_start(0)
seq.set_playback_end(F(END_T).value)

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
level_actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()


def ground(x, y, top=3000.0):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, top), unreal.Vector(x, y, top - 6000), unreal.TraceTypeQuery.ECC_VISIBILITY, False, [], unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple()[4].z if hit else 0.0


def ddir(deg):
    return (math.cos(math.radians(deg)), math.sin(math.radians(deg)))


def mesh_to_world(base, face, mx, my):
    """顔の向き face（度）のアクタで、メッシュの (mx, my)（+Y が前、-X が右）を世界の XY へ"""
    f, r = ddir(face), ddir(face - 90.0)
    return (base[0] + f[0] * my + r[0] * mx, base[1] + f[1] * my + r[1] * mx)


# ---------------------------------------------------------------- 動き
A = "/Game/ShardsOfTime/Characters/"
CIN = A + "Kaede2/Cinematic/"
WALK_K = unreal.load_asset(A + "Kaede2/Retarget/Anims/RTG_MF_Unarmed_Walk_Fwd")
IDLE_K = unreal.load_asset(A + "Kaede2/Retarget/Anims/RTG_MM_Idle")
STUMBLE_SRC = unreal.load_asset(A + "Kaede2/Retarget/Anims/RTG_MM_Death_Back_01")
REACH_K = unreal.load_asset(CIN + "AS_Kaede_E02_Reach")
STUMBLE_K = unreal.load_asset(CIN + "AS_Kaede_E02_Stumble")
PRONE_K = unreal.load_asset(CIN + "AS_Kaede_E02_Prone")
PUSHUP_K = unreal.load_asset(CIN + "AS_Kaede_E02_PushUp")
WALK_R = unreal.load_asset(A + "NPC/Retarget/MF_Unarmed_Walk_Fwd_Suzune")
IDLE_R = unreal.load_asset(A + "NPC/Retarget/MM_Idle_Suzune")
# 止まってからのリンの待機（build_e02_poses.py の 5。手のアップの間だけ右腕を少し外へ開く）。R_STOP1 - 0.5 秒から 1 倍で流す
IDLE_R_E02 = unreal.load_asset(A + "NPC/Cinematic/AS_Suzune_E02_Idle")


def bone_cs(anim, t, bone):
    pose = APE.get_anim_pose_at_time(anim, min(t, anim.get_play_length() - 0.001), unreal.AnimPoseEvaluationOptions())
    return APE.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD).translation


def root_y(anim, t):
    return bone_cs(anim, t, "root").y


V = 150.0                       # 二人の歩く速さ（cm/s）
# 歩きのアニメの元の速さ（床についた足の裏が止まって見える速さ）。PIE で足の位置を 0.1 秒ごとに測った（2026-12-05）。
#   前の 92 / 145 では、床についた足が後ろへ 0.8〜2.4m/s 滑っていた（明るくすると目立つ）
WALK_NAT_K, WALK_NAT_R = 270.0, 241.0
K_RATE, R_RATE = V / WALK_NAT_K, V / WALK_NAT_R
K_STOP0, K_STOP1 = 6.3, 6.9     # カエデが歩みをゆるめて止まる
R_STOP0, R_STOP1 = 7.0, 7.6     # リンは一歩先で止まる
XK_STOP, YK = -2125.0, -40.0    # カエデ（左、手前）の止まる所
XR_STOP, YR = -1987.5, 45.0     # リン（右、半歩前）の止まる所
X0K = XK_STOP - V * (K_STOP0 + (K_STOP1 - K_STOP0) / 2)
X0R = XR_STOP - V * (R_STOP0 + (R_STOP1 - R_STOP0) / 2)


def walk_x(x0, t, s0, s1):
    """s0 まで等速、s1 で止まる（等しく減速）"""
    if t <= s0:
        return x0 + V * t
    u = min(t, s1) - s0
    d = s1 - s0
    return x0 + V * s0 + V * (u - u * u / (2 * d))


xK = walk_x(X0K, 99, K_STOP0, K_STOP1)
xR = walk_x(X0R, 99, R_STOP0, R_STOP1)
gK, gR = ground(xK, YK), ground(xR, YR)
face_k = math.degrees(math.atan2(YR - YK, xR - xK))      # カエデ → リン
face_r = math.degrees(math.atan2(YK - YR, xK - xR))      # リン → カエデ（-150 度くらい。左回りで振り返る）
D = math.hypot(xR - xK, YR - YK)
out.append("stop K (%.0f,%.0f,%.0f) R (%.0f,%.0f,%.0f) D %.0f face_k %.1f face_r %.1f" % (xK, YK, gK, xR, YR, gR, D, face_k, face_r))

# 踏み出し（AS_Kaede_E02_Reach、build_e02_poses.py）: その場の動きなので、アクタを REACH_V で進める（build_e02_poses.py と同じ値）
#   手（その場の hand_r）＋アクタの進みが、リンの胸の前（D - 18cm）へ届く時刻を探す
REACH_V, REACH_ACC = 150.0, 0.2


def reach_s(a):
    if a < REACH_ACC:
        return REACH_V * a * a / (2 * REACH_ACC)
    return REACH_V * (a - REACH_ACC / 2)


REACH_T0 = 14.75
a_contact = 0.0
while a_contact < REACH_K.get_play_length() - 0.2 and reach_s(a_contact) + bone_cs(REACH_K, a_contact, "hand_r").y < D - 18.0:
    a_contact += 1.0 / 60
T_CONTACT = REACH_T0 + a_contact
A_TO_STUMBLE = min(a_contact + 0.12, REACH_K.get_play_length() - 0.05)   # 届いてすぐ、よろけへ
T_STUMBLE = REACH_T0 + A_TO_STUMBLE
REACH_END = T_STUMBLE + 0.25
STUMBLE_LEN = STUMBLE_SRC.get_play_length()
T_PRONE = T_STUMBLE + 0.72                                  # よろけの途中から、うつぶせへ（0.38 秒で倒れる）
STUMBLE_END = T_STUMBLE + min(STUMBLE_LEN, 1.1)
base_reach = (xK, YK)
base_stumble = mesh_to_world(base_reach, face_k, 0.0, reach_s(A_TO_STUMBLE))
out.append("contact a %.2f t %.2f stumble %.2f prone %.2f" % (a_contact, T_CONTACT, T_STUMBLE, T_PRONE))


def kaede_xy(t):
    """カエデのアクタの位置（歩き → 止まる → 踏み出し → よろけ → 倒れる）"""
    if t < REACH_T0:
        return (walk_x(X0K, t, K_STOP0, K_STOP1), YK)
    if t < T_STUMBLE:
        return mesh_to_world(base_reach, face_k, 0.0, reach_s(t - REACH_T0))
    s = t - T_STUMBLE
    if s <= STUMBLE_LEN:
        return mesh_to_world(base_stumble, face_k, 0.0, root_y(STUMBLE_SRC, s))
    end = root_y(STUMBLE_SRC, STUMBLE_LEN)
    extra = 28.0 * (1.0 - math.exp(-(s - STUMBLE_LEN) * 6.0))    # 倒れる勢いで少しだけ前へ
    return mesh_to_world(base_stumble, face_k, 0.0, end + extra)


# ---------------------------------------------------------------- 道具
def look(frm, to):
    ddx, ddy, ddz = to[0] - frm[0], to[1] - frm[1], to[2] - frm[2]
    return math.degrees(math.atan2(ddz, math.hypot(ddx, ddy))), math.degrees(math.atan2(ddy, ddx))


def spawn(cls, label):
    b = seq.add_spawnable_from_class(cls)
    b.set_display_name(label)
    return b


def spawn_range(b, t0, t1):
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


def xform(b, keys, t0=0.0, t1=END_T, interp="cubic", scale=None):
    """keys: [(t, (x,y,z), (pitch, yaw, roll))]。scale を渡すと、大きさも一定でキーを打つ"""
    tr = b.add_track(unreal.MovieScene3DTransformTrack)
    sec = tr.add_section()
    sec.set_range(F(t0).value, F(t1).value)
    ch = sec.get_all_channels()
    prev_yaw = None
    for t, pos, rot in keys:
        yaw = rot[1]
        if prev_yaw is not None:          # 向きの値は連続にする（-179 → 179 で一回りしない）
            while yaw - prev_yaw > 180:
                yaw -= 360
            while yaw - prev_yaw < -180:
                yaw += 360
        prev_yaw = yaw
        vals = (pos[0], pos[1], pos[2], rot[2], rot[0], yaw)
        for c, v in zip(ch[:6], vals):
            k = c.add_key(unreal.FrameNumber(int(round(t * FPS))), v, 0.0)
            try:
                k.set_interpolation_mode(unreal.RichCurveInterpMode.RCIM_CUBIC if interp == "cubic" else unreal.RichCurveInterpMode.RCIM_LINEAR)
                if interp == "cubic":
                    k.set_tangent_mode(unreal.RichCurveTangentMode.RCTM_AUTO)
            except Exception:
                pass
    if scale is not None:
        for c in ch[6:9]:
            c.add_key(unreal.FrameNumber(int(round(keys[0][0] * FPS))), scale, 0.0)
    return sec


def set_ease(sec, ease_in=0.0, ease_out=0.0):
    """手動の ease in / out（ティック）。構造体の項目は Python から見えないので、文字列で書き換える"""
    if ease_in <= 0 and ease_out <= 0:
        return
    e = sec.get_editor_property("easing")
    txt = e.export_text()
    import re
    if ease_in > 0:
        txt = re.sub(r"bManualEaseIn=\w+", "bManualEaseIn=True", txt)
        txt = re.sub(r"ManualEaseInDuration=-?\d+", "ManualEaseInDuration=%d" % int(round(ease_in * TICK)), txt)
    if ease_out > 0:
        txt = re.sub(r"bManualEaseOut=\w+", "bManualEaseOut=True", txt)
        txt = re.sub(r"ManualEaseOutDuration=-?\d+", "ManualEaseOutDuration=%d" % int(round(ease_out * TICK)), txt)
    e.import_text(txt)
    sec.set_editor_property("easing", e)


def anim(b, seqasset, t0, t1, rate=1.0, start=0.0, row=0, ease_in=0.0, ease_out=0.0):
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
    pr.set_editor_property("start_frame_offset", TK(start))
    sec.set_editor_property("params", pr)
    set_ease(sec, ease_in, ease_out)
    return sec


def float_prop(b, prop, keys):
    tr = b.add_track(unreal.MovieSceneFloatTrack)
    tr.set_property_name_and_path(prop, prop)
    sec = tr.add_section()
    sec.set_range(0, F(END_T).value)
    ch = sec.get_all_channels()[0]
    for t, v in keys:
        ch.add_key(F(t), v)
    return tr


def hidden(b, keys):
    """アクタの bHiddenInGame を keys [(t, bool)] で（ポゼッサブルの見え隠れ）"""
    tr = b.add_track(unreal.MovieSceneVisibilityTrack)
    tr.set_property_name_and_path("bHiddenInGame", "bHiddenInGame")
    sec = tr.add_section()
    sec.set_range(0, F(END_T).value)
    ch = sec.get_all_channels()[0]
    for t, v in keys:
        ch.add_key(F(t), v)


def binding_id(b):
    return unreal.MovieSceneSequenceExtensions.get_portable_binding_id(seq, seq, b) if hasattr(unreal.MovieSceneSequenceExtensions, "get_portable_binding_id") else seq.get_binding_id(b)


def attach(b, parent_binding, socket, t0, t1):
    tr = b.add_track(unreal.MovieScene3DAttachTrack)
    sec = tr.add_section()
    sec.set_range(F(t0).value, F(t1).value)
    sec.set_constraint_binding_id(binding_id(parent_binding))
    sec.set_editor_property("attach_socket_name", socket)
    return sec


def skel(label, mesh, t0, t1, material=None):
    b = spawn(unreal.SkeletalMeshActor, label)
    t = b.get_object_template()
    t.skeletal_mesh_component.set_skeletal_mesh_asset(unreal.load_asset(mesh))
    t.skeletal_mesh_component.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    if material:
        t.skeletal_mesh_component.set_material(0, unreal.load_asset(material))
    spawn_range(b, t0, t1)
    return b


def char_lit(b):
    """人物のメッシュを、ライトのチャンネル 0（街）と 1（人物だけのライト）の両方で照らされるようにする"""
    c = b.get_object_template().skeletal_mesh_component
    lc = c.get_editor_property("lighting_channels")
    lc.set_editor_property("channel0", True)
    lc.set_editor_property("channel1", True)
    c.set_editor_property("lighting_channels", lc)


def char_light(label, t0, t1, keys, color, cd, radius=700.0, src=45.0, chars_only=True):
    """人物だけを照らす点光源（チャンネル 1。道や壁は照らさないので、明るい輪が出ない）。keys: [(t, (x,y,z))]。明るさはカンデラ"""
    b = spawn(unreal.PointLight, label)
    lc = b.get_object_template().get_editor_property("point_light_component")
    lc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    lc.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    lc.set_editor_property("intensity", cd)
    lc.set_editor_property("light_color", unreal.Color(r=int(color[0] * 255), g=int(color[1] * 255), b=int(color[2] * 255), a=255))
    lc.set_editor_property("attenuation_radius", radius)
    lc.set_editor_property("source_radius", src)
    lc.set_editor_property("soft_source_radius", src)
    lc.set_editor_property("cast_shadows", False)
    lc.set_editor_property("use_inverse_squared_falloff", True)
    ch = lc.get_editor_property("lighting_channels")
    ch.set_editor_property("channel0", not chars_only)
    ch.set_editor_property("channel1", True)
    lc.set_editor_property("lighting_channels", ch)
    spawn_range(b, t0, t1)
    xform(b, [(t, p, (0, 0, 0)) for t, p in keys], t0, t1, interp="linear")
    return b


def cine_light(label, color, radius, scale, t0, t1):
    b = spawn(unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_CineLight.BP_CineLight_C"), label)
    tl = b.get_object_template()
    tl.set_editor_property("Scale", scale)
    tl.set_editor_property("Color", color)
    tl.set_editor_property("Radius", radius)
    spawn_range(b, t0, t1)
    return b


# ---------------------------------------------------------------- カエデ（街）
T_STREET_END = 23.65
kaede = skel("Kaede", A + "Kaede2/SK_Kaede", 0.0, T_STREET_END)
char_lit(kaede)
keys = []
t = 0.0
while t <= T_STREET_END + 1e-6:
    x, y = kaede_xy(t)
    if t < 13.4:
        yaw = 0.0
    elif t < 14.2:
        u = (t - 13.4) / 0.8
        yaw = face_k * (u * u * (3 - 2 * u))
    else:
        yaw = face_k
    keys.append((t, (x, y, ground(x, y)), (0.0, yaw - 90.0, 0.0)))
    t += 1.0 / 30 if 14.6 < t < 17.6 else 0.25
xform(kaede, keys, interp="linear")
anim(kaede, WALK_K, 0.0, K_STOP1 + 0.05, rate=K_RATE, ease_out=0.55)
anim(kaede, IDLE_K, K_STOP1 - 0.5, REACH_T0 + 0.18, row=1, ease_in=0.55, ease_out=0.18)
anim(kaede, REACH_K, REACH_T0, REACH_END, rate=1.0, row=0, ease_in=0.18, ease_out=0.25)
anim(kaede, STUMBLE_K, T_STUMBLE, STUMBLE_END, row=1, ease_in=0.25, ease_out=STUMBLE_END - T_PRONE)
anim(kaede, PRONE_K, T_PRONE, T_STREET_END, rate=0.01, row=2, ease_in=STUMBLE_END - T_PRONE)

# ---------------------------------------------------------------- リン
rin = skel("Suzune", A + "NPC/SK_Suzune", 0.0, T_CONTACT, material="/Game/ShardsOfTime/Materials/Cinematic/MI_SK_Suzune_Vanish")
char_lit(rin)
# 透けていく見た目（2026-12-05 直し）: 前は透けた所と境目が強く光り、手が真っ白な光の模様に見えた。
#   いまは光をごく弱くして、透けた所から後ろ（街）が見えるようにする。境目だけ、あたたかい色でうっすら
mel = unreal.MaterialEditingLibrary
VMI = "/Game/ShardsOfTime/Materials/Cinematic/MI_SK_Suzune_Vanish"
vmi = unreal.load_asset(VMI)
# 2026-12-05 再直し: Soft 12 → 30。境目が手を食べていくように見えて、1 秒たらずで消えていた。広いほど、手全体が少しずつ透ける
for nm, v in (("MaxTrans", 0.9), ("Soft", 30.0), ("NoiseAmp", 5.0), ("EdgeWidth", 2.5)):
    mel.set_material_instance_scalar_parameter_value(vmi, nm, v)
mel.set_material_instance_vector_parameter_value(vmi, "GlowColor", unreal.LinearColor(0.006, 0.0047, 0.0027, 1.0))
mel.update_material_instance(vmi)
out.append("vanish MI saved %s" % eal.save_asset(VMI, False))
R_TURN0, R_TURN1 = 11.6, 12.5
keys = []
t = 0.0
while t <= T_CONTACT + 1e-6:
    x = walk_x(X0R, t, R_STOP0, R_STOP1)
    if t < R_TURN0:
        face = 0.0
    elif t < R_TURN1:
        u = (t - R_TURN0) / (R_TURN1 - R_TURN0)
        face = face_r * (u * u * (3 - 2 * u))       # 0 → -150（左回り）
    else:
        face = face_r
    keys.append((t, (x, YR, ground(x, YR)), (0.0, face - 90.0, 0.0)))
    t += 0.1 if R_TURN0 - 0.2 < t < R_TURN1 + 0.2 else 0.25
xform(rin, keys, interp="linear")
anim(rin, WALK_R, 0.0, R_STOP1 + 0.05, rate=R_RATE, ease_out=0.55)
anim(rin, IDLE_R_E02, R_STOP1 - 0.5, T_CONTACT, rate=1.0, row=1, ease_in=0.55)

# ---------------------------------------------------------------- リンの光、散る光、雨
rl = cine_light("RinLight", unreal.LinearColor(1.0, 0.77, 0.47, 1.0), 480.0, 28.0, 7.9, T_CONTACT + 3.0)   # 露出を上げたぶん弱く（70 → 28）
xform(rl, [(7.9, (xR, YR + 12, gR + 105), (0, 0, 0))])
float_prop(rl, "Glow", [(7.9, 0.0), (9.0, 0.12), (11.3, 0.35), (14.5, 0.9), (T_CONTACT - 0.1, 1.5), (T_CONTACT, 4.5), (T_CONTACT + 1.3, 0.4), (T_CONTACT + 3.0, 0.0)])

# 散る光: レベル（L_TowerStreet）に置いた NiagaraActor「E02_LightShards」（自動では始まらない）を、シーケンスのライフサイクルで始める
#   シーケンスで生む（スポーン）と、生まれた最初のコマでは元の形（SM_Char_Suzune）の表面がまだ取れず、粒が 1 点に重なった。
#   レベルに置いておけば準備が済んでいる。年齢はシーケンスの時刻に合わせる（DESIRED_AGE。止めても、飛ばしても、MRQ でも同じ絵）
#   元の形（User.SourceMesh）は、既定の形を SM_Char_Suzune にした写し NS_PolyDecompose_Rin で渡す（表面にいるうちから光る。setup_rin_shards.py）
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
fxa = next((a_ for a_ in level_actors if a_.get_actor_label() == "E02_LightShards"), None)
if fxa is None:
    fxa = eas.spawn_actor_from_class(unreal.NiagaraActor, unreal.Vector(xR, YR, gR), unreal.Rotator(0.0, face_r - 90.0, 0.0))
    fxa.set_actor_label("E02_LightShards")
fxa.set_actor_location_and_rotation(unreal.Vector(xR, YR, gR), unreal.Rotator(0.0, face_r - 90.0, 0.0), False, False)
nc = fxa.niagara_component
nc.set_asset(unreal.load_asset("/Game/ShardsOfTime/FX/NS_PolyDecompose_Rin"))
nc.set_auto_activate(False)
# 鈴音の光の色（あたたかい白と琥珀）。ゆっくり、上へほどけていく（雷や爆発に見えないように、速さと広がりは控えめ）
nc.set_variable_int("Count", 1100)
nc.set_variable_float("Duration", 3.2)
nc.set_variable_float("Spread", 140.0)
nc.set_variable_float("Lift", 320.0)
nc.set_variable_float("ShardSize", 5.0)
nc.set_variable_linear_color("BaseColor", unreal.LinearColor(0.85, 0.72, 0.6, 1.0))
nc.set_variable_linear_color("GlowColor", unreal.LinearColor(2.4, 1.6, 0.7, 1.0))
fxc = seq.add_possessable(nc)
out.append("shards binding %s parent %s" % (fxc.get_display_name(), fxc.get_parent().get_display_name() if fxc.get_parent() else None))
ns_tr = fxc.add_track(unreal.MovieSceneNiagaraSystemTrack)
ns_sec = ns_tr.add_section()
ns_sec.set_range(F(T_CONTACT).value, F(T_STREET_END).value)
ns_sec.set_section_start_behavior(unreal.NiagaraSystemSpawnSectionStartBehavior.ACTIVATE)
ns_sec.set_section_evaluate_behavior(unreal.NiagaraSystemSpawnSectionEvaluateBehavior.ACTIVATE_IF_INACTIVE)
ns_sec.set_section_end_behavior(unreal.NiagaraSystemSpawnSectionEndBehavior.SET_SYSTEM_INACTIVE)
ns_sec.set_age_update_mode(unreal.NiagaraAgeUpdateMode.DESIRED_AGE)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()

T_RAIN = T_CONTACT + 6.0
for i, (t0, rate) in enumerate(((T_RAIN, 260.0), (T_RAIN + 1.0, 420.0))):
    rn = spawn(unreal.NiagaraActor, "Rain%d" % i)
    rc = rn.get_object_template().niagara_component
    rc.set_asset(unreal.load_asset("/Game/ShardsOfTime/FX/NS_Weather"))
    rc.set_variable_float("Rate", rate)
    rc.set_variable_float("Frozen", 0.0)
    rc.set_variable_float("DropWidth", 0.8)
    rc.set_variable_vec3("Box", unreal.Vector(2600, 2600, 1300))
    rc.set_variable_linear_color("DropColor", unreal.LinearColor(0.62, 0.68, 0.75, 0.3))
    spawn_range(rn, t0, T_STREET_END)
    xform(rn, [(t0, (xR, YR, gR + 600), (0, 0, 0))])

# 街の明け方の、わずかな補い光（夜明け前の空の色。逆光で人物がつぶれないように）
fill = cine_light("SkyFill", unreal.LinearColor(0.55, 0.65, 1.0, 1.0), 900.0, 9.0, 0.0, T_STREET_END)   # 露出を上げたぶん弱く（22 → 9）
xform(fill, [(0.0, (xK - 420, -60, gK + 260), (0, 0, 0)), (7.0, (xK - 260, -40, gK + 260), (0, 0, 0)), (T_STREET_END, (xK - 80, -40, gK + 260), (0, 0, 0))])
float_prop(fill, "Glow", [(0.0, 1.0), (T_STREET_END, 1.0)])

# ---------------------------------------------------------------- 時報機の間のカエデとカケラ
HALL_Z = ground(-1000, 30, top=-19000)
KH = (-1010.0, 30.0, HALL_Z)                    # うつぶせのカエデの根（頭は +X、番人の方）
GUARD = (-560.0, 0.0, HALL_Z)
out.append("hall floor %.1f" % HALL_Z)
kh = skel("KaedeHall", A + "Kaede2/SK_Kaede", T_STREET_END, END_T)
xform(kh, [(T_STREET_END, KH, (0, -90, 0))])
T_UP0, T_UP1 = 30.0, 31.9
T_CHIME = 27.2
# AS_Kaede_E02_Prone は 5.0 秒から右手を握る（build_e02_poses.py の GRIP_T）。カケラが鳴って温かくなったあと（T_CHIME + 0.35）に握るように、始めをずらす
PRONE_GRIP_T = 5.0
anim(kh, PRONE_K, T_STREET_END, T_UP1, rate=1.0, start=PRONE_GRIP_T - (T_CHIME + 0.35 - T_STREET_END), row=0, ease_out=T_UP1 - T_UP0)
anim(kh, PUSHUP_K, T_UP0, END_T, rate=0.01, row=1, ease_in=T_UP1 - T_UP0)

kak = spawn(unreal.StaticMeshActor, "Kakera")
tkk = kak.get_object_template()
tkk.static_mesh_component.set_static_mesh(unreal.load_asset("/Game/ShardsOfTime/Meshes/Props/SM_Kakera"))
tkk.static_mesh_component.set_collision_profile_name("NoCollision")
tkk.static_mesh_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
spawn_range(kak, T_STREET_END, END_T)
attach(kak, kh, "hand_r", T_STREET_END, END_T)
# 右の手のひらに、指の向きに沿わせて置く（hand_r の空間。build_e02_poses.py が書き出す KAKERA_OFF / KAKERA_ROT）。手に収まるように 0.5 倍
KAKERA_OFF, KAKERA_ROT = (-1.23, -2.03, 1.71), (51.8, 158.0, 72.1)
xform(kak, [(T_STREET_END, KAKERA_OFF, KAKERA_ROT), (END_T, KAKERA_OFF, KAKERA_ROT)], scale=0.5)
kl = cine_light("KakeraLight", unreal.LinearColor(1.0, 0.8, 0.52, 1.0), 240.0, 26.0, T_STREET_END, END_T)
attach(kl, kak, "", T_STREET_END, END_T)
# 光は手のひらの少し上（カケラの +X が手のひらの向き。0.5 倍なので実際は半分）
xform(kl, [(T_STREET_END, (7.0, 0.0, 3.0), (0, 0, 0)), (END_T, (7.0, 0.0, 3.0), (0, 0, 0))])
float_prop(kl, "Glow", [(T_STREET_END, 0.3), (T_CHIME, 0.3), (T_CHIME + 0.25, 3.0), (T_CHIME + 1.4, 0.8), (END_T, 0.8)])

# 仮面の番人（ムービー用。AI なし）。レベルの番人（Boss_Guardian_Future）はシーケンスの間だけ隠す
gc = spawn(unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_GuardianCinematic.BP_GuardianCinematic_C"), "Guardian")
spawn_range(gc, T_STREET_END, END_T)
xform(gc, [(T_STREET_END, GUARD, (0, 180, 0))])
for a in level_actors:
    if a.get_actor_label() == "Boss_Guardian_Future":
        hidden(seq.add_possessable(a), [(0.0, True)])
# 仮面に、正面から冷たい弱い光（文字盤の刻みが見えるように）
ml = cine_light("MaskLight", unreal.LinearColor(0.75, 0.85, 1.0, 1.0), 320.0, 16.0, T_STREET_END, END_T)
xform(ml, [(T_STREET_END, (GUARD[0] - 150, GUARD[1] + 25, HALL_Z + 185), (0, 0, 0))])
float_prop(ml, "Glow", [(T_STREET_END, 0.0), (29.4, 0.0), (31.5, 1.0), (END_T, 1.0)])

# 時報機の間の、カエデへのやわらかい主光（右前の上から。逆光で黒い塊にならないように）
hk = cine_light("HallKey", unreal.LinearColor(1.0, 0.93, 0.85, 1.0), 380.0, 12.0, T_STREET_END, END_T)
xform(hk, [(T_STREET_END, (KH[0] + 110, KH[1] + 130, HALL_Z + 120), (0, 0, 0))])
float_prop(hk, "Glow", [(T_STREET_END, 1.0), (END_T, 1.0)])

# 高さフォグ: 時報機の間（地下 200m）では濃くなりすぎて部屋が白くなるので、部屋の間は隠す
for a in level_actors:
    if isinstance(a, unreal.ExponentialHeightFog):
        hidden(seq.add_possessable(a), [(0.0, False), (T_STREET_END, True)])


# ---------------------------------------------------------------- ポストプロセス（街の明け方 / 5時59分で少し暗く / 消えたあと寒色 / 時報機の間）
def ppv(label, prio, bias, temp, sat, weights):
    b = spawn(unreal.PostProcessVolume, label)
    t = b.get_object_template()
    t.set_editor_property("unbound", True)
    t.set_editor_property("priority", prio)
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


# 街の露出（2026-12-05 直し）: 前は 0.55 / 0.3 / 0.35 で、人物がほぼ黒い影だった。+1.35 段上げる（5時59分の -0.25 段、消えたあとの -0.15 段はそのまま）
ppv("PP_Street", 5.0, 1.9, 6300.0, 1.0, [(0.0, 1.0), (T_STREET_END - 0.01, 1.0), (T_STREET_END, 0.0)])
ppv("PP_559", 10.0, 1.65, 6500.0, 1.0, [(0.0, 0.0), (7.9, 0.0), (9.2, 1.0), (T_CONTACT, 1.0), (T_CONTACT + 2.5, 0.0)])
ppv("PP_After", 11.0, 1.75, 7300.0, 0.92, [(0.0, 0.0), (T_CONTACT + 0.5, 0.0), (T_CONTACT + 3.5, 1.0), (T_STREET_END - 0.01, 1.0), (T_STREET_END, 0.0)])
ppv("PP_Hall", 12.0, 0.35, 7600.0, 0.9, [(0.0, 0.0), (T_STREET_END - 0.01, 0.0), (T_STREET_END, 1.0), (END_T, 1.0)])


# ---------------------------------------------------------------- MPC（透ける・濡れる）。add_scalar_parameter_key の時刻はティック（60000）
def mpc_track(path, keys_by_name):
    tr = seq.add_track(unreal.MovieSceneMaterialParameterCollectionTrack)
    tr.set_editor_property("mpc", unreal.load_asset(path))
    sec = tr.add_section()
    sec.set_range(0, F(END_T).value)
    for nm, keys in keys_by_name.items():
        for t, v in keys:
            sec.add_scalar_parameter_key(nm, TK(t), v)


def vs_keys(pts, step=0.25):
    """折れ線 pts を step 秒ごとのキーに"""
    res = []
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        n = max(1, int(round((t1 - t0) / step)))
        res += [(t0 + (t1 - t0) * i / n, v0 + (v1 - v0) * i / n) for i in range(n)]
    return res + [pts[-1]]


mpc_track("/Game/ShardsOfTime/Materials/Cinematic/MPC_Cinematic", {
    # -8 から始める（模様のゆらぎ NoiseAmp は 5cm なので、これより下なら少しも透けない）。手のアップの間（8.8〜11.3 秒）に、手全体が少しずつ透ける
    #   手のひらの透け具合（Soft 30）: 9.6 秒でうっすら、10.4 秒で 7 割、10.9 秒で 9 割（指先は半分）。「カエデ！」（12.6 秒）で手は消えて腕へ。
    #   （1 回目の再直しでは 10.4 秒で半分の値にしたが、書き出すと 11 秒すぎまでほとんど透けて見えなかった）
    #   届く瞬間も頭と体の半分は残す（130 まで上げると、手が届く前にリンが見えなくなり、何もない所へ手を伸ばして見えた）
    #   キーの間は 3 次の補間なので、折れ線を 0.25 秒ごとのキーにする（前は 8.8〜10.3 秒がほとんど動かず、10.3〜10.9 秒で一気に消えた）
    "VanishSpread": [(0.0, -8.0)] + vs_keys([(8.8, -8.0), (9.9, 12.0), (10.6, 24.0), (11.3, 30.0), (12.6, 40.0), (14.5, 62.0), (T_CONTACT, 90.0)]) + [(T_CONTACT + 0.5, -25.0)],
    # 体全体のうっすらした光は、ごく弱く（強いと石膏の像のように白く見えた）
    "VanishGlow": [(0.0, 0.0), (8.3, 0.0), (11.3, 0.02), (14.5, 0.06), (T_CONTACT, 0.2), (T_CONTACT + 0.5, 0.0)],
})
mpc_track("/Game/ShardsOfTime/Materials/MPC_Weather", {
    "Wetness": [(0.0, 0.0), (T_RAIN, 0.0), (T_STREET_END - 0.05, 0.12), (T_STREET_END, 0.0)],
    "RainAmount": [(0.0, 0.0), (T_RAIN, 0.0), (T_RAIN + 1.5, 0.25), (T_STREET_END - 0.05, 0.25), (T_STREET_END, 0.0)],
})

# ---------------------------------------------------------------- 太陽（夜明け前: 時計台の向こうの低い光）。消えたあと少し弱く（-15%）
sun = [a for a in level_actors if isinstance(a, unreal.DirectionalLight)][0]
sb = seq.add_possessable(sun)
sl = sun.get_actor_location()
xform(sb, [(0.0, (sl.x, sl.y, sl.z), (-9.0, 175.0, 0.0)), (T_STREET_END, (sl.x, sl.y, sl.z), (-9.0, 175.0, 0.0))], t0=0.0, t1=T_STREET_END)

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
audio(AU + "Ambience/AMB_Dawn", 0.0, T_CONTACT + 3.5, [(0.0, 0.0), (1.0, 1.0), (7.9, 1.0), (9.2, 0.32), (T_CONTACT, 0.32), (T_CONTACT + 3.5, 0.0)], loop=True)
audio(AU + "Voice/VO_suzune_05", 12.6, 13.6)
audio(AU + "Ambience/SFX_LightScatter", T_CONTACT - 0.05, T_CONTACT + 3.5)
audio(AU + "Ambience/AMB_RainLight", T_RAIN - 0.4, T_STREET_END + 0.2, [(T_RAIN - 0.4, 0.0), (T_RAIN + 1.6, 0.7), (T_STREET_END - 0.6, 0.7), (T_STREET_END + 0.2, 0.0)], loop=True)
audio(AU + "Ambience/AMB_HallHum", T_STREET_END + 0.3, END_T, [(T_STREET_END + 0.3, 0.0), (26.5, 0.8), (END_T, 0.8)], loop=True)
audio(AU + "Ambience/SFX_KakeraChime", T_CHIME + 0.1, T_CHIME + 3.1)

# ---------------------------------------------------------------- 暗転（絵コンテのカット 5 の終わり）
#   最後（36.3〜37.4 秒）にあった「あたたかい白」へのフェードはやめた（2026-12-05、白い霧に見えた）。最後まで時報機の間と仮面の番人を見せる。
#   終わりに暗転や白へのフェードを入れるときは、楓さんに確かめてから
fade = seq.add_track(unreal.MovieSceneFadeTrack)
s1 = fade.add_section()
s1.set_range(0, F(27.0).value)
c1 = s1.get_all_channels()[0]
for t, v in ((0.0, 1.0), (1.2, 0.0), (22.3, 0.0), (T_STREET_END, 1.0), (24.8, 1.0), (26.6, 0.0)):
    c1.add_key(F(t), v)

# ---------------------------------------------------------------- カメラ
cut = seq.add_track(unreal.MovieSceneCameraCutTrack)


def camera(label, t0, t1, keys, focal, aperture, focus=None):
    """keys: [(t, from, to)]。focus が無ければ、毎キーで見る点までの距離に合わせる"""
    b = spawn(unreal.CineCameraActor, label)
    t = b.get_object_template()
    cc = t.get_cine_camera_component() or t.get_editor_property("camera_component")
    fs = cc.get_editor_property("focus_settings")
    fs.set_editor_property("focus_method", unreal.CameraFocusMethod.MANUAL)
    d0 = math.dist(keys[0][1], keys[0][2])
    fs.set_editor_property("manual_focus_distance", focus or d0)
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
    sec.set_camera_binding_id(binding_id(b))
    return b


def K3(t, dz=0.0):
    x, y = kaede_xy(t)
    return (x, y, ground(x, y) + dz)


fk, lk = ddir(face_k), ddir(face_k - 90.0)      # カエデ → リンの向きと、その左（UE は +X を向くと右が +Y）
# 1) 後ろから。カエデが手前（左）、リンが右。カエデが止まると、カメラもゆっくり止まる
c1 = []
for tt in (0.0, 2.5, 5.0, 6.6, 7.9):
    kx_ = walk_x(X0K, tt, K_STOP0, K_STOP1)
    c1.append((tt, (kx_ - 265, -95, gK + 150), (kx_ + 700, 25, gK + 135)))
camera("Cam1_Walk", 0.0, 7.9, c1, 30.0, 4.0, 290.0)
# 人物だけを照らすライト（2026-12-05）。後ろ姿でも形が読めるように、カメラ側から弱い主光、時計台の側からあたたかい縁の光
lk1 = []
for tt in (0.0, 2.0, 4.0, 6.0, 6.6, 7.9):
    kx_ = walk_x(X0K, tt, K_STOP0, K_STOP1)
    lk1.append((tt, kx_))
char_light("Key1", 0.0, 7.9, [(tt, (kx_ - 200, -190, gK + 240)) for tt, kx_ in lk1], (0.78, 0.86, 1.0), 25.0)
char_light("Rim1", 0.0, 7.9, [(tt, (kx_ + 230, 10, gK + 210)) for tt, kx_ in lk1], (1.0, 0.74, 0.5), 16.0)
# 2) リンの右手のアップ。右前の低い所から、ほぼ正面寄りに。ゆっくり寄る
#   2026-12-05 再直し: 前は手の向こうがリン自身の上着で、透けても上着しか見えなかった。手は真っ白に飛んでいた。
#   いまは右腕を少し外へ開いた待機（AS_Suzune_E02_Idle）で、手の向こうが通りになる向きから撮る。手の甲がカメラを向く。
#   ライトは弱く（主 3 → 0.6cd、縁 2 → 0.4cd）。f/5.6 で、手の向こうの通りの形が少し分かるように
T_HAND = 9.6 - (R_STOP1 - 0.5)                     # 腕を開ききった所（AS_Suzune_E02_Idle の時刻）
H = bone_cs(IDLE_R_E02, T_HAND, "hand_r")
HT = bone_cs(IDLE_R_E02, T_HAND, "middle_03_r")
HW = mesh_to_world((xR, YR), 0.0, (H.x + HT.x) / 2, (H.y + HT.y) / 2)
HZ = gR + (H.z + HT.z) / 2
HL = (HW[0], HW[1], HZ)
out.append("hand close-up: hand center (%.0f, %.0f, %.0f), rin (%.0f, %.0f)" % (HW[0], HW[1], HZ, xR, YR))
camera("Cam2_Hand", 7.9, 11.3, [(7.9, (HW[0] + 65, HW[1] + 22, HZ - 8), HL),
                               (11.3, (HW[0] + 57, HW[1] + 19, HZ - 7), HL)], 50.0, 5.6, 70.0)
char_light("Key2", 7.9, 11.3, [(7.9, (HW[0] + 70, HW[1] + 30, HZ + 30))], (0.9, 0.92, 1.0), 0.6, radius=300.0, src=20.0)
char_light("Rim2", 7.9, 11.3, [(7.9, (HW[0] - 50, HW[1] + 30, HZ + 20))], (1.0, 0.74, 0.5), 0.4, radius=250.0, src=15.0)
# 3) カエデの右肩越しに、振り返るリン（カエデの頭は左の端に小さく、リンは右寄り）。少し引いて、頭が大きな黒い塊にならないように
c3a = (xK - 220, YK + 45, gK + 158)
c3b = (xK - 205, YK + 47, gK + 157)


def between(cam, w_rin):
    hx, hy, hz = xK, YK, gK + 150
    return (hx + (xR - hx) * w_rin, hy + (YR - hy) * w_rin, hz + (gR + 125 - hz) * w_rin)


camera("Cam3_Turn", 11.3, 14.5, [(11.3, c3a, between(c3a, 0.68)), (14.5, c3b, between(c3b, 0.68))], 40.0, 2.8, math.dist(c3a, (xR, YR, gR + 128)))
char_light("Key3", 11.3, 14.5, [(11.3, (xK - 60, YK + 140, gK + 235))], (0.9, 0.92, 1.0), 18.0)
char_light("Rim3", 11.3, 14.5, [(11.3, (xK + 90, YK - 110, gK + 200))], (1.0, 0.74, 0.5), 10.0)

# 4) と 5) はカエデの右（リンへ向いたときの右）から。右手が手前に来るので、開いた手が隠れない（2026-12-05 直し）
#   前は左から撮っていて、カエデが画面の右の端に入り、腕と拳しか映らなかった。転ぶところは低い所から撮って頭が上で切れ、倒れたあとは黒い塊だった
RR = (-lk[0], -lk[1])          # カエデの右
K0 = (xK, YK)


def along(s, side=0.0):
    """カエデの止まった所から、リンの方へ s、右へ side（cm）"""
    return (K0[0] + fk[0] * s + RR[0] * side, K0[1] + fk[1] * s + RR[1] * side)


def clear_cam(look, cam, margin=35.0):
    """見る所 → カメラのあいだに壁などがあれば、カメラを手前へ寄せる"""
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(*look), unreal.Vector(*cam), unreal.TraceTypeQuery.ECC_VISIBILITY,
                                                 False, [], unreal.DrawDebugTrace.NONE, True)
    if not hit:
        return cam
    tp = hit.to_tuple()
    dist = math.dist(look, cam)
    if not tp[0] or tp[3] <= 0:
        return cam
    k = max(0.3, (tp[3] - margin) / dist)
    out.append("camera blocked by %s at %.0f of %.0f -> pulled in" % (tp[9].get_name() if tp[9] else None, tp[3], dist))
    return tuple(a + (b - a) * k for a, b in zip(look, cam))


# 4) 横（右）から、引いた絵。カエデ（左）が踏み出して、開いた右手をリン（右）へ伸ばす。届く瞬間、リンは光の欠片になって散る
k4 = []
for tt, s_, zl in ((14.5, 85.0, 92.0), (T_CONTACT, 110.0, 96.0), (16.2, 130.0, 92.0)):
    lp = along(s_)
    look4 = (lp[0], lp[1], gK + zl)
    cp = along(s_, 430.0)
    k4.append((tt, clear_cam(look4, (cp[0], cp[1], gK + 112)), look4))
camera("Cam4_Reach", 14.5, 16.2, k4, 32.0, 5.6, 430.0)
p = along(120.0, 220.0)
char_light("Key4", 14.5, 16.2, [(14.5, (p[0], p[1], gK + 230))], (0.85, 0.9, 1.0), 22.0)
p = along(120.0, -200.0)
char_light("Rim4", 14.5, 16.2, [(14.5, (p[0], p[1], gK + 190))], (1.0, 0.74, 0.5), 14.0)
# 5) 同じ右の、少し高い所から見下ろす。よろけて倒れるカエデの全身と、リンのいた所から上へほどける光。
#    倒れたあとは、頭から足まで横に寝た形が分かるように、上から少し寄る。最後は暗転（絵コンテのとおり）
k5 = []
for tt, s_c, side, zc, s_l, zl in ((16.2, 215.0, 380.0, 240.0, 205.0, 70.0), (17.6, 250.0, 380.0, 245.0, 240.0, 85.0),
                                   (19.6, 300.0, 360.0, 225.0, 305.0, 22.0), (T_STREET_END, 305.0, 300.0, 200.0, 310.0, 18.0)):
    lp = along(s_l)
    look5 = (lp[0], lp[1], gK + zl)
    cp = along(s_c, side)
    k5.append((tt, clear_cam(look5, (cp[0], cp[1], gK + zc)), look5))
camera("Cam5_Fall", 16.2, T_STREET_END, k5, 26.0, 5.6, 400.0)
p = along(290.0, 190.0)
char_light("Key5", 16.2, T_STREET_END, [(16.2, (p[0], p[1], gK + 260))], (0.85, 0.9, 1.0), 26.0)
p = along(320.0, -170.0)
char_light("Rim5", 16.2, T_STREET_END, [(16.2, (p[0], p[1], gK + 70))], (1.0, 0.74, 0.5), 10.0)
# 6a) 床の右手のひらと、そこにあるカケラ。右手は顔の前へ伸びていて、顔はこちら（右）を向いている。上から寄り、顔はぼかす
HKp = (KH[0] + 82.0, KH[1] + 20.0, KH[2] + 6.0)          # うつぶせの手のひらの真ん中（build_e02_poses.py の prone palm center (-20, 82, 6)）。顔の向き +X、右 = +Y
HEADp = (KH[0] + 48.0, KH[1] + 2.0, KH[2] + 10.0)
look6a = (HKp[0] + (HEADp[0] - HKp[0]) * 0.12, HKp[1] + (HEADp[1] - HKp[1]) * 0.12, HKp[2] + 1.0)
camera("Cam6a_Hand", T_STREET_END, 29.4, [(T_STREET_END, (HKp[0] + 52, HKp[1] + 26, HKp[2] + 24), look6a),
                                         (29.4, (HKp[0] + 42, HKp[1] + 21, HKp[2] + 20), look6a)], 55.0, 2.8)
# 6b) 右後ろの低い所から。カケラを握ったこぶしで起き上がるカエデ（左）と、その向こうの仮面の番人（右）
HEAD_UP = (KH[0] + 34.0, KH[1] - 2.0, KH[2] + 41.0)     # 起き上がった頭（build_e02_poses.py の pushup head (2, 34, 41)）
c6b = (KH[0] - 200, KH[1] + 130, HALL_Z + 75)


def mix(p, q, w):
    return tuple(a + (b - a) * w for a, b in zip(p, q))


G_MID = (GUARD[0], GUARD[1], HALL_Z + 120)
K_MID = (KH[0] - 5, KH[1] + 8, HALL_Z + 18)
camera("Cam6b_Rise", 29.4, 33.6, [(29.4, c6b, mix(K_MID, G_MID, 0.42)),
                                 (33.6, (c6b[0] + 30, c6b[1] - 10, c6b[2] + 8), mix(HEAD_UP, G_MID, 0.45))], 30.0, 4.0, 290.0)
# 6c) カエデの目の高さのすぐ横から、仮面を見上げる（仮面は画面の上の方に）。ゆっくり寄る
c6c = (KH[0] + 40, KH[1] + 25, HALL_Z + 50)
camera("Cam6c_Mask", 33.6, END_T, [(33.6, c6c, (GUARD[0], GUARD[1], HALL_Z + 150)),
                                  (END_T, (c6c[0] + 110, c6c[1] - 8, c6c[2] + 14), (GUARD[0], GUARD[1], HALL_Z + 152))], 50.0, 2.8)

eal.save_asset(P + "/" + NAME, False)
out.append("ok %s bindings %d" % (seq.get_path_name(), len(seq.get_bindings())))
open(unreal.Paths.project_saved_dir() + "build_e02_sequence.txt", "w", encoding="utf-8").write("\n".join(str(x) for x in out))
print("\n".join(str(x) for x in out))

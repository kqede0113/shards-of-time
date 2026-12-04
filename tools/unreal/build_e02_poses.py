# E02「リンが消える」のカエデの動き（2026-12-05）。新しい形は作らず、UE 同梱のマネキンの動き（カエデへリターゲット済み）を組み替える
#   AS_Kaede_E02_Reach   … 歩き（RTG_MF_Unarmed_Walk_Fwd）の脚で 1 歩半踏み出し、開いた右手をリンの胸へ伸ばす（IK。2026-12-05 作り直し）。根は動かさない
#   AS_Kaede_E02_Stumble … RTG_MM_Death_Back_01（前へよろける。Death_Front は後ろへ倒れるので使わない）。根は動かさない
#   AS_Kaede_E02_Prone   … 待機の姿勢から、うつぶせに倒れた姿勢（右手は前へ伸ばして手のひらを上に、左手は顔の横、顔は右へ向けて頬を床に）。
#                          12 秒の長さで、5.0 秒から 0.6 秒かけて右手を握る（時報機の間で、カケラを包む）
#   AS_Kaede_E02_PushUp  … うつぶせから、左手と、カケラを握った右のこぶしを床について上体を起こし、前を見る
#   KAKERA_OFF / KAKERA_ROT … カケラを右の手のひらに乗せる位置と向き（hand_r の空間）を書き出す
#   AS_Suzune_E02_Idle   … リンの待機（MM_Idle_Suzune）で、手のアップの間だけ右腕を少し外へ開き、手の甲を右前へ、指をゆるく開く
#                          （手の向こうが上着でなく通りになるように。NPC/Cinematic に置く）
#   根の前へ進む量は、シーケンスの方でアクタを動かして合わせる（build_e02_sequence.py が元のアニメから読む）
#   顔の前 = メッシュの +Y、右 = -X、上 = +Z（カエデのスケルトン、マネキンと同じ骨の名前）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/build_e02_poses.py
import math

import unreal

eal = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary
APE = unreal.AnimPoseExtensions
SRC = "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/"
DST = "/Game/ShardsOfTime/Characters/Kaede2/Cinematic"
out = []


# ---------------------------------------------------------------- 四元数（x, y, z, w）と 3 次元ベクトル
def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def length(a):
    return math.sqrt(dot(a, a))


def norm(a):
    l_ = length(a) or 1.0
    return (a[0] / l_, a[1] / l_, a[2] / l_)


def qnorm(q):
    l_ = math.sqrt(sum(x * x for x in q)) or 1.0
    return tuple(x / l_ for x in q)


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def qconj(q):
    return (-q[0], -q[1], -q[2], q[3])


def qrot(q, v):
    x, y, z, w = q
    tx, ty, tz = 2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0])
    return (v[0] + w * tx + (y * tz - z * ty), v[1] + w * ty + (z * tx - x * tz), v[2] + w * tz + (x * ty - y * tx))


def qbetween(u, v):
    u, v = norm(u), norm(v)
    d = dot(u, v)
    if d < -0.99999:
        ax = cross((1, 0, 0), u)
        if length(ax) < 1e-4:
            ax = cross((0, 1, 0), u)
        ax = norm(ax)
        return (ax[0], ax[1], ax[2], 0.0)
    c = cross(u, v)
    return qnorm((c[0], c[1], c[2], 1.0 + d))


def qslerp(a, b, t):
    d = sum(x * y for x, y in zip(a, b))
    if d < 0:
        b, d = tuple(-x for x in b), -d
    if d > 0.9995:
        return qnorm(tuple(x + (y - x) * t for x, y in zip(a, b)))
    th = math.acos(d)
    s1, s2 = math.sin((1 - t) * th) / math.sin(th), math.sin(t * th) / math.sin(th)
    return qnorm(tuple(x * s1 + y * s2 for x, y in zip(a, b)))


# ---------------------------------------------------------------- 骨の親子
idle = unreal.load_asset(SRC + "RTG_MM_Idle")
skel = idle.get_editor_property("skeleton")
ref = APE.get_reference_pose(skel)
BONES = [str(b) for b in APE.get_bone_names(ref)]
PARENT = {}
for b in BONES:
    path = [str(x) for x in AL.find_bone_path_to_root(idle, b)]
    PARENT[b] = path[1] if len(path) > 1 else None
CHILDREN = {b: [] for b in BONES}
for b, p in PARENT.items():
    if p:
        CHILDREN[p].append(b)


def subtree(b):
    res, st = [], [b]
    while st:
        x = st.pop()
        res.append(x)
        st.extend(CHILDREN[x])
    return res


def tr2pq(t):
    p, r = t.translation, t.rotation
    return ((p.x, p.y, p.z), (r.x, r.y, r.z, r.w))


def local_of_pose(pose):
    return {b: tr2pq(APE.get_bone_pose(pose, b, unreal.AnimPoseSpaces.LOCAL)) for b in BONES}


def local_of_frame(anim, frame):
    ts = AL.get_bone_poses_for_frame(anim, BONES, frame, False)
    return {b: tr2pq(t) for b, t in zip(BONES, ts)}


def fk(local):
    cs = {}
    for b in BONES:      # 名前の並びは親が先
        p = PARENT[b]
        if p is None:
            cs[b] = local[b]
        else:
            pp, pq = cs[p]
            lp, lq = local[b]
            cs[b] = (add(pp, qrot(pq, lp)), qnorm(qmul(pq, lq)))
    return cs


def to_local(cs):
    loc = {}
    for b in BONES:
        p = PARENT[b]
        if p is None:
            loc[b] = cs[b]
        else:
            pp, pq = cs[p]
            bp, bq = cs[b]
            iq = qconj(pq)
            loc[b] = (qrot(iq, sub(bp, pp)), qnorm(qmul(iq, bq)))
    return loc


def rot_subtree(cs, bone, q, pivot=None):
    pv = pivot if pivot is not None else cs[bone][0]
    for b in subtree(bone):
        p, r = cs[b]
        cs[b] = (add(pv, qrot(q, sub(p, pv))), qnorm(qmul(q, r)))


def move_subtree(cs, bone, d):
    for b in subtree(bone):
        p, r = cs[b]
        cs[b] = (add(p, d), r)


def aim(cs, bone, child, target):
    rot_subtree(cs, bone, qbetween(sub(cs[child][0], cs[bone][0]), sub(target, cs[bone][0])))


def twist_to(cs, bone, axis, cur, want):
    """bone の部分木を、axis まわりだけで回して、cur の向きを want に近づける"""
    ax = norm(axis)
    c = sub(cur, mul(ax, dot(cur, ax)))
    w = sub(want, mul(ax, dot(want, ax)))
    if length(c) < 1e-4 or length(w) < 1e-4:
        return
    rot_subtree(cs, bone, qbetween(c, w))


def twist_about(cs, bone, axis, cur, want, frac=1.0):
    """axis まわりの回転だけで cur を want へ（frac だけ）。ほぼ反対向きでも、軸がぶれないように角度から作る"""
    ax = norm(axis)
    c = sub(cur, mul(ax, dot(cur, ax)))
    w = sub(want, mul(ax, dot(want, ax)))
    if length(c) < 1e-4 or length(w) < 1e-4:
        return
    c, w = norm(c), norm(w)
    a = math.atan2(dot(cross(c, w), ax), dot(c, w)) * frac
    s = math.sin(a / 2)
    rot_subtree(cs, bone, (ax[0] * s, ax[1] * s, ax[2] * s, math.cos(a / 2)))


def ik2(cs, a, b, c, target, pole):
    A, B, C = cs[a][0], cs[b][0], cs[c][0]
    l1, l2 = length(sub(B, A)), length(sub(C, B))
    d = sub(target, A)
    dl = max(abs(l1 - l2) + 0.5, min(length(d), l1 + l2 - 0.3))
    dn = norm(d)
    x = (l1 * l1 - l2 * l2 + dl * dl) / (2 * dl)
    h = math.sqrt(max(0.0, l1 * l1 - x * x))
    pn = norm(sub(pole, mul(dn, dot(pole, dn))))
    aim(cs, a, b, add(A, add(mul(dn, x), mul(pn, h))))
    aim(cs, b, c, add(A, mul(dn, dl)))


def face_dir(cs, q_local_fwd):
    return qrot(cs["head"][1], q_local_fwd)


# ---------------------------------------------------------------- アニメの書き出し
def write_anim(name, src_path, frames_local, rate=30.0):
    """frames_local: [ {bone: (pos, quat)} ] を 1 コマずつ書く。src を写して作る（スケルトン・圧縮の設定はそのまま）"""
    p = DST + "/" + name
    if eal.does_asset_exist(p):
        eal.delete_asset(p)
    eal.duplicate_asset(src_path, p)
    a = unreal.load_asset(p)
    c = a.get_editor_property("controller")
    c.open_bracket("E02 pose")
    n = len(frames_local)
    c.set_frame_rate(unreal.FrameRate(int(rate), 1))
    c.set_number_of_frames(unreal.FrameNumber(max(1, n - 1)))
    for b in BONES:
        ps = [unreal.Vector(*f[b][0]) for f in frames_local]
        qs = [unreal.Quat(*f[b][1]) for f in frames_local]
        ss = [unreal.Vector(1, 1, 1)] * n
        c.set_bone_track_keys(b, ps, qs, ss)
    c.close_bracket()
    a.set_editor_property("enable_root_motion", False)
    eal.save_loaded_asset(a)
    out.append("%s frames %d len %.2f" % (name, n, a.get_play_length()))
    return a


def in_place(loc):
    loc = dict(loc)
    loc["root"] = ((0.0, 0.0, 0.0), loc["root"][1])
    return loc


if not eal.does_directory_exist(DST):
    eal.make_directory(DST)

REF = local_of_pose(ref)
IDLE0 = local_of_frame(idle, 0)
RIGHT_FINGERS = [b for b in BONES if b.endswith("_r") and any(b.startswith(k) for k in ("index", "middle", "ring", "pinky", "thumb"))]
LEFT_ARM = [b for b in BONES if b.endswith("_l") and any(b.startswith(k) for k in ("clavicle", "upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb"))]

cs0 = fk(IDLE0)
HEAD_FWD = qrot(qconj(cs0["head"][1]), (0.0, 1.0, 0.0))     # 待機で顔が向く +Y を、頭の骨の向きで
PALM_R = qrot(qconj(cs0["hand_r"][1]), (1.0, 0.0, 0.0))      # 待機の右の手のひらは体の方（+X）
PALM_L = qrot(qconj(cs0["hand_l"][1]), (-1.0, 0.0, 0.0))
SPINE = [b for b in ("spine_01", "spine_02", "spine_03", "spine_04", "spine_05") if b in BONES]


def qaxis(axis, deg):
    ax = norm(axis)
    s = math.sin(math.radians(deg) / 2)
    return (ax[0] * s, ax[1] * s, ax[2] * s, math.cos(math.radians(deg) / 2))


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def local_at(anim, t, fps=30.0):
    """アニメの t 秒の姿勢（コマのあいだは補間）"""
    nfr = AL.get_num_frames(anim)
    x = min(max(0.0, t * fps), float(nfr))
    f0 = int(math.floor(x))
    f1 = min(nfr, f0 + 1)
    u = x - f0
    a, b = local_of_frame(anim, f0), local_of_frame(anim, f1)
    return {k: (tuple(p + (q - p) * u for p, q in zip(a[k][0], b[k][0])), qslerp(a[k][1], b[k][1], u)) for k in BONES}


# ---------------------------------------------------------------- 1. 手を伸ばす（2026-12-05 作り直し）
#   前の版はマネキンの突き（Attack_01）を使っていて、当たる瞬間に胸が左へ 70〜120 度ねじれ、手はリンの横 50cm を通っていた（拳に見えた）
#   いまの版: 脚は歩き（RTG_MF_Unarmed_Walk_Fwd。元の速さは足の裏の動きから 270cm/s）で 1 歩半踏み出し、
#   体を前へ傾けながら、開いた右手をリンの胸へまっすぐ伸ばす（2 骨の IK）。手のひらは下、指は前。左腕は振りを小さく
#   アクタの進み（REACH_V、REACH_ACC）は build_e02_sequence.py と同じ値にする
walk = unreal.load_asset(SRC + "RTG_MF_Unarmed_Walk_Fwd")
WALK_NAT = 270.0
REACH_V, REACH_ACC, REACH_LEN = 150.0, 0.2, 1.0


def reach_s(a):
    """踏み出しの、アクタの進んだ距離（cm）"""
    if a < REACH_ACC:
        return REACH_V * a * a / (2 * REACH_ACC)
    return REACH_V * (a - REACH_ACC / 2)


PALM_DOWN = norm((0.3, 0.15, -1.0))       # 手のひらは下、少し体の中心（+X）と前へ
frames = []
nfr = int(round(REACH_LEN * 30))
for f in range(nfr + 1):
    a = f / 30.0
    loc = in_place(local_at(walk, reach_s(a) / WALK_NAT))
    for b in LEFT_ARM:                     # 左腕の振りは半分に
        loc[b] = (loc[b][0], qslerp(loc[b][1], IDLE0[b][1], 0.5))
    cs = fk(loc)
    w = smooth((a - 0.04) / 0.5)           # 伸ばしていく割合
    lean = 15.0 * w                        # 前へ傾く（度）
    turn = -9.0 * w                        # 右肩を前へ（左へひねる）
    for sb in SPINE:
        rot_subtree(cs, sb, qaxis((1, 0, 0), -lean / len(SPINE)))
        rot_subtree(cs, sb, qaxis((0, 0, 1), turn / len(SPINE)))
    rot_subtree(cs, "neck_01", qaxis((1, 0, 0), lean * 0.55))       # 顔はリンへ（前を見る）
    rot_subtree(cs, "neck_01", qaxis((0, 0, 1), -turn * 0.8))
    S = cs["upperarm_r"][0]
    target = (-3.0, S[1] + 62.0, 118.0)                              # リンの胸の高さ、体の中心の少し右
    hand0 = cs["hand_r"][0]
    ik2(cs, "upperarm_r", "lowerarm_r", "hand_r", tuple(p + (q - p) * w for p, q in zip(hand0, target)), (-0.45, -0.1, -1.0))
    if w > 0.01:
        armd = norm(sub(cs["hand_r"][0], cs["lowerarm_r"][0]))
        cur = sub(cs["middle_01_r"][0], cs["hand_r"][0])
        want = norm(add(armd, (0.0, 0.0, 0.12)))                    # 指は腕の先へ（手首を少し起こす）
        rot_subtree(cs, "hand_r", qslerp((0, 0, 0, 1), qbetween(cur, want), w))
        twist_about(cs, "hand_r", sub(cs["middle_01_r"][0], cs["hand_r"][0]), qrot(cs["hand_r"][1], PALM_R), PALM_DOWN, w)
    loc = to_local(cs)
    for b in RIGHT_FINGERS:
        loc[b] = (loc[b][0], qslerp(REF[b][1], IDLE0[b][1], 0.2))    # 開いた手（少しだけ曲げる）
    frames.append(loc)
    if f in (0, 9, 15, 18, 21, 30):
        c2 = fk(loc)
        out.append("reach a %.2f s %.0f hand_r (%.0f, %.0f, %.0f) head (%.0f, %.0f, %.0f)" % (
            a, reach_s(a), *c2["hand_r"][0], *c2["head"][0]))
write_anim("AS_Kaede_E02_Reach", SRC + "RTG_MF_Unarmed_Walk_Fwd", frames, rate=30)

# ---------------------------------------------------------------- 2. 前へよろける
stb = unreal.load_asset(SRC + "RTG_MM_Death_Back_01")
nf = AL.get_num_frames(stb)
write_anim("AS_Kaede_E02_Stumble", SRC + "RTG_MM_Death_Back_01", [in_place(local_of_frame(stb, f)) for f in range(nf + 1)],
           rate=round(nf / stb.get_play_length()))

# ---------------------------------------------------------------- 3. うつぶせ
cs = fk(IDLE0)
rot_subtree(cs, "pelvis", qbetween((0, 0, 1), (0, 1, 0)))   # 頭が +Y、顔が下
pel = cs["pelvis"][0]
move_subtree(cs, "pelvis", (-pel[0], -pel[1], 13.0 - pel[2]))
# 胸が床に着くように、骨盤の高さを中心に前後の傾きをならす（spine_05 を 12cm に）
s5 = cs["spine_05"][0]
pel = cs["pelvis"][0]
ang = math.atan2(s5[2] - 12.0, s5[1] - pel[1])
rot_subtree(cs, "pelvis", qbetween((0, math.cos(ang), math.sin(ang)), (0, 1, 0)))
# 顔を右（-X）へ向けて、頬を床に
axis = norm(sub(cs["head"][0], cs["neck_01"][0]))
want = norm((-0.92, 0.0, -0.38))
fd = face_dir(cs, HEAD_FWD)
q = qbetween(sub(fd, mul(axis, dot(fd, axis))), sub(want, mul(axis, dot(want, axis))))
half = qslerp((0, 0, 0, 1), q, 0.45)
rot_subtree(cs, "neck_01", half)
fd = face_dir(cs, HEAD_FWD)
twist_to(cs, "head", axis, fd, want)
# 右腕: 前へ伸ばして床に（肘は外へ）。手のひらは上（手の甲が床）。時報機の間では、この手のひらにカケラがある
#   ひねりは前腕と手首に分ける（手首だけで半回転させると折れて見える）
S = cs["upperarm_r"][0]
ik2(cs, "upperarm_r", "lowerarm_r", "hand_r", (S[0] - 14.0, S[1] + 50.0, 1.0), (-1.0, 0.0, 0.3))
PALM_UP = norm((0.2, 0.0, 1.0))
twist_about(cs, "lowerarm_r", sub(cs["hand_r"][0], cs["lowerarm_r"][0]), qrot(cs["hand_r"][1], PALM_R), PALM_UP, 0.6)
twist_about(cs, "hand_r", sub(cs["middle_01_r"][0], cs["hand_r"][0]), qrot(cs["hand_r"][1], PALM_R), PALM_UP)
# 左腕: 曲げて、手は顔の横の床に
S = cs["upperarm_l"][0]
ik2(cs, "upperarm_l", "lowerarm_l", "hand_l", (S[0] + 12.0, S[1] + 26.0, 4.5), (0.75, -0.2, 0.6))
twist_to(cs, "hand_l", sub(cs["middle_01_l"][0], cs["hand_l"][0]), qrot(cs["hand_l"][1], PALM_L), (0.0, 0.0, -1.0))
# 脚: 床の上に伸ばし（膝は下）、足の甲を床へ（つま先は後ろ）
for sd, dx in (("r", -4.0), ("l", 6.0)):
    H = cs["thigh_" + sd][0]
    ik2(cs, "thigh_" + sd, "calf_" + sd, "foot_" + sd, (H[0] + dx, H[1] - 84.0, 9.0), (0.0, 0.0, -1.0))
    aim(cs, "foot_" + sd, "ball_" + sd, add(cs["foot_" + sd][0], (0.0, -14.0, -6.5)))
PRONE = to_local(cs)
CS_PRONE = {b: v for b, v in cs.items()}
# 右の指: はじめは軽く丸めた手（カケラが手のひらに乗る）。GRIP_T 秒から GRIP_LEN 秒で、カケラを包むように握る
#   握りこぶしは RTG_MM_Attack_01 の 1 コマ目（構えのこぶし）の指
att = unreal.load_asset(SRC + "RTG_MM_Attack_01")      # こぶしの指の形だけ使う
FIST = {b: local_of_frame(att, 0)[b][1] for b in RIGHT_FINGERS}
GRIP_T, GRIP_LEN, PRONE_LEN = 5.0, 0.6, 12.0


def fingers(loc, k):
    loc = dict(loc)
    for b in RIGHT_FINGERS:
        loc[b] = (loc[b][0], qslerp(IDLE0[b][1], FIST[b], k))
    return loc


frames = []
for f in range(int(PRONE_LEN * 30) + 1):
    s = min(1.0, max(0.0, (f / 30.0 - GRIP_T) / GRIP_LEN))
    s = s * s * (3 - 2 * s)
    frames.append(fingers(PRONE, 0.3 + (0.78 - 0.3) * s))
write_anim("AS_Kaede_E02_Prone", SRC + "RTG_MM_Idle", frames)
out.append("prone grip at %.2fs for %.2fs (anim length %.1fs)" % (GRIP_T, GRIP_LEN, PRONE_LEN))
cs = fk(frames[0])
for b in ("pelvis", "spine_05", "head", "hand_r", "middle_01_r", "hand_l", "foot_r", "ball_r", "foot_l", "ball_l", "calf_r", "calf_l"):
    p = cs[b][0]
    out.append("prone %-11s (%.0f, %.0f, %.0f)" % (b, p[0], p[1], p[2]))

# カケラを手のひらに乗せる位置と向き（hand_r の空間。build_e02_sequence.py の Kakera で使う）
#   SM_Kakera は長さ 18cm（Z -6..12）、幅 6x7cm。0.5 倍にして、長い向き（Z）を指の向きに、薄い向き（X）を手のひらの向きにそろえる
KAK_SCALE = 0.5
hp, hq = cs["hand_r"]
mid_l = qrot(qconj(hq), sub(cs["middle_01_r"][0], hp))
along = norm(sub(norm(mid_l), mul(PALM_R, dot(norm(mid_l), PALM_R))))
center = add(mul(mid_l, 0.5), mul(PALM_R, 2.6))
pivot = sub(center, mul(along, 3.0 * KAK_SCALE))      # 結晶の中心は Z=3（根元 -6、先 12）
r = unreal.MathLibrary.make_rot_from_xz(unreal.Vector(*PALM_R), unreal.Vector(*along))
out.append("KAKERA_OFF (%.2f, %.2f, %.2f) KAKERA_ROT (pitch %.1f, yaw %.1f, roll %.1f) scale %.2f"
           % (pivot[0], pivot[1], pivot[2], r.pitch, r.yaw, r.roll, KAK_SCALE))
pc = add(hp, qrot(hq, center))
out.append("prone palm center (%.0f, %.0f, %.0f)" % pc)

# ---------------------------------------------------------------- 4. 両手をついて上体を起こす
cs = {b: v for b, v in CS_PRONE.items()}
d = sub(cs["spine_05"][0], cs["spine_02"][0])
rot_subtree(cs, "spine_02", qbetween(d, (d[0], math.cos(math.radians(56)) * length(d), math.sin(math.radians(56)) * length(d))))
# 顔は前（+Y）、少し上を見る
axis = norm(sub(cs["head"][0], cs["neck_01"][0]))
fd = face_dir(cs, HEAD_FWD)
want = norm((0.0, 0.97, 0.24))
q = qbetween(fd, want)
rot_subtree(cs, "neck_01", qslerp((0, 0, 0, 1), q, 0.5))
rot_subtree(cs, "head", qbetween(face_dir(cs, HEAD_FWD), want))
# 左手は肩の少し前の床に手のひらで（肘は後ろ）
S = cs["upperarm_l"][0]
ik2(cs, "upperarm_l", "lowerarm_l", "hand_l", (S[0] + 5.0, S[1] + 10.0, 4.5), (0.3, -1.0, 0.2))
twist_to(cs, "hand_l", sub(cs["middle_01_l"][0], cs["hand_l"][0]), qrot(cs["hand_l"][1], PALM_L), (0.0, 0.0, -1.0))
# 右手はカケラを握ったこぶしで床を押す（指の付け根の面が床。手のひらは後ろと内側）
S = cs["upperarm_r"][0]
ik2(cs, "upperarm_r", "lowerarm_r", "hand_r", (S[0] - 5.0, S[1] + 10.0, 10.5), (-0.3, -1.0, 0.2))
aim(cs, "hand_r", "middle_01_r", add(cs["hand_r"][0], (0.0, 4.0, -8.0)))
twist_about(cs, "hand_r", sub(cs["middle_01_r"][0], cs["hand_r"][0]), qrot(cs["hand_r"][1], PALM_R), norm((0.5, -1.0, 0.0)))
PUSH = fingers(to_local(cs), 0.85)
write_anim("AS_Kaede_E02_PushUp", SRC + "RTG_MM_Idle", [PUSH] * 31)
cs = fk(PUSH)
for b in ("pelvis", "spine_05", "head", "hand_r", "middle_01_r", "hand_l"):
    p = cs[b][0]
    out.append("pushup %-11s (%.0f, %.0f, %.0f)" % (b, p[0], p[1], p[2]))

# ---------------------------------------------------------------- 5. リンの待機（手のアップ用。2026-12-05）
#   待機（MM_Idle_Suzune）のままだと、右手が上着のすぐ横に下がっていて、手のアップで手の向こうが上着になった（透けても上着しか見えない）。
#   止まってから右腕を肩から少し外へ開き（ABD_DEG 度）、肘を少し曲げ、手の甲をカメラ（右前）へ向けて、指をゆるく開く。
#   これで手の向こうが通りになる。振り返る前（R_BACK0 秒から）に元の待機へ戻す
#   時刻はシーケンスの時刻 - R_IDLE_T0（待機の区間の始まり）。元の待機は 0.8 倍で流していたので、その時刻の姿勢を読み、1 倍で書く
#   ここから下は、リンのスケルトン（SK_Suzune。骨の名前はマネキンと同じ）に入れ替えて、上の道具を使う
R_IDLE = unreal.load_asset("/Game/ShardsOfTime/Characters/NPC/Retarget/MM_Idle_Suzune")
R_IDLE_T0, R_IDLE_RATE, R_IDLE_LEN = 7.1, 0.8, 9.0      # build_e02_sequence.py の R_STOP1 - 0.5 と同じ
R_OPEN0, R_OPEN1, R_BACK0, R_BACK1 = 7.5, 8.5, 11.0, 11.9   # 腕を開く、戻す（シーケンスの時刻）
R_FING0, R_FING1 = 8.6, 10.2                             # 指がゆっくりほどける
ABD_DEG, ELBOW_DEG, PRONATE = 16.0, 12.0, norm((0.7, -0.7, 0.0))   # 手のひらは体の後ろ寄りへ（手の甲が右前を向く）
ref_r = APE.get_reference_pose(R_IDLE.get_editor_property("skeleton"))
BONES = [str(b) for b in APE.get_bone_names(ref_r)]
PARENT = {}
for b in BONES:
    path = [str(x) for x in AL.find_bone_path_to_root(R_IDLE, b)]
    PARENT[b] = path[1] if len(path) > 1 else None
CHILDREN = {b: [] for b in BONES}
for b, p in PARENT.items():
    if p:
        CHILDREN[p].append(b)
DST = "/Game/ShardsOfTime/Characters/NPC/Cinematic"
if not eal.does_directory_exist(DST):
    eal.make_directory(DST)
REF_R = local_of_pose(ref_r)
R_FINGERS = [b for b in BONES if b.endswith("_r") and any(b.startswith(k) for k in ("index", "middle", "ring", "pinky", "thumb"))]
cs_r0 = fk(local_of_frame(R_IDLE, 0))
R_PALM = qrot(qconj(cs_r0["hand_r"][1]), (1.0, 0.0, 0.0))      # 待機の右の手のひらは体の方（+X）
r_len = R_IDLE.get_play_length()
r_fps = AL.get_num_frames(R_IDLE) / r_len


def open_arm(cs, w):
    """右腕を外へ開いて肘を曲げ、手の甲を右前へ（w = 0〜1）"""
    if w < 1e-3:
        return
    sh = cs["upperarm_r"][0]
    for sgn in (1.0, -1.0):          # 外（-X）へ開く向きを選ぶ
        q = qaxis((0, 1, 0), sgn * ABD_DEG * w)
        if qrot(q, sub(cs["hand_r"][0], sh))[0] < sub(cs["hand_r"][0], sh)[0]:
            break
    rot_subtree(cs, "upperarm_r", q)
    el = cs["lowerarm_r"][0]
    for sgn in (1.0, -1.0):          # 前（+Y）へ曲げる向きを選ぶ
        q = qaxis((1, 0, 0), sgn * ELBOW_DEG * w)
        if qrot(q, sub(cs["hand_r"][0], el))[1] > sub(cs["hand_r"][0], el)[1]:
            break
    rot_subtree(cs, "lowerarm_r", q)
    twist_about(cs, "lowerarm_r", sub(cs["hand_r"][0], cs["lowerarm_r"][0]), qrot(cs["hand_r"][1], R_PALM), PRONATE, 0.6 * w)
    twist_about(cs, "hand_r", sub(cs["middle_01_r"][0], cs["hand_r"][0]), qrot(cs["hand_r"][1], R_PALM), PRONATE, w)


frames = []
for f in range(int(R_IDLE_LEN * 30) + 1):
    t = R_IDLE_T0 + f / 30.0
    loc = local_at(R_IDLE, math.fmod((t - R_IDLE_T0) * R_IDLE_RATE, r_len), fps=r_fps)
    w = smooth((t - R_OPEN0) / (R_OPEN1 - R_OPEN0)) * (1.0 - smooth((t - R_BACK0) / (R_BACK1 - R_BACK0)))
    k = 0.45 * smooth((t - R_FING0) / (R_FING1 - R_FING0)) * (1.0 - smooth((t - R_BACK0) / (R_BACK1 - R_BACK0)))
    cs = fk(loc)
    open_arm(cs, w)
    loc = to_local(cs)
    for b in R_FINGERS:
        loc[b] = (loc[b][0], qslerp(loc[b][1], REF_R[b][1], k))
    frames.append(loc)
    if f in (0, 45, 75, 120, 150, 180, 240):
        c2 = fk(loc)
        out.append("rin t %.2f w %.2f fingers %.2f hand_r (%.0f, %.0f, %.0f) pelvis (%.0f, %.0f, %.0f)" % (
            t, w, k, *c2["hand_r"][0], *c2["pelvis"][0]))
write_anim("AS_Suzune_E02_Idle", "/Game/ShardsOfTime/Characters/NPC/Retarget/MM_Idle_Suzune", frames, rate=30)

open(unreal.Paths.project_saved_dir() + "build_e02_poses.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))

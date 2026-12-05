# 姿勢を Python で組むための小さな道具（2026-12-05）。四元数（x, y, z, w）と 3 次元ベクトル、骨の親子、FK / 2 骨の IK、アニメの書き出し
#   build_kaede_slashes.py などから: sys.path に tools/unreal を足して `from pose_math import *`
#   空間: 「cs」= コンポーネント空間 {骨: (位置, 回転)}、「local」= 親に対する {骨: (位置, 回転)}
import math

import unreal

eal = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary
APE = unreal.AnimPoseExtensions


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


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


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


def qaxis(axis, deg):
    ax = norm(axis)
    s = math.sin(math.radians(deg) / 2)
    return (ax[0] * s, ax[1] * s, ax[2] * s, math.cos(math.radians(deg) / 2))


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


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def catmull(keys, t):
    """keys: [(時刻, 値のタプル)]。時刻が不ぞろいでも使える Catmull-Rom（端は値を延ばす）"""
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    i = max(j for j in range(len(keys) - 1) if keys[j][0] <= t)
    t0, p0 = keys[max(0, i - 1)]
    t1, p1 = keys[i]
    t2, p2 = keys[i + 1]
    t3, p3 = keys[min(len(keys) - 1, i + 2)]
    u = (t - t1) / (t2 - t1)
    out = []
    for a, b, c, d in zip(p0, p1, p2, p3):
        m1 = (c - a) / (t2 - t0) * (t2 - t1) if t2 > t0 else 0.0
        m2 = (d - b) / (t3 - t1) * (t2 - t1) if t3 > t1 else 0.0
        h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
        out.append(h00 * b + h10 * m1 + h01 * c + h11 * m2)
    return tuple(out)


class Rig:
    """1 つのスケルトンの骨の親子と、姿勢の組み替え"""

    def __init__(self, anim):
        skel = anim.get_editor_property("skeleton")
        self.ref = APE.get_reference_pose(skel)
        self.bones = [str(b) for b in APE.get_bone_names(self.ref)]
        self.parent = {}
        for b in self.bones:
            path = [str(x) for x in AL.find_bone_path_to_root(anim, b)]
            self.parent[b] = path[1] if len(path) > 1 else None
        self.children = {b: [] for b in self.bones}
        for b, p in self.parent.items():
            if p:
                self.children[p].append(b)

    def subtree(self, b):
        res, st = [], [b]
        while st:
            x = st.pop()
            res.append(x)
            st.extend(self.children[x])
        return res

    @staticmethod
    def _pq(t):
        p, r = t.translation, t.rotation
        return ((p.x, p.y, p.z), (r.x, r.y, r.z, r.w))

    def local_of_pose(self, pose):
        return {b: self._pq(APE.get_bone_pose(pose, b, unreal.AnimPoseSpaces.LOCAL)) for b in self.bones}

    def local_of_frame(self, anim, frame):
        ts = AL.get_bone_poses_for_frame(anim, self.bones, frame, False)
        return {b: self._pq(t) for b, t in zip(self.bones, ts)}

    def fk(self, local):
        cs = {}
        for b in self.bones:      # 名前の並びは親が先
            p = self.parent[b]
            if p is None:
                cs[b] = local[b]
            else:
                pp, pq = cs[p]
                lp, lq = local[b]
                cs[b] = (add(pp, qrot(pq, lp)), qnorm(qmul(pq, lq)))
        return cs

    def to_local(self, cs):
        loc = {}
        for b in self.bones:
            p = self.parent[b]
            if p is None:
                loc[b] = cs[b]
            else:
                pp, pq = cs[p]
                bp, bq = cs[b]
                iq = qconj(pq)
                loc[b] = (qrot(iq, sub(bp, pp)), qnorm(qmul(iq, bq)))
        return loc

    def rot_subtree(self, cs, bone, q, pivot=None):
        pv = pivot if pivot is not None else cs[bone][0]
        for b in self.subtree(bone):
            p, r = cs[b]
            cs[b] = (add(pv, qrot(q, sub(p, pv))), qnorm(qmul(q, r)))

    def move_subtree(self, cs, bone, d):
        for b in self.subtree(bone):
            p, r = cs[b]
            cs[b] = (add(p, d), r)

    def aim(self, cs, bone, child, target):
        self.rot_subtree(cs, bone, qbetween(sub(cs[child][0], cs[bone][0]), sub(target, cs[bone][0])))

    def twist_about(self, cs, bone, axis, cur, want, frac=1.0):
        """axis まわりの回転だけで cur を want へ（frac だけ）。ほぼ反対向きでも、軸がぶれないように角度から作る"""
        ax = norm(axis)
        c = sub(cur, mul(ax, dot(cur, ax)))
        w = sub(want, mul(ax, dot(want, ax)))
        if length(c) < 1e-4 or length(w) < 1e-4:
            return
        c, w = norm(c), norm(w)
        a = math.atan2(dot(cross(c, w), ax), dot(c, w)) * frac
        s = math.sin(a / 2)
        self.rot_subtree(cs, bone, (ax[0] * s, ax[1] * s, ax[2] * s, math.cos(a / 2)))

    def ik2(self, cs, a, b, c, target, pole):
        A, B, C = cs[a][0], cs[b][0], cs[c][0]
        l1, l2 = length(sub(B, A)), length(sub(C, B))
        d = sub(target, A)
        dl = max(abs(l1 - l2) + 0.5, min(length(d), l1 + l2 - 0.3))
        dn = norm(d)
        x = (l1 * l1 - l2 * l2 + dl * dl) / (2 * dl)
        h = math.sqrt(max(0.0, l1 * l1 - x * x))
        pn = norm(sub(pole, mul(dn, dot(pole, dn))))
        self.aim(cs, a, b, add(A, add(mul(dn, x), mul(pn, h))))
        self.aim(cs, b, c, add(A, mul(dn, dl)))

    def write_anim(self, path, src_path, frames_local, rate=30, log=None):
        """frames_local: [ {骨: (位置, 回転)} ] を 1 コマずつ書く。src を写して作る（スケルトン・圧縮の設定はそのまま）。
        すでにあるときは消さずに中身を書き換える（シーケンスやモンタージュから使われていても消せないため）"""
        if not eal.does_asset_exist(path):
            eal.duplicate_asset(src_path, path)
        a = unreal.load_asset(path)
        c = a.get_editor_property("controller")
        c.open_bracket("pose_math write")
        n = len(frames_local)
        c.set_frame_rate(unreal.FrameRate(int(rate), 1))
        c.set_number_of_frames(unreal.FrameNumber(max(1, n - 1)))
        for b in self.bones:
            ps = [unreal.Vector(*f[b][0]) for f in frames_local]
            qs = [unreal.Quat(*f[b][1]) for f in frames_local]
            c.set_bone_track_keys(b, ps, qs, [unreal.Vector(1, 1, 1)] * n)
        c.close_bracket()
        a.set_editor_property("enable_root_motion", False)
        ok = eal.save_asset(path, False)
        if log is not None:
            log.append("%s frames %d len %.2f saved %s" % (path.split("/")[-1], n, a.get_play_length(), ok))
        return a

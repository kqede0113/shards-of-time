# 水晶の形違いのセット（r16）。Tripo のクレジットが切れていたので、Blender で手続き的に作る
#   SM_CrystalSet_Pillar   大きな柱（1 本 + 根元の小さな芽）
#   SM_CrystalSet_Cluster  群生（太い柱 3〜4 本が放射状 + 中くらい + 小さな欠片）
#   SM_CrystalSet_Shards   道ばたの小さな欠片の散らばり
#   SM_CrystalSet_Fallen   横倒しの柱（折れた根元と、まわりの欠片）
#   SM_CrystalSet_Mound    塔の根元用の大きな群れ（瓦礫の丘から生える）
#   スロット: CrystalBlue（M_Crystal の MI_RCrystal）、CrystalDeep（MI_RCrystalDeep）、Rubble（瓦礫、MI_RStone）
#   2 つ目の UV「CrystalGrad」: 柱ごとに根元 0〜先 1（M_Crystal の発光の勾配と根元のひび）
# 使い方: blender -b --factory-startup --python tools/blender/build_crystal_set.py
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Art", "Export", "CrystalSet"))
os.makedirs(OUT, exist_ok=True)
SLOTS = ["CrystalBlue", "CrystalDeep", "Rubble", "CrystalDialDisc"]   # r17: 中の文字盤の円盤（M_CrystalDial）


class Set:
    def __init__(self, seed):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.grad = self.bm.loops.layers.uv.new("CrystalGrad")
        self.dial = self.bm.loops.layers.uv.new("CrystalDial")   # r17: 柱ごとに 1 つの文字盤（根元から 4 割の高さ、太さに合わせた大きさ）
        self.rng = random.Random(seed)

    def crystal(self, base, axis, r, h, sides=6, slot=0, chip=True):
        """base = 根元の中心、axis = 伸びる向き（単位ベクトル）、r = 太さ、h = 長さ。
        胴は 2 段（少しねじれて細る）、先は中心からずれた頂点の角錐。根元は欠けて不揃い"""
        rng = self.rng
        axis = Vector(axis).normalized()
        q = axis.to_track_quat("Z", "Y")
        M = Matrix.Translation(Vector(base)) @ q.to_matrix().to_4x4()
        rad = [r * rng.uniform(0.75, 1.15) for _ in range(sides)]
        twist = rng.uniform(-12, 12)
        tip_h = h * rng.uniform(0.18, 0.3)
        body = h - tip_h
        rings = []
        for k, (z, s, tw) in enumerate(((-0.15 * r, 0.92, 0.0), (body * 0.55, 1.0, twist * 0.5), (body, 0.88, twist))):
            ring = []
            for i in range(sides):
                a = math.radians(360.0 * i / sides + tw)
                rr = rad[i] * s * (rng.uniform(0.85, 1.0) if (k == 0 and chip) else 1.0)
                ring.append(self.bm.verts.new(M @ Vector((rr * math.cos(a), rr * math.sin(a), z))))
            rings.append((ring, z))
        apex = self.bm.verts.new(M @ Vector((rng.uniform(-0.25, 0.25) * r, rng.uniform(-0.25, 0.25) * r, h)))
        bottom = self.bm.verts.new(M @ Vector((0, 0, -0.2 * r)))
        faces = []
        for (ra, za), (rb, zb) in zip(rings, rings[1:]):
            for i in range(sides):
                j = (i + 1) % sides
                faces.append((self.bm.faces.new((ra[i], ra[j], rb[j], rb[i])), (za, za, zb, zb)))
        top, zt = rings[-1]
        for i in range(sides):
            j = (i + 1) % sides
            faces.append((self.bm.faces.new((top[i], top[j], apex)), (zt, zt, h)))
        for i in range(sides):
            j = (i + 1) % sides
            faces.append((self.bm.faces.new((rings[0][0][j], rings[0][0][i], bottom)), (0, 0, 0)))
        if r > 0.22 and chip:   # r17: 中に文字盤の円盤（5時59分）。半透明の水晶を通して輪と針が透けて見える
            c0 = Vector(base) + axis * (h * 0.4)
            side = q.to_matrix() @ Vector((1, 0, 0))
            up = axis
            w = r * 0.8
            quad = [self.bm.verts.new(c0 + side * sx * w + up * sz * w) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            fd = self.bm.faces.new(quad)
            fd.material_index = 3
            for lp, uvv in zip(fd.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                lp[self.uv].uv = uvv
        if r > 0.2 and chip:   # r17: 中に細い芯の結晶（濃い色）。半透明の外から奥行きが見える
            self.crystal(Vector(base) + axis * (0.1 * h), axis, r * 0.42, h * 0.72, sides, 1, chip=False)
        Mi = M.inverted()
        dz = h * 0.4
        ds = 2.6 * r
        for f, zs in faces:
            f.material_index = slot
            for lp, z in zip(f.loops, zs):
                lp[self.grad].uv = (max(0.0, z) / h, 0.0)
                lc = Mi @ lp.vert.co
                lp[self.dial].uv = (lc.x / ds + 0.5 + 1e-3, (lc.z - dz) / ds + 0.5 + 1e-3)
                w = lp.vert.co
                lp[self.uv].uv = ((w.x + w.y) * 0.5, w.z * 0.5)

    def rubble(self, c, s):
        """瓦礫のかたまり（ゆがめた立方体）"""
        rng = self.rng
        m = bmesh.ops.create_cube(self.bm, size=1.0)
        R = Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(rng.uniform(-0.4, 0.4), 4, "X")
        for v in m["verts"]:
            v.co = Vector(c) + R @ Vector((v.co.x * s * rng.uniform(0.7, 1.3), v.co.y * s * rng.uniform(0.6, 1.2), v.co.z * s * rng.uniform(0.4, 0.8)))
        for f in {f for v in m["verts"] for f in v.link_faces}:
            f.material_index = 2
            for lp in f.loops:
                w = lp.vert.co
                lp[self.uv].uv = ((w.x + w.y) * 0.5, w.z * 0.5)

    def spray(self, c, n, rmin, rmax, hmin, hmax, spread, slot_mix=0.3, lean=35.0):
        rng = self.rng
        # r17b: 柱から横へ突き出る細い針に見えないよう、傾きは 30 度まで、細すぎず長すぎない形にする（楓さん「リアリティないから消そ」）
        lean = min(lean, 30.0)
        rmin = max(rmin, 0.07)
        hmax = min(hmax, 3.5)
        hmin = min(hmin, hmax)
        for _ in range(n):
            a = rng.uniform(0, 6.28)
            d = rng.uniform(0, spread)
            b = (c[0] + d * math.cos(a), c[1] + d * math.sin(a), c[2])
            tilt = math.radians(rng.uniform(5, lean)) * (0.4 + d / max(spread, 0.01))
            ax = (math.sin(tilt) * math.cos(a), math.sin(tilt) * math.sin(a), math.cos(tilt))
            r = rng.uniform(rmin, rmax)
            self.crystal(b, ax, r, r * rng.uniform(hmin, hmax), rng.choice((5, 6, 6, 7)), 1 if rng.random() < slot_mix else 0)

    def save(self, name):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for s in SLOTS:
            me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, apply_unit_scale=True,
                                 apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE", add_leaf_bones=False,
                                 bake_anim=False, path_mode="STRIP")
        print("CRYSTALSET", name, len(me.polygons), tuple(round(d, 2) for d in ob.dimensions))
        bpy.data.objects.remove(ob, do_unlink=True)


bpy.ops.wm.read_factory_settings(use_empty=True)
# 大きな柱
s = Set(1)
s.crystal((0, 0, 0), (0.08, 0.05, 1), 0.55, 4.2, 6)
s.spray((0, 0, 0), 5, 0.08, 0.18, 3, 5, 0.9, 0.4, 50)
s.rubble((0.4, -0.3, 0.05), 0.6)
s.save("SM_CrystalSet_Pillar")
# 群生
s = Set(2)
for i in range(4):
    a = math.radians(90 * i + 20)
    s.crystal((0.25 * math.cos(a), 0.25 * math.sin(a), 0), (0.35 * math.cos(a), 0.35 * math.sin(a), 1), 0.32, 2.4 + 0.4 * i, 6, i % 2)
s.spray((0, 0, 0), 9, 0.1, 0.22, 3, 6, 1.0, 0.35, 55)
s.spray((0, 0, 0), 10, 0.04, 0.08, 2.5, 4.5, 1.8, 0.2, 70)
s.rubble((0, 0, -0.05), 1.1)
s.save("SM_CrystalSet_Cluster")
# 小さな欠片
s = Set(3)
s.spray((0, 0, 0), 14, 0.03, 0.09, 2.5, 5, 1.6, 0.3, 75)
s.rubble((0.3, 0.2, 0), 0.35)
s.rubble((-0.5, -0.3, 0), 0.25)
s.save("SM_CrystalSet_Shards")
# 横倒し
s = Set(4)
s.crystal((-1.6, 0, 0.35), (1, 0.08, 0.12), 0.45, 3.6, 6)
s.crystal((-1.9, 0.1, 0), (0.1, 0, 1), 0.42, 0.55, 6, 1)          # 折れた根元
s.spray((-1.9, 0.1, 0), 5, 0.06, 0.14, 2.5, 4.5, 0.8, 0.3, 45)
s.spray((0.8, 0, 0), 6, 0.04, 0.09, 2.5, 4.5, 1.2, 0.2, 70)
s.rubble((1.9, -0.3, 0.05), 0.5)
s.save("SM_CrystalSet_Fallen")
# 塔の根元の大きな群れ
s = Set(5)
for i in range(6):
    a = math.radians(60 * i + 10)
    d = 1.2 + 0.5 * (i % 2)
    s.crystal((d * math.cos(a), d * math.sin(a), 0.3), (0.45 * math.cos(a), 0.45 * math.sin(a), 1), 0.5 + 0.1 * (i % 3), 4.0 + 1.2 * (i % 3), 6, i % 2)
s.spray((0, 0, 0.3), 16, 0.14, 0.3, 3, 6, 2.6, 0.35, 55)
s.spray((0, 0, 0.1), 18, 0.05, 0.1, 2.5, 4.5, 3.4, 0.2, 70)
for i in range(7):
    a = math.radians(51 * i)
    s.rubble((1.6 * math.cos(a), 1.6 * math.sin(a), 0.1), 1.0)
s.save("SM_CrystalSet_Mound")

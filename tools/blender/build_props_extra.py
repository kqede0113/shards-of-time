# 刻のカケラ: Tripo のクレジットが尽きたぶんを Blender で作る（刻銃セコンド、止まり傘、刻のカケラ）
#   blender.exe -b --python tools/blender/build_props_extra.py
# 出力: Art/Export/Props/*.fbx, Art/Blender/props_extra.blend
import bpy
import bmesh
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Art", "Export", "Props")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)

PAL = {
    "GunMetal": ((0.05, 0.05, 0.06), 0.35, 0.9, None),
    "Brass": ((0.75, 0.55, 0.22), 0.3, 1.0, None),
    "Grip": ((0.18, 0.10, 0.06), 0.7, 0.0, None),
    "Glow": ((1.0, 0.72, 0.30), 0.3, 0.0, (1.0, 0.65, 0.25, 6.0)),
    "Umbrella": ((0.05, 0.06, 0.10), 0.5, 0.0, None),
    "UmbrellaRib": ((0.25, 0.25, 0.28), 0.4, 0.8, None),
    "Rain": ((0.55, 0.70, 0.85), 0.05, 0.0, (0.4, 0.6, 0.9, 1.5)),
    "Shadow": ((0.02, 0.02, 0.03), 0.9, 0.0, None),
    "Crystal": ((1.0, 0.75, 0.35), 0.05, 0.0, (1.0, 0.7, 0.3, 8.0)),
}
MATS = {}


def mat(name):
    if name in MATS:
        return MATS[name]
    col, rough, metal, emis = PAL[name]
    m = bpy.data.materials.new("M_" + name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emis:
        b.inputs["Emission Color"].default_value = (*emis[:3], 1)
        b.inputs["Emission Strength"].default_value = emis[3]
    MATS[name] = m
    return m


class A:
    def __init__(self, name):
        self.name, self.bm, self.mats = name, bmesh.new(), []

    def _t(self, verts, m):
        if m not in self.mats:
            self.mats.append(m)
        i = self.mats.index(m)
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = i

    def box(self, c, s, m, rot=None):
        M = Matrix.Translation(Vector(c))
        if rot:
            M = M @ rot.to_4x4()
        M = M @ Matrix.Diagonal(Vector((*s, 1)))
        self._t(bmesh.ops.create_cube(self.bm, size=1, matrix=M)["verts"], m)

    def cyl(self, c, r1, d, m, segs=16, r2=None, rot=None):
        M = Matrix.Translation(Vector(c))
        if rot:
            M = M @ rot.to_4x4()
        self._t(bmesh.ops.create_cone(self.bm, cap_ends=True, segments=segs, radius1=r1,
                                      radius2=r1 if r2 is None else r2, depth=d, matrix=M)["verts"], m)

    def ico(self, c, r, m, scale=(1, 1, 1), sub=1):
        M = Matrix.Translation(Vector(c)) @ Matrix.Diagonal(Vector((*scale, 1)))
        self._t(bmesh.ops.create_icosphere(self.bm, subdivisions=sub, radius=r, matrix=M)["verts"], m)

    def done(self):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        for n in self.mats:
            me.materials.append(mat(n))
        bpy.context.view_layer.objects.active = ob
        for o in bpy.context.scene.objects:
            o.select_set(o == ob)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project()
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, self.name + ".fbx"), use_selection=True,
                                 apply_unit_scale=True, mesh_smooth_type="FACE", add_leaf_bones=False)
        return ob


RY = lambda d: Matrix.Rotation(math.radians(d), 3, "Y")
RX = lambda d: Matrix.Rotation(math.radians(d), 3, "X")

# --- 刻銃セコンド: barrel along +X, grip down. origin at grip (hand position)
g = A("SM_Weapon_SekondoPistol")
g.box((0.10, 0, 0.06), (0.24, 0.035, 0.05), "GunMetal")            # slide
g.cyl((0.24, 0, 0.065), 0.012, 0.06, "Brass", rot=RY(90))           # muzzle
g.box((0.06, 0, 0.025), (0.14, 0.03, 0.03), "GunMetal")            # frame
g.box((0.0, 0, -0.04), (0.04, 0.03, 0.11), "Grip", rot=RY(-12))     # grip
g.cyl((0.08, 0.019, 0.06), 0.022, 0.004, "Brass", segs=24, rot=RX(90))   # clock dial on the side
g.box((0.08, 0.022, 0.07), (0.003, 0.002, 0.02), "GunMetal")        # second hand (stopped at 59s)
g.box((0.035, 0, 0.0), (0.03, 0.01, 0.03), "GunMetal")              # trigger guard
g.box((0.17, 0, 0.088), (0.01, 0.01, 0.01), "Glow")                 # front sight glow
g.done()

# --- 止まり傘: floating closed-ish umbrella with frozen raindrops. origin at bottom of handle
u = A("SM_Enemy_StoppedUmbrella")
u.cyl((0, 0, 0.75), 0.015, 1.3, "UmbrellaRib", segs=8)              # shaft
u.box((0.05, 0, 0.12), (0.12, 0.03, 0.03), "UmbrellaRib")           # handle hook
u.cyl((0, 0, 1.25), 0.65, 0.45, "Umbrella", segs=8, r2=0.03)        # canopy
for k in range(8):
    a = math.radians(k * 45 + 22.5)
    u.box((0.6 * math.cos(a), 0.6 * math.sin(a), 1.0), (0.02, 0.02, 0.12), "UmbrellaRib")
    for j in range(3):
        u.ico((0.62 * math.cos(a), 0.62 * math.sin(a), 0.85 - j * 0.22), 0.035, "Rain", scale=(1, 1, 1.6))
u.ico((0, 0, 1.0), 0.22, "Shadow", scale=(1, 1, 0.6))                # shadow body under the canopy
u.ico((0.12, -0.12, 1.02), 0.04, "Glow")                             # eyes
u.ico((0.12, 0.12, 1.02), 0.04, "Glow")
u.done()

# --- 刻のカケラ: a small amber crystal shard
c = A("SM_Kakera")
c.cyl((0, 0, 0.06), 0.035, 0.12, "Crystal", segs=6, r2=0.0)
c.cyl((0, 0, -0.03), 0.035, 0.06, "Crystal", segs=6, r2=0.0, rot=RX(180))
c.done()

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "Art", "Blender", "props_extra.blend"))
print("EXTRA_DONE", [o.name for o in bpy.context.scene.objects])

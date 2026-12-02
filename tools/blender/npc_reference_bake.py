# 現代の NPC の色を、その人の参照画像（正面）から焼き込む（r19。Tripo のクレジット切れで、参照画像から 3D を作り直せないための代わり）
#   体は未来の同じ人（骨入り）を使い、正面を向いた面に参照画像を正面から投影して、今の色テクスチャ（UV）へ焼く。
#   横・後ろを向いた面と、参照画像の背景の所は元の色のまま（境目はなめらかに混ぜる）
# 使い方: blender -b --factory-startup --python tools/blender/npc_reference_bake.py -- <src.blend> <透明化した参照.png> <出力の色.png> <+Y|-Y> x0 y0 x1 y1 W H <元の色.jpg>
import sys

import bmesh
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
# 参照画像の背景を透明にした RGBA と、人の外接矩形は、外の Python（tools/textures/npc_ref_alpha.py）で先に作っておく
src, ref_rgba, out, front = argv[0], argv[1], argv[2], argv[3]
x0, y0, x1, y1, W, H = [int(v) for v in argv[4:10]]
color_path = argv[10]   # 元の色テクスチャ（UE 用に書き出した _tex/..._Color.jpg）。.blend の中の参照は切れていることがある
sgn = 1.0 if front == "+Y" else -1.0

bpy.ops.wm.open_mainfile(filepath=src)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.parent == arm]
pts = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
mnx, mxx = min(p.x for p in pts), max(p.x for p in pts)
mnz, mxz = min(p.z for p in pts), max(p.z for p in pts)
refimg = bpy.data.images.load(ref_rgba)
refblur = bpy.data.images.load(ref_rgba.replace(".png", "_blur.png"))
# 画像の v は下から（Blender の UV）。人の範囲を体の範囲に合わせる
u0, u1 = x0 / W, x1 / W
v0, v1 = 1 - y1 / H, 1 - y0 / H
target = None
for m in meshes:
    me = m.data
    bm = bmesh.new()
    bm.from_mesh(me)
    proj = bm.loops.layers.uv.get("Proj") or bm.loops.layers.uv.new("Proj")
    projb = bm.loops.layers.uv.get("ProjBack") or bm.loops.layers.uv.new("ProjBack")
    Mw = m.matrix_world
    for f in bm.faces:
        for lp in f.loops:
            w = Mw @ lp.vert.co
            tx = (w.x - mnx) / (mxx - mnx)
            if sgn > 0:
                tx = 1 - tx   # 正面が +Y なら、正面から見た右（画像の右）は -X
            tz = (w.z - mnz) / (mxz - mnz)
            lp[proj].uv = (u0 + tx * (u1 - u0), v0 + tz * (v1 - v0))
            lp[projb].uv = (u0 + (1 - tx) * (u1 - u0), v0 + tz * (v1 - v0))   # 後ろから見ると左右が逆
    bm.to_mesh(me)
    bm.free()
    # 焼き込み用のマテリアル（元の色テクスチャ × 正面の向き × 参照の不透明）
    for slot in m.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and "Color" in n.image.name), None) or \
            next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image), None)
        if tex is None:
            continue
        tex.image = bpy.data.images.load(color_path, check_existing=True)
        if target is None:
            iw, ih = tex.image.size
            target = bpy.data.images.new("BakeTarget", iw, ih)
        uvmap = nt.nodes.new("ShaderNodeUVMap")
        uvmap.uv_map = me.uv_layers[0].name
        nt.links.new(uvmap.outputs["UV"], tex.inputs["Vector"])
        pr = nt.nodes.new("ShaderNodeUVMap")
        pr.uv_map = "Proj"
        rt = nt.nodes.new("ShaderNodeTexImage")
        rt.image = refimg
        rt.extension = "CLIP"
        nt.links.new(pr.outputs["UV"], rt.inputs["Vector"])
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = sgn
        nt.links.new(sep.outputs["Y"], mul.inputs[0])
        rng = nt.nodes.new("ShaderNodeMapRange")
        rng.inputs["From Min"].default_value = 0.15
        rng.inputs["From Max"].default_value = 0.55
        nt.links.new(mul.outputs["Value"], rng.inputs["Value"])
        fac = nt.nodes.new("ShaderNodeMath")
        fac.operation = "MULTIPLY"
        nt.links.new(rng.outputs["Result"], fac.inputs[0])
        nt.links.new(rt.outputs["Alpha"], fac.inputs[1])
        # 後ろ: ぼかした参照の色（頭の 85% より上は除く。髪は Hair スロットで染める）
        prb = nt.nodes.new("ShaderNodeUVMap")
        prb.uv_map = "ProjBack"
        rb = nt.nodes.new("ShaderNodeTexImage")
        rb.image = refblur
        rb.extension = "CLIP"
        nt.links.new(prb.outputs["UV"], rb.inputs["Vector"])
        mulb = nt.nodes.new("ShaderNodeMath")
        mulb.operation = "MULTIPLY"
        mulb.inputs[1].default_value = -sgn
        nt.links.new(sep.outputs["Y"], mulb.inputs[0])
        rngb = nt.nodes.new("ShaderNodeMapRange")
        rngb.inputs["From Min"].default_value = -0.2
        rngb.inputs["From Max"].default_value = 0.3
        nt.links.new(mulb.outputs["Value"], rngb.inputs["Value"])
        pos = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Position"], pos.inputs["Vector"])
        head = nt.nodes.new("ShaderNodeMapRange")
        head.inputs["From Min"].default_value = mnz + 0.83 * (mxz - mnz)
        head.inputs["From Max"].default_value = mnz + 0.86 * (mxz - mnz)
        head.inputs["To Min"].default_value = 1.0
        head.inputs["To Max"].default_value = 0.0
        nt.links.new(pos.outputs["Z"], head.inputs["Value"])
        facb = nt.nodes.new("ShaderNodeMath")
        facb.operation = "MULTIPLY"
        nt.links.new(rngb.outputs["Result"], facb.inputs[0])
        nt.links.new(rb.outputs["Alpha"], facb.inputs[1])
        facb2 = nt.nodes.new("ShaderNodeMath")
        facb2.operation = "MULTIPLY"
        nt.links.new(facb.outputs["Value"], facb2.inputs[0])
        nt.links.new(head.outputs["Result"], facb2.inputs[1])
        mixb = nt.nodes.new("ShaderNodeMixRGB")
        nt.links.new(facb2.outputs["Value"], mixb.inputs["Fac"])
        nt.links.new(tex.outputs["Color"], mixb.inputs["Color1"])
        nt.links.new(rb.outputs["Color"], mixb.inputs["Color2"])
        mix = nt.nodes.new("ShaderNodeMixRGB")
        nt.links.new(fac.outputs["Value"], mix.inputs["Fac"])
        nt.links.new(mixb.outputs["Color"], mix.inputs["Color1"])
        nt.links.new(rt.outputs["Color"], mix.inputs["Color2"])
        em = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(mix.outputs["Color"], em.inputs["Color"])
        outn = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        nt.links.new(em.outputs["Emission"], outn.inputs["Surface"])
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = target
        nt.nodes.active = tn
    me.uv_layers.active = me.uv_layers[0]
sc = bpy.context.scene
sc.render.engine = "CYCLES"
try:
    sc.cycles.device = "GPU"
except Exception:
    pass
sc.cycles.samples = 1
bpy.ops.object.select_all(action="DESELECT")
for m in meshes:
    m.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.bake(type="EMIT", margin=4)
target.filepath_raw = out
target.file_format = "JPEG" if out.lower().endswith(".jpg") else "PNG"
target.save()
print("BAKED", out, target.size[0], "x", target.size[1], "front", front, "ref bbox", (x0, y0, x1, y1))

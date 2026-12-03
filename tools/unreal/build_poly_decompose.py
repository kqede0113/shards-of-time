# r23: ポリゴン分解エフェクト NS_PolyDecompose を組み立てる（毎回作り直す）
#   手法（参考: heyyocg.link の「UE5 ポリゴン分解」。UE5 はジオメトリシェーダーが使えないので Niagara で）:
#     - 元のメッシュの表面から三角形の破片（SM_PolyShard）を User.Count 個、Static Mesh Location で取る。
#       取った位置・法線・向きを「帰る場所」(Particles.Home / Dir / BaseQ) としてパーティクルに覚えさせる
#     - 毎コマ、変位 D（0 = 表面にぴったり、1 = 飛び散った）から位置・大きさ・回転・光り方を HLSL の式で直接決める
#       （力や速度の積分を使わないので、同じ式を逆に流せば元の形に戻る）
#     - User.Mode 0 = 分解（D: 0 → 1）、1 = 復元（D: 1 → 0）。粒ごとに少しずつ遅らせる（Rnd × 0.3）
#     - 色: D が 0 のとき User.BaseColor（元の面の色に寄せる）、飛ぶあいだは User.GlowColor で結晶のように光る（A = 光る強さ、M_PolyShard）
#   呼び出し口: BPFL ではなく、Niagara の User 変数（SourceMesh / Mode / Count / Duration / Spread / Lift / ShardSize / BaseColor / GlowColor）
#     BP からは「Spawn System at Location」→「Set Niagara Variable」系で値を入れ、
#     NiagaraFunctionLibrary.OverrideSystemUserVariableStaticMeshComponent(comp, "SourceMesh", 元のメッシュのコンポーネント) で元の形を渡す
#   MCP の NiagaraToolset_System を、エディタの外から呼ぶ（tools/unreal/mcp_call.py）。エディタの中の Python から asyncio で呼ぶと固まった
# リポジトリ直下で（エディタを起動し、MCP サーバーを立てておく。PIE は止めておく）: python tools/unreal/build_poly_decompose.py
#   作り直すときは、エディタを閉じて Content/ShardsOfTime/FX/NS_PolyDecompose.uasset を消してから
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp_call import Mcp  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
M = Mcp()

T = "NiagaraToolsets.NiagaraToolset_System"
PATH = "/Game/ShardsOfTime/FX"
NAME = "NS_PolyDecompose"
SYS = {"refPath": "%s/%s.%s" % (PATH, NAME, NAME)}
EM = "Shards"
LOG = os.path.join(REPO, "Saved", "build_poly_decompose.txt")
log = []


def call(tool, inp, ok_fail=False):
    try:
        r = M.tool(T, tool, inp)
        log.append("OK   %s" % tool)
        return r
    except Exception as e:
        log.append("FAIL %s: %s" % (tool, str(e)[:1500]))
        if not ok_fail:
            raise
        return None


def ref(script="", module="", inp=None, renderer=-1, emitter=EM):
    return {"system": SYS, "emitterName": emitter, "scriptName": script, "moduleName": module,
            "rendererIndex": renderer, "inputNameStack": [inp] if inp else []}


def ty(path):
    return {"classStructOrEnum": {"refPath": path}}


F, I, LC, V3, Q, POS = ("/Script/Niagara.NiagaraFloat", "/Script/Niagara.NiagaraInt32", "/Script/CoreUObject.LinearColor",
                        "/Script/CoreUObject.Vector3f", "/Script/CoreUObject.Quat4f", "/Script/Niagara.NiagaraPosition")


def val(struct, value):
    return {"struct": {"refPath": struct}, "value": value}


def link(name, typ):
    return val("/Script/NiagaraEditor.NiagaraExt_StackInputData_Linked", {"linkedVariable": {"name": name, "type": ty(typ)}})


def hlsl(expr):
    return val("/Script/NiagaraEditor.NiagaraExt_StackInputData_HlslExpression", {"hlslExpression": expr})


def enum(enum_path, name, disp):
    return val("/Script/NiagaraEditor.NiagaraExt_StackInputData_Enum", {"enum": {"refPath": enum_path}, "enumName": name, "displayName": disp})


def set_input(script, module, inp, data, ok_fail=False):
    return call("SetStackInputData", {"stackInputRef": ref(script, module, inp), "inputData": data}, ok_fail)


ZERO = {F: {"value": 0.0}, I: {"value": 0}, LC: {"r": 0, "g": 0, "b": 0, "a": 0}, V3: {"x": 0, "y": 0, "z": 0},
        Q: {"x": 0, "y": 0, "z": 0, "w": 1}, POS: {"x": 0, "y": 0, "z": 0}}


def set_params(script, entries):
    """SetParameters を足し（型どおりの 0 を入れる）、そのあと各項目を HLSL の式にする"""
    r = call("AddSetParametersModule", {"moduleLocationRef": ref(script), "parameters": [
        {"variable": {"name": n, "type": ty(t)}, "defaultValue": val(t, ZERO[t])} for n, t, _ in entries]})
    mod = r["returnValue"]["moduleName"]
    log.append("  set parameters module: %s" % mod)
    for n, t, expr in entries:
        set_input(script, mod, n, hlsl(expr))
    return mod


try:
    # 1. 作り直し（テンプレートのエミッタを外し、メッシュ用の UpwardMeshBurst から Shards を足す）
    P = "%s/%s" % (PATH, NAME)
    if os.path.exists(os.path.join(REPO, "Content", "ShardsOfTime", "FX", NAME + ".uasset")):
        # 同じセッションで消して作り直すと、削除の ensure が失敗したあとモジュールの削除でエディタが固まった（2026-12-03）。
        # 作り直すときは、エディタを閉じて Content/ShardsOfTime/FX/NS_PolyDecompose.uasset を消してから流す
        raise RuntimeError("NS_PolyDecompose がもうある。エディタを閉じてアセットを消してから流す")
    call("CreateNiagaraSystem", {"assetName": NAME, "assetPath": PATH,
                                 "templateSystem": {"refPath": "/Niagara/DefaultAssets/Templates/Systems/DirectionalBurst.DirectionalBurst"}})
    summ = call("GetSystemSummary", {"system": SYS})["returnValue"]
    for e in summ["emitters"]:
        call("RemoveEmitter", {"emitterToRemove": ref(emitter=e["emitterName"])})
    call("AddEmitter", {"system": SYS, "templateEmitter": {"refPath": "/Niagara/DefaultAssets/Templates/Emitters/UpwardMeshBurst.UpwardMeshBurst"},
                        "emitterName": EM})

    # 2. 呼び出し口（User 変数）
    def uv(name, typ, value, desc):
        return {"name": name, "type": ty(typ), "defaultValue": val(typ, value), "description": desc}
    sm_di = {"dataInterfaceClass": {"refPath": "/Script/Niagara.NiagaraDataInterfaceStaticMesh"}}
    call("AddUserVariables", {"system": SYS, "variablesToAdd": [
        uv("User.Mode", F, {"value": 0.0}, "0 = 分解（表面 → 飛び散る）、1 = 復元（飛び散った所 → 表面）"),
        uv("User.Count", I, {"value": 600}, "破片の数"),
        uv("User.Duration", F, {"value": 1.4}, "かかる秒数"),
        uv("User.Spread", F, {"value": 160.0}, "飛び散る距離（cm）"),
        uv("User.Lift", F, {"value": 90.0}, "上へ浮く量（cm）"),
        uv("User.ShardSize", F, {"value": 12.0}, "破片の一辺（cm）"),
        uv("User.BaseColor", LC, {"r": 0.25, "g": 0.26, "b": 0.30, "a": 1.0}, "表面にいるときの色"),
        uv("User.GlowColor", LC, {"r": 0.35, "g": 1.4, "b": 2.2, "a": 1.0}, "飛ぶあいだの結晶の光"),
    ]})
    call("AddUserVariables", {"system": SYS, "variablesToAdd": [
        {"name": "User.SourceMesh", "type": ty("/Script/Niagara.NiagaraDataInterfaceStaticMesh"),
         "defaultValue": {"struct": {"refPath": "/Script/NiagaraEditor.NiagaraExt_VariableValue_DataInterface"}, "value": sm_di},
         "description": "分解・復元する元のメッシュ（OverrideSystemUserVariableStaticMeshComponent で渡す）"}]}, ok_fail=True)

    # 3. エミッタ: GPU、固定の範囲
    call("SetEmitterData", {"emitter": ref(), "emitterData": {"propertyValues": json.dumps({
        "SimTarget": "GPUComputeSim", "CalculateBoundsMode": "Fixed", "bLocalSpace": False,
        "FixedBounds": {"min": {"x": -2500, "y": -2500, "z": -2500}, "max": {"x": 2500, "y": 2500, "z": 2500}, "isValid": True}})}})

    # 4. 生む数・寿命・色
    set_input("EmitterUpdateScript", "SpawnBurst_Instantaneous", "Spawn Count", link("User.Count", I))
    set_input("ParticleSpawnScript", "InitializeParticle", "Lifetime Mode", enum("/Niagara/Enums/ENiagara_LifetimeMode.ENiagara_LifetimeMode", "ENiagara_LifetimeMode::NewEnumerator0", "Direct Set"), ok_fail=True)
    set_input("ParticleSpawnScript", "InitializeParticle", "Lifetime", link("User.Duration", F), ok_fail=True)
    set_input("ParticleSpawnScript", "InitializeParticle", "Color", link("User.BaseColor", LC))

    # 5. 使わない動き（速度・重力・抵抗・色や大きさの自動変化・向きの更新・力の積分）を外す
    for s, m in (("ParticleSpawnScript", "AddVelocity"), ("ParticleSpawnScript", "InitialMeshOrientation"),
                 ("ParticleUpdateScript", "GravityForce"), ("ParticleUpdateScript", "Drag"), ("ParticleUpdateScript", "ScaleColor"),
                 ("ParticleUpdateScript", "ScaleMeshSize"), ("ParticleUpdateScript", "UpdateMeshOrientation"),
                 ("ParticleUpdateScript", "SolveForcesAndVelocity")):
        call("RemoveModule", {"moduleToRemove": ref(s, m)}, ok_fail=True)

    # 6. 表面から取る（Static Mesh Location）。元のメッシュは User.SourceMesh
    top = call("AddModule", {"moduleLocationRef": ref("ParticleSpawnScript"),
                             "moduleAsset": {"refPath": "/Niagara/Modules/Spawn/Location/StaticMeshLocation.StaticMeshLocation"}})
    sml = top["returnValue"]["moduleName"]
    log.append("  static mesh location module: %s" % sml)
    set_input("ParticleSpawnScript", sml, "Static Mesh", link("User.SourceMesh", "/Script/Niagara.NiagaraDataInterfaceStaticMesh"))

    # 7. 帰る場所を覚える（生まれるとき）
    HASH = "frac(sin(dot(Particles.Position, float3(12.9898, 78.233, 37.719))) * 43758.5453)"
    set_params("ParticleSpawnScript", [
        ("Particles.Home", POS, "Particles.Position"),
        ("Particles.Rnd", F, HASH),
        # 法線は、取った向き（MeshOrientation）で +Z を回して出す（式の中では Particles.Module.SampledNormal の「Module.」が読み替えられて見つからない）
        ("Particles.Dir", V3, "normalize((float3(0, 0, 1) + 2.0 * cross(Particles.MeshOrientation.xyz, cross(Particles.MeshOrientation.xyz, float3(0, 0, 1)) + Particles.MeshOrientation.w * float3(0, 0, 1))) * 0.8 + (frac(Particles.Position.zxy * 0.0731 + float3(0.13, 0.57, 0.91)) - 0.5) * 1.6 + float3(0, 0, 0.25))"),
        ("Particles.BaseQ", Q, "Particles.MeshOrientation"),
    ])

    # 8. 毎コマ: 変位 D から位置・大きさ・回転・色を決める
    set_params("ParticleUpdateScript", [
        ("Particles.Tt", F, "saturate((Particles.NormalizedAge - Particles.Rnd * 0.3) / 0.7)"),
        ("Particles.D", F, "lerp(Particles.Tt * Particles.Tt * (3.0 - 2.0 * Particles.Tt), 1.0 - Particles.Tt * Particles.Tt * (3.0 - 2.0 * Particles.Tt), step(0.5, User.Mode))"),
        ("Particles.Position", POS, "Particles.Home + Particles.Dir * User.Spread * Particles.D + float3(0, 0, 1) * User.Lift * Particles.D * Particles.D"),
        ("Particles.Scale", V3, "(User.ShardSize / 10.0) * (1.0 - 0.55 * Particles.D) * (1.0 - smoothstep(0.85, 1.0, Particles.NormalizedAge) * (1.0 - step(0.5, User.Mode))) * float3(1, 1, 1)"),
        ("Particles.SpinQ", Q, "float4(Particles.Dir * sin(Particles.D * (1.5 + Particles.Rnd * 4.0)), cos(Particles.D * (1.5 + Particles.Rnd * 4.0)))"),
        ("Particles.MeshOrientation", Q, "float4(Particles.BaseQ.w * Particles.SpinQ.xyz + Particles.SpinQ.w * Particles.BaseQ.xyz + cross(Particles.BaseQ.xyz, Particles.SpinQ.xyz), "
         "Particles.BaseQ.w * Particles.SpinQ.w - dot(Particles.BaseQ.xyz, Particles.SpinQ.xyz))"),
        ("Particles.Color", LC, "float4(lerp(User.BaseColor.rgb, User.GlowColor.rgb, saturate(Particles.D * 2.5)), saturate(Particles.D * 4.0) * (1.0 - 0.4 * Particles.D))"),
    ])

    # 9. 描き方: 三角形の破片
    rd = call("GetRendererData", {"rendererRef": ref(renderer=0)}, ok_fail=True)
    meshes = json.loads(rd["returnValue"]["propertyValues"])["Meshes"][:1] if rd else [{}]
    meshes[0]["mesh"] = {"refPath": "/Game/ShardsOfTime/FX/SM_PolyShard.SM_PolyShard"}
    call("SetRendererData", {"renderer": ref(renderer=0), "rendererData": {"propertyValues": json.dumps({"Meshes": meshes})}})

    st = call("GetSystemCompileState", {"system": SYS}, ok_fail=True)
    log.append("compile: %s" % json.dumps(st, ensure_ascii=False, default=str)[:2500])
    iss = call("GetStackIssues", {"system": SYS}, ok_fail=True)
    log.append("issues: %s" % json.dumps(iss, ensure_ascii=False, default=str)[:4000])
    with open(os.path.join(REPO, "Saved", "save_ns.py"), "w") as f:
        f.write("import unreal\nprint('SAVED', unreal.EditorAssetLibrary.save_asset('%s', False))\n" % P)
    log.append(subprocess.run([sys.executable, os.path.join(REPO, "tools", "unreal", "run_in_editor.py"), os.path.join(REPO, "Saved", "save_ns.py")],
                              capture_output=True, text=True, encoding="utf-8", errors="replace").stdout[-300:])
except Exception as e:
    log.append("STOP %s" % e)
open(LOG, "w", encoding="utf-8").write("\n".join(log))

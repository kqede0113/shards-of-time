# 雨と「止まった粒子」のエフェクト NS_Weather を組み立てる（2026-12-03、心情と天気 docs/イベントムービー.md）
#   1 つの GPU エミッタ（Drops）で、降る雨と、宙で止まった雨粒・塵の両方を出す
#     - 生む場所: システムの位置を中心にした箱（User.Box）。システムはカメラについていく（BP_MoodWeather / シーケンスが動かす）
#     - User.Rate（毎秒の数）、User.Frozen（0 降る / 1 止まる）、User.FallSpeed（cm/s）、User.Wind、User.DropColor（A = 濃さ）
#     - 降るとき: 縦の細い筋（長さは速さに比例）。止まるとき: 丸い粒（User.FrozenSize）で、かすかにまたたく。寿命も長くする
#     - 速さは毎コマ式で決める（重力の積分を使わない）ので、止める・また降らせるがすぐ効く
#   MCP の NiagaraToolset_System を、エディタの外から呼ぶ（tools/unreal/mcp_call.py）
# リポジトリ直下で（エディタを起動し、MCP サーバーを立てておく。PIE は止めておく）: python tools/unreal/build_weather_fx.py
#   作り直すときは、エディタを閉じて Content/ShardsOfTime/FX/NS_Weather.uasset を消してから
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
NAME = "NS_Weather"
SYS = {"refPath": "%s/%s.%s" % (PATH, NAME, NAME)}
EM = "Drops"
LOG = os.path.join(REPO, "Saved", "build_weather_fx.txt")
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


F, V3, LC, POS, V2 = ("/Script/Niagara.NiagaraFloat", "/Script/CoreUObject.Vector3f", "/Script/CoreUObject.LinearColor",
                      "/Script/Niagara.NiagaraPosition", "/Script/CoreUObject.Vector2f")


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


ZERO = {F: {"value": 0.0}, V3: {"x": 0, "y": 0, "z": 0}, LC: {"r": 0, "g": 0, "b": 0, "a": 0}, POS: {"x": 0, "y": 0, "z": 0}, V2: {"x": 0, "y": 0}}


def set_params(script, entries):
    r = call("AddSetParametersModule", {"moduleLocationRef": ref(script), "parameters": [
        {"variable": {"name": n, "type": ty(t)}, "defaultValue": val(t, ZERO[t])} for n, t, _ in entries]})
    mod = r["returnValue"]["moduleName"]
    log.append("  set parameters module: %s" % mod)
    for n, t, expr in entries:
        set_input(script, mod, n, hlsl(expr))
    return mod


try:
    if os.path.exists(os.path.join(REPO, "Content", "ShardsOfTime", "FX", NAME + ".uasset")):
        raise RuntimeError("NS_Weather がもうある。エディタを閉じてアセットを消してから流す")
    call("CreateNiagaraSystem", {"assetName": NAME, "assetPath": PATH,
                                 "templateSystem": {"refPath": "/Niagara/DefaultAssets/Templates/Systems/DirectionalBurst.DirectionalBurst"}})
    summ = call("GetSystemSummary", {"system": SYS})["returnValue"]
    for e in summ["emitters"]:
        call("RemoveEmitter", {"emitterToRemove": ref(emitter=e["emitterName"])})
    call("AddEmitter", {"system": SYS, "templateEmitter": {"refPath": "/Niagara/DefaultAssets/Templates/Emitters/Fountain.Fountain"}, "emitterName": EM})
    summ = call("GetSystemSummary", {"system": SYS})["returnValue"]
    log.append("summary after add: %s" % json.dumps(summ, ensure_ascii=False)[:3000])

    def uv(name, typ, value, desc):
        return {"name": name, "type": ty(typ), "defaultValue": val(typ, value), "description": desc}
    call("AddUserVariables", {"system": SYS, "variablesToAdd": [
        uv("User.Rate", F, {"value": 0.0}, "毎秒いくつ生むか（雨の強さ）"),
        uv("User.Frozen", F, {"value": 0.0}, "0 = 降る、1 = 宙で止まる（止まった時間）"),
        uv("User.FallSpeed", F, {"value": 900.0}, "落ちる速さ（cm/s）"),
        uv("User.Box", V3, {"x": 3000.0, "y": 3000.0, "z": 1600.0}, "生む箱の大きさ（cm、中心はシステムの位置）"),
        uv("User.Wind", V3, {"x": 60.0, "y": 20.0, "z": 0.0}, "風で流れる速さ（cm/s）"),
        uv("User.DropColor", LC, {"r": 0.62, "g": 0.68, "b": 0.75, "a": 0.32}, "粒の色（A = 濃さ）"),
        uv("User.DropWidth", F, {"value": 0.22}, "降るときの筋の太さ（cm）"),
        uv("User.FrozenSize", F, {"value": 0.8}, "止まったときの粒の大きさ（cm）"),
    ]})

    # システムのテンプレート（DirectionalBurst）は「1 秒で 1 回だけ」なので、ずっと続ける（Infinite）にする
    call("SetStackInputData", {"stackInputRef": ref("SystemUpdateScript", "SystemState", "Loop Behavior", emitter=""),
                               "inputData": enum("/Niagara/Enums/ENiagara_EmitterStateOptions.ENiagara_EmitterStateOptions", "ENiagara_EmitterStateOptions::NewEnumerator0", "Infinite")})
    call("SetEmitterData", {"emitter": ref(), "emitterData": {"propertyValues": json.dumps({
        "SimTarget": "GPUComputeSim", "CalculateBoundsMode": "Fixed", "bLocalSpace": False,
        "FixedBounds": {"min": {"x": -6000, "y": -6000, "z": -4000}, "max": {"x": 6000, "y": 6000, "z": 4000}, "isValid": True}})}})

    set_input("EmitterUpdateScript", "SpawnRate", "SpawnRate", link("User.Rate", F), ok_fail=True)
    set_input("ParticleSpawnScript", "InitializeParticle", "Lifetime Mode", enum("/Niagara/Enums/ENiagara_LifetimeMode.ENiagara_LifetimeMode", "ENiagara_LifetimeMode::NewEnumerator0", "Direct Set"), ok_fail=True)
    set_input("ParticleSpawnScript", "InitializeParticle", "Lifetime", hlsl("lerp(User.Box.z / max(User.FallSpeed, 1.0) * 1.3, 14.0, User.Frozen)"), ok_fail=True)
    set_input("ParticleSpawnScript", "InitializeParticle", "Color", link("User.DropColor", LC), ok_fail=True)

    for s, m in (("ParticleSpawnScript", "AddVelocity"), ("ParticleSpawnScript", "AddVelocityInCone"), ("ParticleSpawnScript", "SphereLocation"), ("ParticleSpawnScript", "ShapeLocation"),
                 ("ParticleUpdateScript", "GravityForce"), ("ParticleUpdateScript", "Drag"), ("ParticleUpdateScript", "ScaleColor"),
                 ("ParticleUpdateScript", "ScaleSpriteSize"), ("ParticleUpdateScript", "ScaleSpriteSizeBySpeed")):
        call("RemoveModule", {"moduleToRemove": ref(s, m)}, ok_fail=True)

    top = call("AddModule", {"moduleLocationRef": ref("ParticleSpawnScript"),
                             "moduleAsset": {"refPath": "/Niagara/Modules/Spawn/Location/BoxLocation.BoxLocation"}})
    box = top["returnValue"]["moduleName"]
    log.append("  box location module: %s" % box)
    set_input("ParticleSpawnScript", box, "Box Size", link("User.Box", V3), ok_fail=True)

    HASH = "frac(sin(dot(Particles.Position, float3(12.9898, 78.233, 37.719))) * 43758.5453)"
    set_params("ParticleSpawnScript", [("Particles.Rnd", F, HASH)])
    set_params("ParticleUpdateScript", [
        ("Particles.Velocity", V3, "float3(User.Wind.x, User.Wind.y, -User.FallSpeed * (0.85 + 0.3 * Particles.Rnd)) * (1.0 - User.Frozen)"),
        ("Particles.SpriteSize", V2, "float2(lerp(User.DropWidth, User.FrozenSize, User.Frozen), lerp(User.FallSpeed * 0.032 + 2.0, User.FrozenSize, User.Frozen))"),
        ("Particles.SpriteAlignment", V3, "normalize(float3(User.Wind.x * 0.0012, User.Wind.y * 0.0012, 1.0))"),
        ("Particles.SpriteRotation", F, "0.0"),   # テンプレートは向きがばらばら。筋は縦にそろえる
        ("Particles.Color", LC, "float4(User.DropColor.rgb, User.DropColor.a * saturate(Particles.NormalizedAge * 10.0) * saturate((1.0 - Particles.NormalizedAge) * 10.0) * lerp(1.0, 0.7 + 0.3 * sin(Engine.Time * 1.7 + Particles.Rnd * 6.283), User.Frozen))"),
    ])

    rd = call("GetRendererData", {"rendererRef": ref(renderer=0)}, ok_fail=True)
    log.append("renderer before: %s" % (json.dumps(rd, ensure_ascii=False)[:1500] if rd else None))
    call("SetRendererData", {"renderer": ref(renderer=0), "rendererData": {"propertyValues": json.dumps({
        "Material": {"refPath": "/Game/ShardsOfTime/FX/M_WeatherDrop.M_WeatherDrop"},
        "Alignment": "CustomAlignment", "FacingMode": "FaceCameraPosition"})}}, ok_fail=True)

    st = call("GetSystemCompileState", {"system": SYS}, ok_fail=True)
    log.append("compile: %s" % json.dumps(st, ensure_ascii=False, default=str)[:2500])
    iss = call("GetStackIssues", {"system": SYS}, ok_fail=True)
    log.append("issues: %s" % json.dumps(iss, ensure_ascii=False, default=str)[:4000])
    with open(os.path.join(REPO, "Saved", "save_ns.py"), "w") as f:
        f.write("import unreal\nprint('SAVED', unreal.EditorAssetLibrary.save_asset('%s/%s', False))\n" % (PATH, NAME))
    log.append(subprocess.run([sys.executable, os.path.join(REPO, "tools", "unreal", "run_in_editor.py"), os.path.join(REPO, "Saved", "save_ns.py")],
                              capture_output=True, text=True, encoding="utf-8", errors="replace").stdout[-300:])
except Exception as e:
    log.append("STOP %s" % e)
open(LOG, "w", encoding="utf-8").write("\n".join(log))

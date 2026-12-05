# 剣が当たった瞬間のエフェクト NS_HitSpark を組み立てる（2026-12-05、戦闘の手触り）
#   1 回だけはじける GPU エミッタ 1 つ: 細い光の筋（刻のカケラの色）が、刃の振りの向き（User.Dir）を中心に扇に散って、0.12〜0.3 秒で消える
#     - User.Color（A = 明るさの倍率）、User.Dir（散る向き。BP_Kaede が「敵 → 外」と振りの向きから決める）、User.Count（数）
#   どこかの作品の当たりの形を写したものではない。カケラの色の細い筋だけで作る
#   MCP の NiagaraToolset_System を、エディタの外から呼ぶ（tools/unreal/mcp_call.py。作りは build_weather_fx.py と同じ）
# リポジトリ直下で（エディタを起動し、MCP サーバーを立てておく。PIE は止めておく）: python tools/unreal/build_hit_fx.py
#   作り直すときは、エディタで NS_HitSpark を消してから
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
NAME = "NS_HitSpark"
SYS = {"refPath": "%s/%s.%s" % (PATH, NAME, NAME)}
EM = "Sparks"
LOG = os.path.join(REPO, "Saved", "build_hit_fx.txt")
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


F, I32, V3, LC, V2 = ("/Script/Niagara.NiagaraFloat", "/Script/Niagara.NiagaraInt32", "/Script/CoreUObject.Vector3f",
                      "/Script/CoreUObject.LinearColor", "/Script/CoreUObject.Vector2f")
ZERO = {F: {"value": 0.0}, I32: {"value": 0}, V3: {"x": 0, "y": 0, "z": 0}, LC: {"r": 0, "g": 0, "b": 0, "a": 0}, V2: {"x": 0, "y": 0}}


def val(struct, value):
    return {"struct": {"refPath": struct}, "value": value}


def link(name, typ):
    return val("/Script/NiagaraEditor.NiagaraExt_StackInputData_Linked", {"linkedVariable": {"name": name, "type": ty(typ)}})


def hlsl(expr):
    return val("/Script/NiagaraEditor.NiagaraExt_StackInputData_HlslExpression", {"hlslExpression": expr})


def set_input(script, module, inp, data, ok_fail=False):
    return call("SetStackInputData", {"stackInputRef": ref(script, module, inp), "inputData": data}, ok_fail)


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
        raise RuntimeError("NS_HitSpark がもうある。エディタで消してから流す")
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
        uv("User.Color", LC, {"r": 1.0, "g": 0.78, "b": 0.45, "a": 6.0}, "筋の色（A = 明るさの倍率）。時代ごとに BP_Kaede が変える"),
        uv("User.Dir", V3, {"x": 1.0, "y": 0.0, "z": 0.0}, "散る向き（ワールド。長さ 1）"),
        uv("User.Count", I32, {"value": 30}, "筋の数"),
        uv("User.Speed", F, {"value": 900.0}, "散る速さ（cm/s）"),
    ]})

    # 1 回はじけて、粒がなくなったら終わる（システムのテンプレートは 1 秒で終わる設定のまま）
    call("SetEmitterData", {"emitter": ref(), "emitterData": {"propertyValues": json.dumps({
        "SimTarget": "GPUComputeSim", "CalculateBoundsMode": "Fixed", "bLocalSpace": False,
        "FixedBounds": {"min": {"x": -400, "y": -400, "z": -400}, "max": {"x": 400, "y": 400, "z": 400}, "isValid": True}})}})

    # 生み方: 続けて生む（SpawnRate）をやめ、1 回だけまとめて（SpawnBurstInstantaneous）
    call("RemoveModule", {"moduleToRemove": ref("EmitterUpdateScript", "SpawnRate")}, ok_fail=True)
    b = call("AddModule", {"moduleLocationRef": ref("EmitterUpdateScript"),
                           "moduleAsset": {"refPath": "/Niagara/Modules/Emitter/SpawnBurst_Instantaneous.SpawnBurst_Instantaneous"}}, ok_fail=True)
    if b:
        bm = b["returnValue"]["moduleName"]
        set_input("EmitterUpdateScript", bm, "Spawn Count", link("User.Count", I32), ok_fail=True)

    for s, m in (("ParticleSpawnScript", "AddVelocity"), ("ParticleSpawnScript", "AddVelocityInCone"), ("ParticleSpawnScript", "SphereLocation"),
                 ("ParticleSpawnScript", "ShapeLocation"), ("ParticleUpdateScript", "GravityForce"), ("ParticleUpdateScript", "Drag"),
                 ("ParticleUpdateScript", "ScaleColor"), ("ParticleUpdateScript", "ScaleSpriteSize"), ("ParticleUpdateScript", "ScaleSpriteSizeBySpeed")):
        call("RemoveModule", {"moduleToRemove": ref(s, m)}, ok_fail=True)

    HASH1 = "frac(sin(float(Particles.ID.Index) * 12.9898 + 4.1) * 43758.5453)"
    HASH2 = "frac(sin(float(Particles.ID.Index) * 78.233 + 1.7) * 24634.6345)"
    HASH3 = "frac(sin(float(Particles.ID.Index) * 37.719 + 9.3) * 12345.6789)"
    set_params("ParticleSpawnScript", [
        ("Particles.Rnd", F, HASH1),
        ("Particles.Lifetime", F, "0.12 + 0.18 * %s" % HASH2),
        # 向き: User.Dir を中心に、半角 55 度ほどの円すいの中へ散らす。速さもばらつかせる
        ("Particles.Velocity", V3,
         "normalize(normalize(User.Dir) + 0.75 * normalize(float3(%s, %s, %s) * 2.0 - 1.0)) * User.Speed * (0.45 + 0.9 * %s)" % (HASH1, HASH2, HASH3, HASH3)),
    ])
    set_params("ParticleUpdateScript", [
        # 減速しながら、細く長い筋 → 縮んで消える
        ("Particles.Velocity", V3, "Particles.Velocity * (1.0 - saturate(Engine.DeltaTime * 7.0))"),
        ("Particles.SpriteSize", V2, "float2(2.4 + 1.6 * Particles.Rnd, 6.0 + length(Particles.Velocity) * 0.05) * (1.0 - Particles.NormalizedAge * 0.6)"),
        ("Particles.SpriteAlignment", V3, "normalize(Particles.Velocity + float3(0.0, 0.0, 0.001))"),
        ("Particles.SpriteRotation", F, "0.0"),
        ("Particles.Color", LC, "float4(User.Color.rgb * User.Color.a * (1.0 - Particles.NormalizedAge), 1.0 - Particles.NormalizedAge)"),
    ])

    call("SetRendererData", {"renderer": ref(renderer=0), "rendererData": {"propertyValues": json.dumps({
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
print("\n".join(log))

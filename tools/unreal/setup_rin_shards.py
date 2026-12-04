# E02「リンが消える」の散る光 NS_PolyDecompose_Rin を、NS_PolyDecompose（敵の撃破のポリゴン分解）の写しとして作る（2026-12-05）
#   - 元の形（User.SourceMesh の既定のメッシュ）を SM_Char_Suzune に（鈴音／リンの形から粒を取る）
#   - 粒の色: 元は飛び始めてから光るが、こちらは表面にいるうちから光る。リンの形がそのまま光り、ほどけて上へ消えていく
#   数・大きさ・色・かかる秒数は、シーケンス（build_e02_sequence.py）のレベルの E02_LightShards で上書きする
# リポジトリ直下で（エディタを起動し、MCP サーバーを立てておく。PIE は止めておく）: python tools/unreal/setup_rin_shards.py
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp_call import Mcp  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = "/Game/ShardsOfTime/FX/NS_PolyDecompose"
DST = "/Game/ShardsOfTime/FX/NS_PolyDecompose_Rin"
MESH = "/Game/ShardsOfTime/Meshes/Tripo/SM_Char_Suzune"
T = "NiagaraToolsets.NiagaraToolset_System"
SYS = {"refPath": DST + "." + DST.split("/")[-1]}
COLOR = ("float4(lerp(User.BaseColor.rgb, User.GlowColor.rgb, saturate(0.35 + Particles.D * 2.5)), "
         "(0.55 + 0.45 * saturate(Particles.D * 4.0)) * (1.0 - 0.4 * Particles.D))")


def in_editor(code):
    p = os.path.join(REPO, "Saved", "setup_rin_shards_step.py")
    with open(p, "w", encoding="utf-8") as f:
        f.write(code)
    r = subprocess.run([sys.executable, os.path.join(REPO, "tools", "unreal", "run_in_editor.py"), p],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(r.stdout[-600:])


# 1. 写しを作り、元の形の既定のメッシュを鈴音に（Static Mesh のデータインターフェースは 3 つある: User 変数・モジュールの入力・その写し）
in_editor('''import unreal
eal = unreal.EditorAssetLibrary
if not eal.does_asset_exist("%(dst)s"):
    eal.duplicate_asset("%(src)s", "%(dst)s")
ns = unreal.load_asset("%(dst)s")
mesh = unreal.load_asset("%(mesh)s")
n = 0
for o in unreal.ObjectIterator(unreal.NiagaraDataInterfaceStaticMesh):
    if o.get_path_name().startswith("%(dst)s."):
        o.set_editor_property("default_mesh", mesh)
        n += 1
eal.save_loaded_asset(ns)
print("static mesh DIs set:", n)
''' % {"src": SRC, "dst": DST, "mesh": MESH})

# 2. 粒の色の式を、表面にいるうちから光るものに
m = Mcp()


def ref(script="", module="", inp=None):
    return {"system": SYS, "emitterName": "Shards", "scriptName": script, "moduleName": module,
            "rendererIndex": -1, "inputNameStack": [inp] if inp else []}


top = m.tool(T, "GetScriptStackTopology", {"scriptRef": ref("ParticleUpdateScript")})["returnValue"]
mods = [x["moduleName"] for x in top.get("modules", []) if x["moduleName"].startswith("SetVariables")]
done = False
for mod in mods:
    vals = m.tool(T, "GetModuleInputValues", {"moduleRef": ref("ParticleUpdateScript", mod)})["returnValue"]
    names = [i["name"] for i in (vals["inputs"] if isinstance(vals, dict) else vals)]
    if "Particles.Color" in names:
        m.tool(T, "SetStackInputData", {"stackInputRef": ref("ParticleUpdateScript", mod, "Particles.Color"),
                                        "inputData": {"struct": {"refPath": "/Script/NiagaraEditor.NiagaraExt_StackInputData_HlslExpression"},
                                                      "value": {"hlslExpression": COLOR}}})
        print("color expression set on", mod)
        done = True
if not done:
    raise SystemExit("Particles.Color の SetParameters が見つからない")

# 3. 保存
in_editor('import unreal\nprint("saved", unreal.EditorAssetLibrary.save_asset("%s", False))\n' % DST)

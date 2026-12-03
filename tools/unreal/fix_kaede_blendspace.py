# カエデが動くと消える直し（2026-12-03）
#   RTG_BS_Idle_Walk_Run（カエデの歩き・走りのブレンドスペース）の 27 個のサンプルが、すべて「アニメなし」になっていた
#   （2026-12-01 の取り込み直しのころから）。動くと骨がすべてカプセルの底の 1 点に潰れ、カエデが見えなくなっていた。
#   マネキンの BS_Idle_Walk_Run と同じ並びで、リターゲットしたカエデ用のアニメ（RTG_<元の名前>）を入れ直す
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/fix_kaede_blendspace.py
import unreal

D = "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/"
src = unreal.load_asset("/Game/Characters/Mannequins/Anims/Unarmed/BS_Idle_Walk_Run")
dst = unreal.load_asset(D + "RTG_BS_Idle_Walk_Run")
names = {}
for s in src.get_editor_property("sample_data"):
    v = s.get_editor_property("sample_value")
    names[(round(v.x), round(v.y))] = s.get_editor_property("animation").get_name()
samples = []
miss = []
for s in dst.get_editor_property("sample_data"):
    v = s.get_editor_property("sample_value")
    n = names.get((round(v.x), round(v.y)))
    a = unreal.load_asset(D + "RTG_" + n) if n else None
    if a is None:
        miss.append((v.x, v.y, n))
    s.set_editor_property("animation", a)
    samples.append(s)
dst.set_editor_property("sample_data", samples)
unreal.EditorAssetLibrary.save_asset(D + "RTG_BS_Idle_Walk_Run", False)
ok = sum(1 for s in unreal.load_asset(D + "RTG_BS_Idle_Walk_Run").get_editor_property("sample_data") if s.get_editor_property("animation"))
print("samples with anim: %d / %d, missing %s" % (ok, len(samples), miss))

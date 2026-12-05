# 2026-12-05: 戦闘・移動・時代の切り替えの効果音（tools/audio/make_combat_sfx.py で作る Art/Audio/SFX/*.wav）を取り込む
#   /Game/ShardsOfTime/Audio/SFX/Combat に。何度流しても同じ（作り直した音は上書き）
#   敵の側で鳴る音（当たり・砕ける）は、距離で小さくなる減衰（ATT_SFX_World、3m までそのまま、35m で消える）を付ける。
#   カエデの音（振り・刻銃・回避・打たれる・足音）と時代の切り替えは、画面の音（2D）のまま
#   大きさの釣り合い（volume_multiplier）もここで決める
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/import_combat_sfx.py
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sot_save  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DST = "/Game/ShardsOfTime/Audio/SFX/Combat"
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
out = []

# 名前: (大きさ, 敵の側で鳴るか)
VOL = {"SFX_Swing1": (0.55, False), "SFX_Swing2": (0.55, False), "SFX_Swing3": (0.65, False),
       "SFX_SwordHit": (0.85, True), "SFX_SwordHitHeavy": (1.0, True), "SFX_TimeGun": (0.7, False),
       "SFX_Dodge": (0.5, False), "SFX_Hurt": (0.8, False), "SFX_Shatter": (0.75, True), "SFX_EraShift": (0.6, False)}
for era in ("Past", "Present", "Future", "Ruins"):
    for j in (1, 2, 3):
        VOL["SFX_Step_%s_%d" % (era, j)] = (0.3, False)

# 減衰
ATT = DST + "/ATT_SFX_World"
att = unreal.load_asset(ATT) if eal.does_asset_exist(ATT) else at.create_asset("ATT_SFX_World", DST, unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
s = att.get_editor_property("attenuation")
s.set_editor_property("attenuate", True)
s.set_editor_property("spatialize", True)
s.set_editor_property("distance_algorithm", unreal.AttenuationDistanceModel.NATURAL_SOUND)
s.set_editor_property("attenuation_shape_extents", unreal.Vector(300.0, 0.0, 0.0))
s.set_editor_property("falloff_distance", 3200.0)
att.set_editor_property("attenuation", s)
sot_save.save_asset(att)

tasks = []
for name in VOL:
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", os.path.join(REPO, "Art", "Audio", "SFX", name + ".wav"))
    t.set_editor_property("destination_path", DST)
    t.set_editor_property("destination_name", name)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", False)
    tasks.append(t)
at.import_asset_tasks(tasks)
for name, (vol, world) in VOL.items():
    w = unreal.load_asset("%s/%s" % (DST, name))
    if w is None:
        out.append("MISSING %s" % name)
        continue
    w.set_editor_property("volume", vol)
    w.set_editor_property("attenuation_settings", att if world else None)
    sot_save.save_asset(w)
    out.append("%s vol %.2f %s" % (name, vol, "3D" if world else "2D"))
open(os.path.join(unreal.Paths.project_saved_dir(), "import_combat_sfx.txt"), "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))

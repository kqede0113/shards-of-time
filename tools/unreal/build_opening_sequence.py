# E01 オープニングの入り（docs/イベントムービー.md）の Level Sequence を作る（2026-12-03）
#   /Game/ShardsOfTime/Cinematics/LS_OpeningIntro、60fps、20 秒。文字なし、カメラだけで見せる
#     1) 0〜7 秒  現代の刻見を上から。遠くの時計塔へゆっくり寄る
#     2) 7〜13 秒 時計塔の文字盤へ寄る
#     3) 13〜20 秒 通りへ降り、カエデと鈴音の後ろ姿。ゲームのカメラに近い所で終わる（そのまま操作へ）
#   はじめの 1.5 秒は黒からフェードイン。ショットの切り替えはカメラカットのトラック
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/build_opening_sequence.py
import math

import unreal

P = "/Game/ShardsOfTime/Cinematics"
NAME = "LS_OpeningIntro"
FPS = 60
eal = unreal.EditorAssetLibrary
if eal.does_asset_exist(P + "/" + NAME):
    # 作り直し: 中身（カメラとトラック）を消して使い回す（消して作り直すと、読み込まれたままのとき失敗した）
    seq = unreal.load_asset(P + "/" + NAME)
    for b in seq.get_bindings():
        b.remove()
    for t in seq.get_tracks():
        seq.remove_track(t)
else:
    seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, P, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
seq.set_display_rate(unreal.FrameRate(FPS, 1))
seq.set_tick_resolution(unreal.FrameRate(60000, 1))
TR = 1000  # tick / frame
END = 20 * FPS
seq.set_playback_start(0)
seq.set_playback_end(END)


def look(frm, to):
    dx, dy, dz = to[0] - frm[0], to[1] - frm[1], to[2] - frm[2]
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    return pitch, yaw


TOWER = (-505.0, 0.0, 2300.0)    # 現代の時計塔の文字盤（Clock_PresentTower）
SHOTS = [
    # (開始秒, 終わり秒, [(秒, カメラの位置, 見る所)], 焦点距離 mm)
    (0, 7, [(0, (-15500.0, -3600.0, 3000.0), TOWER), (7, (-10500.0, -2000.0, 2600.0), TOWER)], 28.0),
    (7, 13, [(7, (-2900.0, -450.0, 2500.0), TOWER), (13, (-1700.0, -120.0, 2360.0), TOWER)], 45.0),
    (13, 20, [(13, (-17150.0, 120.0, 820.0), (-16100.0, 380.0, 160.0)), (20, (-16720.0, 300.0, 290.0), (-15200.0, 300.0, 230.0))], 30.0),
]
cut_track = seq.add_track(unreal.MovieSceneCameraCutTrack)
for i, (a, b, keys, focal) in enumerate(SHOTS):
    cam = seq.add_spawnable_from_class(unreal.CineCameraActor)
    cam.set_display_name("Shot%d" % (i + 1))
    tmpl = cam.get_object_template()
    cc = tmpl.get_cine_camera_component() or tmpl.get_editor_property("camera_component")
    fs = cc.get_editor_property("focus_settings")
    fs.set_editor_property("focus_method", unreal.CameraFocusMethod.DISABLE)
    cc.set_editor_property("focus_settings", fs)
    cc.set_editor_property("current_focal_length", focal)
    cc.set_editor_property("current_aperture", 8.0)
    tr = cam.add_track(unreal.MovieScene3DTransformTrack)
    sec = tr.add_section()
    sec.set_range(a * FPS, b * FPS)
    ch = sec.get_all_channels()
    for t, pos, tgt in keys:
        pitch, yaw = look(pos, tgt)
        f = unreal.FrameNumber(int(t * FPS))
        for c, v in zip(ch[:6], (pos[0], pos[1], pos[2], 0.0, pitch, yaw)):
            k = c.add_key(f, v)
            try:
                k.set_interpolation_mode(unreal.RichCurveInterpMode.RCIM_CUBIC)
                k.set_tangent_mode(unreal.RichCurveTangentMode.RCTM_AUTO)
            except Exception:
                pass
    cut = cut_track.add_section()
    cut.set_range(a * FPS, b * FPS)
    bid = unreal.MovieSceneSequenceExtensions.get_portable_binding_id(seq, seq, cam) if hasattr(unreal.MovieSceneSequenceExtensions, "get_portable_binding_id") else seq.get_binding_id(cam)
    cut.set_camera_binding_id(bid)
# 黒からのフェードイン
fade = seq.add_track(unreal.MovieSceneFadeTrack)
fs_ = fade.add_section()
fs_.set_range(0, END)
fch = fs_.get_all_channels()[0]
fch.add_key(unreal.FrameNumber(0), 1.0)
fch.add_key(unreal.FrameNumber(int(1.5 * FPS)), 0.0)
eal.save_asset(P + "/" + NAME, False)
open(unreal.Paths.project_saved_dir() + "build_opening_sequence.txt", "w").write("ok %s frames %d bindings %d" % (seq.get_path_name(), END, len(seq.get_bindings())))

# WBP_HUD に番人の名前と体力ゲージ（BossName / BossBar）の見た目を設定する（ウィジェットは MCP の UMGToolSet.AddWidget で足した）
# 最初は見えない（RenderOpacity 0）。後半のディレクター BP_FinaleDirector が番人戦のあいだだけ出す
import unreal
W = "/Game/ShardsOfTime/UI/WBP_HUD.WBP_HUD"
bar = unreal.load_object(None, W + ":WidgetTree.BossBar")
name = unreal.load_object(None, W + ":WidgetTree.BossName")


def place(w, top, w_, h):
    s = w.get_editor_property("slot")
    a = unreal.Anchors()
    a.set_editor_property("minimum", unreal.Vector2D(0.5, 0.0))
    a.set_editor_property("maximum", unreal.Vector2D(0.5, 0.0))
    s.set_anchors(a)
    s.set_alignment(unreal.Vector2D(0.5, 0.0))
    s.set_position(unreal.Vector2D(0.0, top))
    s.set_size(unreal.Vector2D(w_, h))


place(name, 28.0, 720.0, 40.0)
place(bar, 70.0, 720.0, 14.0)
name.set_text(unreal.Text("番人「歯車の執行者」"))
f = name.get_editor_property("font")
f.set_editor_property("size", 24)
name.set_editor_property("font", f)
name.set_editor_property("justification", unreal.TextJustify.CENTER)
name.set_editor_property("shadow_offset", unreal.Vector2D(2, 2))
name.set_editor_property("shadow_color_and_opacity", unreal.LinearColor(0, 0, 0, 0.8))
bar.set_editor_property("percent", 1.0)
bar.set_editor_property("fill_color_and_opacity", unreal.LinearColor(0.35, 0.75, 1.0, 1.0))
name.set_render_opacity(0.0)
bar.set_render_opacity(0.0)
bp = unreal.load_asset(W)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_loaded_asset(bp)
print("hud ok")

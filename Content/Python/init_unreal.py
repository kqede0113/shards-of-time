# エディタ起動時に自動で実行される（PythonScriptPlugin の決まり）
#
# 日本語表示のエディタでは、MCP の Blueprint DSL（editor_toolset の blueprint_dsl）が
# 実行ピンを見分けられない（ピンの種類名が "Exec" ではなく「実行」になる）。
# そのままだと、Claude が write_graph_dsl で書いた関数の白い線が1本もつながらない。
# 表示言語に合わせて判定用の文字列を差し替える。エンジンのファイルは変更しない。
import unreal

try:
    import editor_toolset.toolsets.blueprint_dsl as _dsl

    _culture = unreal.InternationalizationLibrary.get_current_language()
    if _culture.startswith("ja"):
        _dsl.EXEC_TYPE = "実行"  # 実行
        unreal.log("[ShardsOfTime] blueprint_dsl.EXEC_TYPE を日本語表示用に差し替えました")
except Exception as e:  # プラグインが無い環境では何もしない
    unreal.log_warning("[ShardsOfTime] blueprint_dsl の差し替えをスキップ: %s" % e)

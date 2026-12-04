# エディタ起動時に自動で実行される（PythonScriptPlugin の決まり）
#
# 日本語表示のエディタでは、MCP の Blueprint DSL（editor_toolset の blueprint_dsl）が
# 英語のノード名を決め打ちしているところで、ノードが見つからなかったり線がつながらなかったりする。
#   - 実行ピンの種類名が "Exec" ではなく「実行」になる（白い線が1本もつながらない）
#   - (event ...) が "AddEvent|..."、(if ...) が "Utilities|FlowControl|Branch"、self が英語のノード名を探す
#   - 演算子の省略記法（+ - < == and など）が英語のノード名を探す
# 表示言語に合わせて判定用の文字列を差し替える。エンジンのファイルは変更しない。
# 何度流しても同じ結果になる（エディタを起動したまま tools/unreal/run_in_editor.py で流し直してよい）。
import unreal

try:
    import editor_toolset.toolsets.blueprint_dsl as _dsl
    from editor_toolset.toolsets.blueprint_dsl import Symbol as _Sym

    _culture = unreal.InternationalizationLibrary.get_current_language()
    if _culture.startswith("ja"):
        _dsl.EXEC_TYPE = "実行"
        _dsl._EVENT_PFX = "イベントを追加|"              # (event イベントBeginPlay ...) / (event ゲーム|ダメージ|イベントAnyDamage ...)
        _dsl._BRANCH = "ユーティリティ|フロー制御|ブランチ"
        _dsl._SEQUENCE = "ユーティリティ|フロー制御|Sequence"
        _dsl._SELF_REF = "変数|Getareferencetoself"
        _dsl._NOT_BOOLEAN = "演算|ブーリアン|NOTBoolean"
        _dsl._BIN_OPS.update({
            _Sym("+"): "ユーティリティ|オペレータ|加算する",
            _Sym("-"): "ユーティリティ|オペレータ|減算する",
            _Sym("*"): "ユーティリティ|オペレータ|乗算する",
            _Sym("/"): "ユーティリティ|オペレータ|除算する",
            _Sym("xor"): "演算|ブーリアン|XORBoolean",
            _Sym("=="): "ユーティリティ|オペレータ|等しい(==)",
            _Sym("!="): "ユーティリティ|オペレータ|等しくない(!=)",
            _Sym("<"): "ユーティリティ|オペレータ|小なり(<)",
            _Sym("<="): "ユーティリティ|オペレータ|以下(<=)",
            _Sym(">"): "ユーティリティ|オペレータ|大なり(>)",
            _Sym(">="): "ユーティリティ|オペレータ|以上(>=)",
            _Sym("and"): "演算|ブーリアン|ANDBoolean",
            _Sym("or"): "演算|ブーリアン|ORBoolean",
        })
        # 2026-12-05: 「ユーティリティ|配列|(コピー)を取得」のように、( ) のあとに文字が続くノード名は、
        #   元の字句解析が ( ) の直後で名前を切ってしまう（「(コピー)」と「を取得」に分かれる）。
        #   ( ) を一度ほかの括弧（⦅⦆）に置き換えてから解析し、名前と文字列の中で元に戻す
        if not getattr(_dsl.tokenize, "_sot_patched", False):
            import re as _re
            _orig_tokenize = _dsl.tokenize
            _GROUP = _re.compile(r'\(([^()\s";]*)\)(?=[^\s()";])')

            def _sot_tokenize(text):
                toks = _orig_tokenize(_GROUP.sub("⦅\\1⦆", text))
                out = []
                for t in toks:
                    if isinstance(t, str) and ("⦅" in t or "⦆" in t):
                        r = t.replace("⦅", "(").replace("⦆", ")")
                        t = _Sym(r) if isinstance(t, _Sym) else r
                    out.append(t)
                return out

            _sot_tokenize._sot_patched = True
            _dsl.tokenize = _sot_tokenize
        unreal.log("[ShardsOfTime] blueprint_dsl を日本語表示用に差し替えました（実行ピン、イベント、ブランチ、self、演算子、( ) を含むノード名）")
except Exception as e:  # プラグインが無い環境では何もしない
    unreal.log_warning("[ShardsOfTime] blueprint_dsl の差し替えをスキップ: %s" % e)

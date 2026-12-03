# 開いているエディタに、Python スクリプトを流す（PythonScriptPlugin のリモート実行）
#   事前に: プロジェクト設定 → プラグイン → Python →「リモート実行を有効化」をオン
#   （待ち受けは 127.0.0.1 だけ。外には公開しない）
# 使い方（リポジトリ直下で）:
#   python tools/unreal/run_in_editor.py tools/unreal/import_future.py
# エディタの出力（unreal.log など）をそのまま表示する
import os
import sys
import time

UE_PY = os.environ.get(
    "UE_REMOTE_EXEC_DIR",
    r"C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python",
)
sys.path.insert(0, UE_PY)
import remote_execution as rex  # noqa: E402


def main():
    path = os.path.abspath(sys.argv[1])
    cfg = rex.RemoteExecutionConfig()
    cfg.multicast_bind_address = "127.0.0.1"
    r = rex.RemoteExecution(cfg)
    r.start()
    try:
        nodes = []
        for _ in range(50):
            nodes = r.remote_nodes
            if nodes:
                break
            time.sleep(0.1)
        if not nodes:
            print("エディタが見つからない（リモート実行がオフか、エディタが閉じている）")
            sys.exit(2)
        # 2026-12-03: エディタが 2 つ以上開いていると、どれに流れるか決まらない（毎回ちがうエディタに流れ、保存がぶつかった）。止める
        time.sleep(0.3)
        nodes = r.remote_nodes
        if len(nodes) > 1:
            print("エディタが %d 個開いている。1 つにしてから流す（どれに流れるか決まらないため）" % len(nodes))
            sys.exit(3)
        r.open_command_connection(nodes[0]["node_id"])
        # ファイルとして実行する（__file__ が使える）
        res = r.run_command(path.replace("\\", "/"), unattended=True, exec_mode=rex.MODE_EXEC_FILE)
        for o in res.get("output", []):
            sys.stdout.write(o.get("output", ""))
        if not res.get("success"):
            print("\nFAILED:", res.get("result"))
            sys.exit(1)
    finally:
        r.stop()


if __name__ == "__main__":
    main()

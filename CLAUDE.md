# ue-game

Unreal Engine 5 で作る、ある程度リアル寄りの 3D ゲーム。
キャラや小物は Blender で作り、Unreal Engine に持ち込む。

## ゲーム概要
- アクション・冒険。視点は三人称と一人称を切り替えられる
- 舞台は「崩れる世界」。1つの街が時代ごとに姿を変える（過去はファンタジー、現在は現代日本、未来は近未来SF、果ては廃墟）
- 同じ場所を時代を行き来して探索し、ある時代での行動が別の時代に影響する仕掛けが軸
- 伏線は docs/伏線表.md で管理し、UE ではフラグと DataTable で仕込みと回収を追う。新しい伏線を入れたら必ず表にも足す
- スキルツリーは時代ごとに枝分かれ。DataTable と GAS で作る（docs/スキルツリー.md）
- 時計塔が世界の中心。どの時代にも同じ場所に建ち、時代ごとに姿が変わる
- 物語: 主人公は時計塔に選ばれて時代を渡り、歪みを直すが、直すたびに別の時代で何かが失われる。番人たちと時計を止めた人物の正体は同じ。守ったものと捨てたもので結末が分かれる
- 時代はいつでもボタンで切り替えられる。戦い方は近接、遠距離、時代ごとの武器、探索と謎解き
- 主人公は楓のアバター（VRM）が基本で、プレイヤーが自分の VRM を読み込めるようにする（VRM4U などを検討）
- まずビジュアルの作り込みから始める。コンセプトアートは docs/concept/
- 長期で作る。企画の詳細は docs/企画メモ.md

## 環境
- エンジン: Unreal Engine 5（最新版）
- 開発PC: DCC部室の Windows PC、RTX 4070 Ti（VRAM 12GB）
- 3D: Blender
- AI: Claude Code（Epic 公式プラグイン unreal-engine-skills-for-claude-code）
- Windows では Git Bash を入れておく（公式プラグインのフックに必要）

## 進め方
- エディタ操作は unreal-mcp スキル経由で行う。エディタを起動し、コンソールで `ModelContextProtocol.StartServer` を実行してから使う。
- `.mcp.json` はエディタで `ModelContextProtocol.GenerateClientConfig ClaudeCode` を実行して作る。コミットしない。
- 大きな操作の前に、必ず保存してコミットしておく。
- ロジックはまずブループリントで組み、重い処理や共通処理は C++ に移す。
- 見た目は Lumen と Nanite を前提にする。重くなったら設定を下げる前に相談する。

## 守ること
- `--dangerously-skip-permissions` では動かさない。
- MCP サーバーのポートを外に公開しない。
- APIキーやパスワードをファイルに書かない、コミットしない。
- `.uasset` `.umap` などのバイナリは Git LFS で管理する。
- 外部のアセットやモデルは、ライセンスを確認してから入れる。

## フォルダ
- `Content/` UE のアセット（LFS）
- `Source/` C++
- `Art/` Blender の元データ（.blend）と書き出し（.fbx）
- `docs/` 企画やメモ

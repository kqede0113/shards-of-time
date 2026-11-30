# 刻のカケラ（Shards of Time）

Unreal Engine 5 と Blender と Claude Code で作る、リアル寄りの 3D ゲーム。

## 概要
1つの街を、時代を行き来しながら探索するアクション・冒険ゲーム。
街は時代ごとに姿を変え、過去はファンタジー、現代は現代日本、未来は近未来SF、廃墟（果て）になる。
ある時代での行動が、別の時代の街を変えるのが遊びの軸。
視点は三人称と一人称を切り替えられる。
伏線は細部までこだわって回収し、成長は時代ごとに枝分かれするスキルツリーで表す。

- [企画メモ](docs/企画メモ.md)
- [ストーリーフロー](docs/ストーリーフロー.md)
- [ストーリー通し（2026-11-29）](docs/ストーリー通し_2026-11-29.md)
- [仮決め（2026-11-30）](docs/仮決め_2026-11-30.md)
- [伏線表](docs/伏線表.md)
- [スキルツリー](docs/スキルツリー.md)
- [UI設計](docs/UI設計.md)
- [整合性チェック](docs/整合性チェック.md)
- [世界観と背景](docs/世界観と背景.md)
- [DCCログインとGit連携](docs/DCCログインとGit連携.md)

## 使うツール

### Unreal Engine × Claude Code
- [Unreal Engine Skills for Claude Code](https://github.com/EpicGames/unreal-engine-skills-for-claude-code-plugin)
  Epic 公式。Claude Code からエディタを直接操作できる。このリポジトリでは `.claude/settings.json` で有効にしてある。
- [UE-MCP](https://github.com/db-lyon/ue-mcp)
  無料のオープンソース版。Cursor からも使える。
- [Claireon](https://github.com/believer-oss/Claireon)
  ブループリントやアニメーションの細かい編集向け。

### Blender × Claude Code
- [Blender MCP Bridge](https://github.com/seehiong/blender-mcp-bridge)
  Claude Code に Blender の形、質感、レンダリングを操作させる。
- キャラを仕上げる無料リポジトリ13個のまとめ
  [紹介ポスト](https://x.com/claudecode_love/status/2126456284241420707) / [元の動画](https://x.com/0xKense1/status/2126061549563326606)
  揺れ骨（Spring Bones）、ポーズ（ActionPoser、AnimAide）、UV と色塗り（UVgami、Ucupaint、Material Combiner）、ライト（LightStudio）、カメラ揺れ（Camera Shakify）、Unreal Engine への書き出し（PSK/PSA）。
- HairMesh for Blender
  アニメ調やスタイライズの髪をカーブから作る無料アドオン。

### 素材さがし
- [patch](https://x.com/rehan_shei/status/2119855388988518794)
  ゲーム開発ツールを CLI と MCP でまとめたサービス。オープンソース素材が5万点以上。

## セットアップ

### 1. 開発PC（RTX 4070 Ti）に入れるもの
1. Epic Games Launcher から Unreal Engine 5 の最新版
2. Git for Windows（Git Bash が付いてくる）と Git LFS
3. Blender
4. Claude Code
5. Visual Studio 2022（C++ を書くとき。「C++ によるゲーム開発」を選ぶ）

### 2. このリポジトリを取ってくる
```bash
git lfs install
git clone <このリポジトリのURL>
cd ue-game
```

### 3. UE プロジェクトを作る
1. Unreal Engine で「ゲーム」→「Third Person」を選ぶ
2. 保存先をこのフォルダにして、プロジェクト名を `UEGame` にする
3. 「編集」→「プラグイン」で **Model Context Protocol** と **All Toolsets** を有効にして再起動

### 4. Claude Code とつなぐ
1. エディタのコンソールで次を実行する
   ```
   ModelContextProtocol.StartServer
   ModelContextProtocol.GenerateClientConfig ClaudeCode
   ```
2. このフォルダで Claude Code を開く。プラグインの導入をきかれたら許可する
3. `/mcp` で `unreal-mcp` が出ていればつながっている
4. 「今のレベルのアクターを一覧して」と頼んで動作を確かめる

### 5. Blender とつなぐ
1. Blender MCP Bridge のアドオンを Blender に入れる（「編集」→「プリファレンス」→「アドオン」→「インストール」）
2. 次を実行する
   ```bash
   uvx blender-mcp-bridge serve
   claude mcp add --transport http blender http://127.0.0.1:8008/mcp/
   ```

## 気をつけること
- Claude にエディタを触らせる前に、保存してコミットしておく
- `--dangerously-skip-permissions` では動かさない
- `.mcp.json` や APIキーはコミットしない
- 外部のモデルや素材はライセンスを確認してから入れる

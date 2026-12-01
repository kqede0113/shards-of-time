# 刻のカケラ（Shards of Time）

Unreal Engine 5 と Blender と Claude Code で作る、リアル寄りの 3D ゲーム。

## 概要
1つの街を、時代を行き来しながら探索するアクション・冒険ゲーム。
街は時代ごとに姿を変え、過去はファンタジー、現代は現代日本、未来は近未来SF、廃墟（果て）になる。
ある時代での行動が、別の時代の街を変えるのが遊びの軸。
視点は三人称と一人称を切り替えられる。
伏線は細部までこだわって回収し、成長は時代ごとに枝分かれするスキルツリーで表す。

- [設定まとめ（最新）](docs/設定まとめ.md)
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

## 試作を遊ぶ

1. エディタで `Content/ShardsOfTime/Maps/L_TowerStreet` を開いて、プレイ
2. 現代の通りから、鈴音と時計台へ歩く。事故のあと過去に飛ばされる
3. 鐘つきのリンに近づくと雑魚が出る。左クリック（双剣）で返すと、Q で時代を渡れるようになる
4. 現代の止まり傘を左クリック（刻銃）で返し、過去に戻って塔の西の土で E（苗を植える）
5. 現代に戻ると大木が育っている。枝を登って塔の2階の窓へ入ると、おわり

Q は過去 → 現代 → 未来 → 過去の順に回る。未来（夜のネオンの通り）は寄り道で、今は歩けるだけ。

その他の操作: V で一人称と三人称、Space でジャンプ。詳しくは [設定まとめ](docs/設定まとめ.md) の11節。

アセットの作り直し（Blender と Tripo）と UE への取り込みは `tools/blender/` と `tools/unreal/` のスクリプトで行う。

## セットアップ

### 1. 開発PC（RTX 4070 Ti）に入れるもの
1. Epic Games Launcher から Unreal Engine 5 の最新版
2. Git for Windows（Git Bash が付いてくる）と Git LFS
3. Blender
4. Claude Code
5. uv（Blender MCP Bridge を `uvx` で動かすため）
6. Visual Studio 2022（C++ を書くとき。「C++ によるゲーム開発」を選ぶ）

入ったかどうかは、リポジトリを取ってきたあとに Git Bash で確かめられる。
```bash
tools/check_setup.sh
```

### 2. このリポジトリを取ってくる
```bash
git lfs install
git clone https://github.com/kqede0113/shards-of-time.git
cd shards-of-time
git lfs pull
```
画像が開けないときは、LFS の実体が来ていない。`git lfs pull` をやり直す。

### 3. UE プロジェクトを作る
UE のプロジェクト名にはハイフンが使えないので、名前は `ShardsOfTime` にする。
UE は「保存先/プロジェクト名/」にフォルダを作るので、作ったあとでリポジトリ直下へ移す。

1. Unreal Engine で「ゲーム」→「Third Person」を選ぶ（ブループリント、スターターコンテンツなし）
2. 保存先を `shards-of-time` フォルダ、プロジェクト名を `ShardsOfTime` にして作る
3. エディタを閉じ、`shards-of-time/ShardsOfTime/` の中身（`ShardsOfTime.uproject`、`Config/`、`Content/` など）を `shards-of-time/` 直下へ移し、空になった `ShardsOfTime/` を消す
4. `ShardsOfTime.uproject` を開き直す
5. 「編集」→「プラグイン」で **Model Context Protocol** と **All Toolsets** を有効にして再起動
6. `git status` で `Binaries/` `Intermediate/` `Saved/` が出てこないこと、`.uasset` が LFS になっていること（`git lfs status`）を確かめてからコミットする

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

### 6. EOS とログインの秘密の値を置く
登録済みの公開値（Product ID、Client ID など）は [DCCログインとGit連携](docs/DCCログインとGit連携.md) の末尾にある。
EOS の Client Secret と Player Data Storage の暗号化キーは、リポジトリに入れない。
開発PCでは `Saved/Config/WindowsEditor/` など git 管理外の設定にだけ置く（`Saved/` は `.gitignore` 済み）。

### 7. DCC Git にも送る（任意）
正本は GitHub。DCC Git は LFS 非対応なので、コードと資料だけを送る。
```bash
DCC_GIT_TOKEN_FILE=~/.secrets/dcc_git_token tools/push_dcc.sh
```
アクセスキーは DCC Git の画面か `dcc git setup` で発行し、ファイルに置く。リポジトリには入れない。

### GitHub の LFS 容量
画像や `.uasset` は GitHub の Git LFS に入る。無料枠を超えると push できなくなるので、
ときどき GitHub の「Settings」→「Billing and licensing」→「Usage」で `product:git_lfs` を確かめる。

## 気をつけること
- Claude にエディタを触らせる前に、保存してコミットしておく
- `--dangerously-skip-permissions` では動かさない
- `.mcp.json` や APIキーはコミットしない
- 外部のモデルや素材はライセンスを確認してから入れる。出典とライセンスは [docs/クレジット.md](docs/クレジット.md) に書く
- `.uasset` は LFS の lockable にしてあるので、そのままだとコミットのあとに読み取り専用になり、エディタの保存が失敗する。一人で作っているあいだは `git config lfs.setlockablereadonly false` を設定しておく

## クレジット

- 仮ボイス: VOICEVOX:四国めたん、VOICEVOX:冥鳴ひまり
- 3D 素材（CC0）: Poly Haven
- 詳しくは [docs/クレジット.md](docs/クレジット.md)

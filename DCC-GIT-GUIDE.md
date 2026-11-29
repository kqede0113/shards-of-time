<!-- dcc-git-guide:v1 -->
# DCC Git 公開ガイド

このファイルは DCC Git が最初の公開設定を案内するために一度だけ追加します。
作品の説明には引き続き `README.md` を使ってください。既存ファイルは自動で上書きしません。

## 公開方法

DCC Portal はリポジトリ内を調べ、次の順で候補を表示します。

1. Compose
2. Dockerfile
3. 明示設定
4. Framework Preset（Vite、React、Vue、Next.js、Nuxt、SvelteKit、Astro、Angular、Docusaurus など）
5. static 配信
6. Railpack（Python、Go、Ruby、PHP、Rust、Java など）

静的成果物は `static`、常駐プロセスは `server` として配信します。候補が複数ある場合は、公開画面で対象directoryと配信形態を選んでください。判定できない構成は自動公開せず、必要な設定を案内します。

## 公開設定で確認する値

- `rootDirectory`: モノレポ内で公開するアプリの起点です。先頭 `/` のpathで選びます。
- `outputDirectory`: static buildの完成物です。`rootDirectory`を基準に検出します。
- `buildCommand`: Frameworkの成果物を作るcommandです。完成済みstaticでは実行しません。
- `startCommand`: serverを起動するcommandです。static配信では使いません。
- `port`: serverが待ち受けるportです。DCC Portalが提示した値を確認してください。

DockerfileはOS packageや独自runtimeが必要な場合、Composeは複数serviceを一緒に動かす場合に使います。
通常のFrameworkはPresetまたはRailpackを選び、利用者全員がDockerfileを書く必要はありません。

## 環境変数とSecret

公開画面の「環境変数」で通常の設定値を登録します。API key、password、tokenは必ずSecretとして登録し、
repositoryやこのGuideへcommitしないでください。stagingとproductionの値は別に管理されます。

## 自動更新、Health Check、公開 URL

自動更新を有効にすると、選択したbranchへのpushから新しいDeploymentを作ります。
serverは設定済みHealth Check path、staticは公開成果物URLの到達性で確認します。
公開 URLはPlan確認画面に表示され、最新Deploymentと到達性が揃った場合だけ「公開中」になります。

## トラブルシューティング

- install/build失敗: lockfile、package manager、`buildCommand`と対象rootを確認します。
- start失敗: `startCommand`と`port`、必要な環境変数を確認します。
- health/routing失敗: Health Check pathと公開 URLを確認します。serverの`/`が404でも、それだけでは障害と断定しません。
- Javaなど別projectを誤検出: モノレポ候補から完成済みstatic directoryなど正しいrootを選び直します。

- DCC Git: https://git.shu-dcc.net
- DCC Portal: https://app.shu-dcc.net
- 最新の公開仕様: https://app.shu-dcc.net/docs/ai/publishing.md

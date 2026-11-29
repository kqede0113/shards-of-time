# DCCログインとGit連携

調べた日: 2026-11-29（Asia/Tokyo）
この文書は案。OAuthアプリの登録、リポジトリの作成、アクセスキーやトークンの発行は、まだしていない。楓さんの承認を得てから進める。

既存の `game` リポジトリには触れない。

## 調べ方
- 公開ページと Discovery を、読むだけの GET で確認した
- DCC Hub と Teams は読んでいない画面の操作も、ログインも、登録もしていない
- キー、OAuthアプリ、リポジトリは作っていない

## 確認できた事実

### 公式の入口
DCC の公開索引 [llms.txt](https://app.shu-dcc.net/llms.txt) によると、役割は次のとおり。

| 役割 | URL |
|------|-----|
| DCC Portal（部員向け入口） | https://app.shu-dcc.net/ |
| DCC Login / OIDC Issuer | https://id.shu-dcc.net |
| Gitea（Git の正本、remote のホスト） | https://git.shu-dcc.net/ |
| Portal 内の Git 画面 | https://app.shu-dcc.net/git |

`https://git.shu-dcc.net/` にブラウザでアクセスすると、`https://app.shu-dcc.net/git` へ案内される。Clone や Push の remote は、これまでどおり `https://git.shu-dcc.net/<owner>/<repository>.git` を使う（[DCC Git 公開ガイド](https://app.shu-dcc.net/docs/ai/git.md)）。

部員資格は、DCC の Discord サーバー所属と、運営が付ける `@member` ロールの両方で判定される。Discord のメール検証はログイン条件ではない。

### ゲーム連携に使うべきログイン（DCC Login）
公開ガイド [DCC Login and OIDC](https://app.shu-dcc.net/docs/ai/login-oidc.md) と、本日取得した Discovery が正本。

- Discovery: https://id.shu-dcc.net/.well-known/openid-configuration
- JWKS（ID Token の署名検証）: https://id.shu-dcc.net/api/oidc/jwks
- 認可: https://id.shu-dcc.net/api/oidc/authorize
- トークン: https://id.shu-dcc.net/api/oidc/token
- UserInfo: https://id.shu-dcc.net/api/oidc/userinfo
- 失効: https://id.shu-dcc.net/api/oidc/revoke
- デバイス認可（Discovery に掲載）: https://id.shu-dcc.net/api/oidc/device_authorization

本日の Discovery で確認したこと。

- 応答は `code` のみ（Authorization Code）
- 許可されている grant: `authorization_code`、`refresh_token`、`urn:ietf:params:oauth:grant-type:device_code`、（内部用とみられる session-token）
- PKCE は `S256` のみ（`plain` は無い）
- トークン端点の認証方法に `none` がある（Secret を持たない Public Client を想定している）
- ID Token の署名は `ES256`
- 公開ガイドは、Public Client も Confidential Client も、すべての認可要求で PKCE S256 を必須と書いている

公開ガイドによると、Devs で登録したアプリが使ってよい scope は次の4つ。

| scope | 入る claim |
|-------|------------|
| `openid` | `sub`、`dcc_member` |
| `profile` | `preferred_username`、`name`、必要なときの `picture` |
| `dcc.student` | `student_number`、`real_name`、`dcc_cohort`、`dcc_profile_verified` |
| `dcc.xp` | `dcc_xp_rank` |

不変の識別子には `sub` を使う。表示名、本名、学籍番号は代用しない。`email` は公開 claim に含まれない。

注意: 公開ガイドの最終確認日は 2026-08-12。本日の Discovery には `dcc.xp` も `dcc_xp_rank` も出てこない。使うなら、実装前に運営へ確認する。

アプリの登録口は DCC Devs。Portal の画面は `https://app.shu-dcc.net/devs`。公開の OpenAPI（https://app.shu-dcc.net/api/openapi.json）では、登録は `POST /api/devs/clients`（権限 `dcc.devs.write`）で、項目は `name`、`description`、`clientType`（`public` または `confidential`）、`redirectUris`。CLI なら `dcc devs add`。この調査では登録していない。

DCC CLI のログインはコード方式で、確認 URL は `https://id.shu-dcc.net/api/oidc/device`（[DCC CLI 公開ガイド](https://app.shu-dcc.net/docs/ai/cli.md)）。公開の Login ガイドが正本として案内しているのは Authorization Code Flow。ゲームではループバックと PKCE を第一候補にする。

### 使わないもの
- `https://git.shu-dcc.net/.well-known/openid-configuration` は生きている（Gitea 1.27.0 の OIDC）。認可端点は `https://git.shu-dcc.net/login/oauth/authorize`。これは Gitea 自身を IdP にする口で、部員向けアプリの正本ではない
- `https://sso.shu-dcc.net/` は「DCCAI OIDC bridge」と名乗り、Discovery もある。Gitea のログイン経路から使われている。ゲームのログイン先にはしない
- `auth` / `login` / `idp` / `keycloak` / `authentik` / `accounts` / `oauth` / `oidc` といった `*.shu-dcc.net` は、本日の公開 GET では 404 だった。Keycloak や Authentik の公開インスタンスは見つからなかった

### DCC Git
- 認証のユーザー名は Gitea のユーザー名。パスワード欄には、DCC Git の画面（または `dcc git setup`）で発行したアクセスキーを使う。Discord のパスワードは使わない
- アクセスキーは作成直後に一度だけ表示される。チャット、URL、リポジトリ、`.env`、ログ、スクリーンショットに入れない
- private も部内公開も、Git over HTTPS にはアクセスキーが必要。部内公開でも、インターネット全体への一般公開ではない
- リポジトリ作成は `POST /api/git/v1/repos`（権限 `dcc.git.write`、承認は custom）。CLI は `dcc repo create` または `dcc init`
- Gitea の公開 Swagger（https://git.shu-dcc.net/swagger.v1.json）の版は 1.27.0。push mirror と、移行（`/repos/migrate`）の項目に `mirror` と `lfs` がある
- Git LFS の有効可否は、未ログインでは確認できなかった。`.uasset` を置くなら、リポジトリを作ったあとに必ず確かめる
- 未ログインでは、ユーザーページも API も「サインインした人だけ」と返る。`hiiragikaede1016/shards-of-time` が既にあるかどうかは、この調査では断定できない（ブラウザ向け URL は、有無にかかわらず Portal の Git 画面へ案内される）

---

## 1. ゲーム内の DCC ログイン

### 推奨
DCC Login（`https://id.shu-dcc.net`）を使う。ゲームは Public Client とし、ループバックのリダイレクトと PKCE S256 で Authorization Code Flow を行う。

ログインは任意にする。ログインしなくても、セーブもスキルツリーもローカルで遊べるようにする。学外や部の外に配布する可能性があるなら、DCC ログインを必須にしない（部員向けの追加機能にとどめる）。

### フロー
1. ゲームが `127.0.0.1` の待ち受けを始める（推奨は固定ポート。公開ガイドは「Redirect URI を登録値と一致させる」と書いており、可変ポートが通るかは未確認）
2. `state`、`nonce`、PKCE の `code_verifier` / `code_challenge`（S256）を作る
3. 既定ブラウザで認可端点を開く。渡すのは `client_id`、`redirect_uri`（例: `http://127.0.0.1:17864/callback`）、`response_type=code`、`scope`、`state`、`nonce`、`code_challenge`、`code_challenge_method=S256`
4. 利用者は DCC Login で同意する。コードがループバックに戻ってきたら、`state` を確かめて待ち受けを閉じる
5. トークン端点へ、`grant_type=authorization_code`、`code`、`redirect_uri`、`client_id`、`code_verifier` を送る。Client Secret は付けない
6. ID Token を検証する。issuer は `https://id.shu-dcc.net`、audience は `client_id`、署名は JWKS の ES256、期限と `nonce` も見る
7. アカウントのキーは `sub` だけを使う
8. アクセストークンとリフレッシュトークンは OS の資格情報（Windows なら Credential Manager や DPAPI）に入れる。セーブファイルやリポジトリには書かない。ログにも出さない
9. ログアウトでは、失効端点を呼んでから手元のトークンを消す

予備: 部室 PC でループバック待ち受けが使えないときだけ、Discovery にあるデバイスコードフローを検討する。その場合も Devs へのアプリ登録は必要。

### 要求する scope
- 最初は `openid` と `profile` だけ
- ログイン状態を残すなら `offline_access` を足す（CLI の説明では再ログインなしの更新は最長30日。Devs アプリでも同じかは、登録時に確認する）
- `dcc.student` は要求しない（学籍番号と本名はゲームに不要）
- `dcc.git.*` や `dcc.devs.*` など Hub 操作用の scope は、ゲームに付けない
- `dcc.xp` は、Discovery と食い違っているので、今は付けない

### UE5 での実装のイメージ
- C++ の `UGameInstanceSubsystem`（名前の案: `UDccLoginSubsystem`）に寄せる。UMG のタイトル（`WBP_Title`）から Blueprint で「DCC でログイン」「ログアウト」を呼ぶ
- 待ち受けは `127.0.0.1` だけの HTTP。トークン取得、JWKS、UserInfo は `FHttpModule`
- PKCE の SHA-256 と JWT の ES256 検証はエンジン同梱の OpenSSL か、小さく閉じた検証コードで行う。検証を省略しない
- `client_id` はバイナリに含めてよい（公開情報）。`client_secret` は作らない、入れない
- オンラインサブシステム（Steam や EOS）には載せない。DCC Login は独自実装にする

### セーブとスキル進捗
DCC Login には、セーブやスキルを預かる公開 API は見当たらない。Git をセーブ置き場にしない（ゲームに書き込み用アクセスキーを持たせることになる）。

推奨する段階:

1. 今はローカルセーブのまま。`USaveGame` に任意の `DccSubject`（`sub`）を持たせる。スキルツリーや「三重の型」の進捗も、同じセーブに入れる
2. ログイン中にセーブしたら `sub` を記録する。あとから別の部員でログインしたときは、上書きする前に確認する
3. クラウド同期が欲しくなったら、ID Token を検証してセーブを預かる小さなサーバーが別途必要。そのときは運営に相談する。今は作らない

---

## 2. git.shu-dcc.net への複製

GitHub の https://github.com/kqede0113/shards-of-time を正本（`origin`）のままにする。今の push の流れを変えない。そのうえで、DCC Git にも同じ内容を置く。

想定 URL: `https://git.shu-dcc.net/hiiragikaede1016/shards-of-time.git`（アカウント名は依頼どおり。リポジトリ名は GitHub にそろえる案）。この調査では作成していない。

### 方法の比較

| 方法 | 向いている点 | 注意 |
|------|----------------|------|
| 2つ目の remote `dcc` を足して、Git と LFS を両方へ push する | 手元の LFS 実体を確実に両側へ送れる。UE 向けにはいちばん安全 | push の手順が2回になる（スクリプト化はできる） |
| Gitea の移行・pull mirror（`mirror` と `lfs` を付ける） | GitHub が更新されると DCC 側も追従しやすい | 未ログインでは LFS ミラーの実効を確認できない。作ったあとに pointer だけで実体が無いかを見る必要がある |
| GitHub の push mirror で DCC へ送る | GitHub 側の設定だけで同期できる | DCC のアクセスキーを GitHub に預けることになる。避けたい |

### 推奨
GitHub を `origin` のままにして、DCC を remote `dcc` として足す。部室 PC では `dcc login` と `dcc git setup` で資格情報を入れ、手でキーを貼らない。

```text
git remote add dcc https://git.shu-dcc.net/hiiragikaede1016/shards-of-time.git
git push origin main
git push dcc main
git lfs push dcc --all
```

このリポジトリは `.uasset` と `.umap` を Git LFS（`lockable`）にしている。DCC 側で LFS が無効だと、アセットは置けない。最初の push の前に、空のリポジトリで LFS が通るかを確かめる。

ファイルロックは、部室 PC を複数人で触るときに効いてくる。Gitea 1.27 は LFS ロックに対応しているが、このインスタンスで有効かは、リポジトリ作成後に確認する。

後から自動同期が欲しくなったら、LFS まで届くことを確かめたうえで、Gitea の pull mirror を足すのはあり。その場合も、アクセスキーを GitHub に置く push mirror は使わない。

既存の `game` リポジトリは対象外。名前の変更も、remote の追加もしない。

---

## 楓さんに決めてもらうこと

1. ゲーム内ログインを、任意の部員向け機能として入れるか
2. 一度ログインした状態を残すか（`offline_access`）、起動のたびに取るか
3. 今の段階では、アカウントへの紐づけは識別子の記録だけにするか（推奨）、クラウド同期まで見据えるか
4. DCC 側リポジトリの公開範囲（private / 部内公開）と、書き込める人（楓さんだけか、ほかの部員もか）
5. 同期の方法は、推奨どおり「2つ目の remote への push」でよいか

## 承認が必要なこと（こちらではまだやらない）

1. DCC Devs で OAuth アプリを登録する。種類は Public Client。Redirect URI はループバック（固定ポートの案: `http://127.0.0.1:17864/callback`）。Client Secret は発行しない。client_id だけをゲームに入れる。可変ポートを許可してほしい場合は、運営への確認が先
2. ゲームから DCC Login を使ってよいか、運営への一声（部員向け機能として使う範囲の確認）
3. DCC Git に `hiiragikaede1016/shards-of-time`（名前は変更可）を新規作成する。作成は承認付きの操作になり得る。既存の `game` には触れない
4. LFS がこのインスタンスで使えることの確認。使えなければ、運営に有効化を相談する
5. 部室 PC 用の Git アクセスキー発行（画面または `dcc git setup`）。値はチャットにもリポジトリにも載せない。失効は Git のアクセスキー画面からできる

キーやアプリの登録が必要になったら、そのときに改めて相談する。この文書だけでは、まだ何も作らない。

## 登録結果（2026-11-29）
- DCC Devsに「刻のカケラ」を登録。種類は「ブラウザだけ」（Secretなし、PKCEのみ）
- Client ID: `dcc_6fOyh4k9pD4kJw1LsjlOy5eU`（公開値）
- Redirect URI: `http://127.0.0.1:17864/callback`
- Devsの画面上の許可範囲は openid・profile・dcc.student（自動付与で外せない）。ゲームからの認可リクエストでは `scope=openid profile` だけを要求する
- DCC Git: `hiiragikaede1016/shards-of-time`（非公開）を作成。remote名は `dcc`。DCC側が自動で `DCC-GIT-GUIDE.md` を1件コミットしているので、初回はそれを取り込んでからpushする
- DCC GitはLFS非対応（push時に LFS batch が not found）。DCCにはコードと資料だけを置く方針（2026-11-29決定）。`tools/push_dcc.sh` でLFSファイルを除いた最新状態を1コミットにまとめて送る。正本はGitHub

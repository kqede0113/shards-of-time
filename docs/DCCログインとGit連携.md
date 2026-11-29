# DCCログインとGit連携

調べた日: 2026-11-29（Asia/Tokyo）

ゲーム内の DCC ログインは必須。セーブは Epic Online Services（EOS）の Player Data Storage に置く（2026-11-29 決定）。

DCC Devs へのアプリ登録と、DCC Git へのリポジトリ作成は済んでいる。EOS の Developer Portal への製品登録、Identity Provider の設定、クライアント資格情報や暗号化キーの発行は、まだしていない。作る前に楓さんの承認を取る。この文書の調査は公開ページの読み取りだけ。アカウントもキーも作っていない。

既存の `game` リポジトリには触れない。

## 調べ方
- 公開ページと Discovery を、読むだけの GET で確認した
- DCC Hub と Teams は読んでいない画面の操作も、ログインも、登録もしていない（当時。登録結果は末尾）
- EOS 連携は、Epic の公開ドキュメント（dev.epicgames.com）と、DCC Login の Discovery / JWKS / 公開ガイドだけを読んだ
- EOS Developer Portal へのログイン、製品の作成、Identity Provider の登録、キーの発行はしていない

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
DCC Login（`https://id.shu-dcc.net`）を使う。ゲームは Public Client とし、ループバックのリダイレクトと PKCE S256 で Authorization Code Flow を行う。登録済みの値は次のとおり。

- Client ID: `dcc_6fOyh4k9pD4kJw1LsjlOy5eU`（公開値）
- Redirect URI: `http://127.0.0.1:17864/callback`
- 要求する scope: `openid profile`（学籍番号などは受け取らない）

ログインは必須にする。タイトルでは中央の「DCCでログイン」から入り、セーブは EOS のクラウドに置く。画面のモックは [UI設計](UI設計.md) の `docs/concept/ui_login.jpg`。

学外や部の外に配布する話が出たら、そのときに入口を見直す。今は部員が DCC Login で入る前提。

### フロー
1. ゲームが `127.0.0.1` の待ち受けを始める（推奨は固定ポート。公開ガイドは「Redirect URI を登録値と一致させる」と書いており、可変ポートが通るかは未確認）
2. `state`、`nonce`、PKCE の `code_verifier` / `code_challenge`（S256）を作る
3. 既定ブラウザで認可端点を開く。渡すのは `client_id`、`redirect_uri`（`http://127.0.0.1:17864/callback`）、`response_type=code`、`scope`、`state`、`nonce`、`code_challenge`、`code_challenge_method=S256`
4. 利用者は DCC Login で同意する。コードがループバックに戻ってきたら、`state` を確かめて待ち受けを閉じる
5. トークン端点へ、`grant_type=authorization_code`、`code`、`redirect_uri`、`client_id`、`code_verifier` を送る。Client Secret は付けない
6. ID Token を検証する。issuer は `https://id.shu-dcc.net`、audience は `client_id`、署名は JWKS の ES256、期限と `nonce` も見る
7. アカウントのキーは `sub` だけを使う
8. アクセストークンを、EOS Connect の外部認証（後述）に渡す。アクセストークンとリフレッシュトークンは OS の資格情報（Windows なら Credential Manager や DPAPI）に入れる。セーブファイルやリポジトリには書かない。ログにも出さない
9. ログアウトでは、DCC の失効端点を呼んでから手元のトークンを消し、EOS Connect からもログアウトする

予備: 部室 PC でループバック待ち受けが使えないときだけ、Discovery にあるデバイスコードフローを検討する。

### 要求する scope
- 最初は `openid` と `profile` だけ
- ログイン状態を残すなら `offline_access` を足す（CLI の説明では再ログインなしの更新は最長30日。Devs アプリでも同じかは、使う前に確認する）
- `dcc.student` は要求しない（学籍番号と本名はゲームに不要）
- `dcc.git.*` や `dcc.devs.*` など Hub 操作用の scope は、ゲームに付けない
- `dcc.xp` は、Discovery と食い違っているので、今は付けない

### UE5 での実装のイメージ
- C++ の `UGameInstanceSubsystem`（名前の案: `UDccLoginSubsystem`）に寄せる。UMG のタイトル（`WBP_Title`）から Blueprint で「DCC でログイン」「ログアウト」を呼ぶ
- 待ち受けは `127.0.0.1` だけの HTTP。トークン取得、JWKS、UserInfo は `FHttpModule`
- PKCE の SHA-256 と JWT の ES256 検証はエンジン同梱の OpenSSL か、小さく閉じた検証コードで行う。検証を省略しない
- `client_id` はバイナリに含めてよい（公開情報）。DCC の `client_secret` は作らない、入れない
- DCC でアクセストークンを取ったあと、EOS Connect に `EOS_ECT_OPENID_ACCESS_TOKEN` として渡す（次の節）

---

## 1.5 EOS Connect とクラウドセーブ

公開ドキュメントだけで見た範囲。Portal の設定やログイン試験はしていない。

### 費用
EOS は無料。Player Data Storage を含む Game Services も無料。出典: [EOS Overview](https://dev.epicgames.com/docs/epic-online-services/eos-overview)、[FAQ](https://dev.epicgames.com/en-US/faq)。

### DCC Login を EOS の外部 IdP にできるか
できる見込み。ただし「ID Token の ES256 を EOS が検証する」経路ではなく、「アクセストークンを渡し、EOS が DCC の UserInfo を呼ぶ」経路を使う。

EOS の OpenID Provider は、トークンの確かめ方を2つ用意している（[Identity Provider Management](https://dev.epicgames.com/docs/epic-online-services/eos-fundamentals/identity-provider-management)）。

| 経路 | 渡すもの | EOS の確かめ方 |
|------|----------|----------------|
| UserInfo（推奨） | アクセストークン | EOS のサーバが UserInfo を呼ぶ。200 なら正当。アカウント ID と表示名は、応答の JSON の欄名で指定する |
| JWKS | ID Token | 公開 JWKS で署名を検証する。アカウント ID は `sub`。想定する `aud` と、表示名の claim 名を Portal に書く |

Connect が受け付ける外部トークンの種類に、公式であるのはアクセストークンだけ。

- SDK: `EOS_ECT_OPENID_ACCESS_TOKEN`（[EOS_EExternalCredentialType](https://dev.epicgames.com/docs/api-ref/enums/eos-e-external-credential-type)）
- Web API: `external_auth_type=openid_access_token`（[Connect Web APIs](https://dev.epicgames.com/docs/web-api-ref/connect-web-api)）
- `openid_id_token` や `EOS_ECT_OPENID_ID_TOKEN` は、公開の列挙に無い

DCC 側で、この UserInfo 経路に必要なものはそろっている。

- Issuer: `https://id.shu-dcc.net`（https のみ、クエリもフラグメントも無い）
- UserInfo: `https://id.shu-dcc.net/api/oidc/userinfo`（公開の https）
- JWKS: `https://id.shu-dcc.net/api/oidc/jwks`（公開の https。鍵は `kty=EC`、`crv=P-256`、`alg=ES256`、`kid` あり）
- Discovery の `id_token_signing_alg_values_supported` は `ES256` のみ
- 不変の識別子は `sub`、表示名は `preferred_username` または `name`（scope `profile`）

公式ドキュメントは、OpenID Provider が使える署名アルゴリズム（ES256 か RS256 か）を書いていない。UserInfo 経路なら、EOS は ID Token の署名を見ないので、DCC が ES256 だけのままでも通る想定。JWKS 経路を使う場合のアルゴリズム対応は、公開資料からは判断できない。

ID Token の audience は、登録済みの `client_id`（`dcc_6fOyh4k9pD4kJw1LsjlOy5eU`）。JWKS 経路を使うなら、Portal の「想定する aud」にこの値を書く。公式は、OpenID の ID Token のヘッダに `kid` が必要とも書いている（[Connect Interface Reference](https://dev.epicgames.com/docs/epic-online-services/eos-fundamentals/connect-interface/connect-reference)）。JWKS の鍵には `kid` がある。実際のトークンのヘッダまでは、ログインしないと見ていない。

アクセストークンと ID Token の寿命は、Discovery にも公開ガイド（[DCC Login and OIDC](https://app.shu-dcc.net/docs/ai/login-oidc.md)）にも書いていない。Discovery には `refresh_token` がある。ログイン状態を残すなら `offline_access` を付け、期限前に更新する。

実際に通るかは、Portal に OpenID を登録してから試すまで確定しない。アクセストークンが JWT かどうかも、発行を見ていない。

### もし UserInfo 経路が通らなかったとき
いちばん小さい回避は、次の順。

1. DCC の運営に、ID Token（必要ならアクセストークン）の署名へ RS256 を足してもらえないか頼む。ゲーム側のキー追加は不要。運営の承認が要る
2. それが難しいときだけ、ES256 のトークンを確かめてから EOS が扱える形に替える、小さな中継を置く。置き場と運用は楓さんと運営の承認が要る。新しい秘密鍵をゲームに埋め込まない

どちらも、今は作らない。

### Player Data Storage の上限
出典: [Player Data Storage Interface Overview](https://dev.epicgames.com/docs/epic-online-services/player-and-game-data/player-data-storage-interface/player-data-storage-overview)

| 項目 | 上限 |
|------|------|
| 1人あたりの合計容量 | 400 MB |
| 1ファイルの最大 | 200 MB（400 MB を超えたファイルはアップロード後に削除される） |
| 1人あたりのファイル数 | 1000 |
| 読み書き | 毎分 1000 回 |
| ファイル名 | 64 バイトまで |

セーブ1つなら、十分に収まる。初期化には 64 桁の16進数（256 ビット）の暗号化キーと、ローカルの `CacheDirectory` が要る。暗号化キーは Epic のサーバには保存されない。キーはチャットにもリポジトリにも載せない。

EOS は転送用のローカルキャッシュを `CacheDirectory` に置き、同じ内容ならクラウドへ出し直さない。キャッシュは終了しても残る。ただし公式は「Player Data Storage を使うにはプレイヤーがオンラインである必要がある」と書いている。ログインや初回の同期にはネットが要る。

### UE5 でのつなぎ方
Epic アカウントは使わない。Game Services だけを使う。Epic Account Services をオンにすると、外部 IdP では Game Services に入れなくなる、と公式ガイドにある（[Connect でログインする](https://dev.epicgames.com/docs/epic-online-services/eos-fundamentals/connect-interface/connect-guide/log-in-with-an-epic-games-account)）。

プラグインは、次のどちらか（または両方）。アカウントやキーを作るまでは、プロジェクトへの組み込みも始めない。

- 従来: Online Subsystem EOS（[OSS EOS プラグイン](https://dev.epicgames.com/documentation/en-us/unreal-engine/online-subsystem-eos-plugin-in-unreal-engine)）
- 新しい方: Online Services EOS（[Online Services EOS プラグイン](https://dev.epicgames.com/documentation/en-us/unreal-engine/online-services-eos-plugins-in-unreal-engine)）

ログインの流れ。

1. 上の節どおり、ゲームが DCC Login でアクセストークンを取る
2. `EOS_Connect_Login` に `EOS_Connect_Credentials` を渡す。`Type` は `EOS_ECT_OPENID_ACCESS_TOKEN`、`Token` は DCC のアクセストークンそのもの（切らない）
3. 初めての人は `EOS_InvalidUser` が返る。コールバックの `ContinuanceToken` を `EOS_Connect_CreateUser` に渡して、Product User ID を作る
4. 以降の Game Services（Player Data Storage）はこの Product User ID に紐づく
5. セッションが切れる前に、リフレッシュした DCC アクセストークンで Connect も更新する

セーブの読み書き。

- SDK なら `EOS_PlayerDataStorage_ReadFile` / `EOS_PlayerDataStorage_WriteFile` に、`USaveGame` を直列化したバイトを渡す
- OSS なら `IOnlineUserCloud` の読み書き、新しい Online Services なら User File インタフェースを使う
- ファイル名は ASCII で 64 バイト以内（例: `SaveGame.sav`）

ローカルキャッシュと、オフラインの予備。

- EOS の `CacheDirectory` を、ゲームのセーブ用フォルダか一時フォルダに置く（公式の転送キャッシュ）
- それとは別に、同じ内容を `USaveGame` のローカル枠にも書く。ネットが無いときはローカルで続きを遊べるようにし、ログインできたときにクラウドへ送る。衝突したら、日付の新しい方を採るか、上書き前に確認する
- ローカル枠にも `DccSubject`（`sub`）を持たせ、別の部員でログインしたときは上書き前に確認する

Git をセーブ置き場にしない。

### EOS 側で後からやること（まだしない）
楓さんの承認のあと、Developer Portal で次を行う。この文書だけでは作らない。

1. 組織と製品「刻のカケラ」を登録する
2. Identity Providers に OpenID を追加する。確かめ方は UserInfo。URL は `https://id.shu-dcc.net/api/oidc/userinfo`。アカウント ID の欄は `sub`、表示名の欄は `preferred_username`（または `name`）
3. 使いたい Sandbox で、その OpenID を有効にする
4. 製品の Client ID / Client Secret（EOS 用。DCC のものではない）と、Player Data Storage 用の暗号化キーを発行する。値はチャットにもリポジトリにも載せない
5. 必要なら、DCC の運営へ「EOS のサーバが UserInfo を呼ぶ」と一声かける。新しいキーは不要

---

## 2. git.shu-dcc.net への複製

作成と公開範囲、LFS の扱いは、末尾の登録結果を正とする。以下は調査時の比較。

GitHub の https://github.com/kqede0113/shards-of-time を正本（`origin`）のままにする。今の push の流れを変えない。そのうえで、DCC Git にもコードと資料を置く。

URL: `https://git.shu-dcc.net/hiiragikaede1016/shards-of-time.git`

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

決まっていること: ログインは必須。セーブは EOS の Player Data Storage。DCC Git は非公開で、コードと資料だけ置く。

まだ決めていないこと。

1. 一度ログインした状態を残すか（`offline_access`）、起動のたびに取るか
2. EOS Developer Portal に製品を作ってよいか。作るなら、OpenID は UserInfo 経路で登録する（上の「EOS 側で後からやること」）
3. DCC の運営へ、「ゲーム必須ログイン」と「EOS が UserInfo を呼ぶ」ことを一声かけてよいか

## 承認が必要なこと（こちらではまだやらない）

済んでいるもの（DCC Devs 登録、DCC Git の作成、アクセスキー）は、末尾の登録結果を見る。

まだしていないもの。

1. EOS Developer Portal への組織・製品の登録、OpenID Identity Provider の追加、Sandbox での有効化
2. EOS 用の Client ID / Client Secret と、Player Data Storage 用の暗号化キーの発行。値はチャットにもリポジトリにも載せない。新しいキーを、こちらから勝手に作らない
3. 必要なら、DCC 運営への一声
4. UserInfo 経路が通らなかったときだけ、運営への RS256 追加の依頼、または中継の設置

キーや Portal の設定が必要になったら、そのときに改めて相談する。この文書だけでは、EOS 側には何も作らない。

## 登録結果（2026-11-29）
- DCC Devsに「刻のカケラ」を登録。種類は「ブラウザだけ」（Secretなし、PKCEのみ）
- Client ID: `dcc_6fOyh4k9pD4kJw1LsjlOy5eU`（公開値）
- Redirect URI: `http://127.0.0.1:17864/callback`
- Devsの画面上の許可範囲は openid・profile・dcc.student（自動付与で外せない）。ゲームからの認可リクエストでは `scope=openid profile` だけを要求する
- DCC Git: `hiiragikaede1016/shards-of-time`（非公開）を作成。remote名は `dcc`。DCC側が自動で `DCC-GIT-GUIDE.md` を1件コミットしているので、初回はそれを取り込んでからpushする
- DCC GitはLFS非対応（push時に LFS batch が not found）。DCCにはコードと資料だけを置く方針（2026-11-29決定）。`tools/push_dcc.sh` でLFSファイルを除いた最新状態を1コミットにまとめて送る。正本はGitHub
- ログインは必須、セーブは EOS Player Data Storage に置く方針に変更（2026-11-29）。EOS の製品登録とキー発行は未実施

## EOS 登録結果（2026-11-29）
- 組織 `kqede`、製品「Shards of Time」（`shardsoftime`）。Epic Account Services は使わない
- Product ID: `88b6e8e469c74370a08ec63d25248372`
- Sandbox: Live `9ff0525f0d49437a91dfdfaea5323dd3`（Dev/Stage はストア公開機能を使うまで無効のため Live を使用）
- Deployment: Live `849c4c482694488c95ded59a196354aa`
- Client:「Shards of Time Game Client」`xyza7891ASZ6fiTkVZRCAUAe409wir7r`、ポリシーは GameClient テンプレート（User required。Connect でログインしたプレイヤーとして Player Data Storage を使う）
- Identity Provider: OpenID「DCC Login」、UserInfo `https://id.shu-dcc.net/api/oidc/userinfo`、ID=`sub`、表示名=`preferred_username`、Live に紐づけ済み
- Client Secret と Player Data Storage 用の暗号化キー（64桁の16進、自前生成）はリポジトリに入れない。開発PCでは `Config/DefaultEngine.ini` ではなく、ローカル専用の設定（git管理外）に置く

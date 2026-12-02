# Tripo用素材

Tripo（画像から3D）にそのまま入れられる画像。1枚に1体、背景なし、影なし、文字なし。人型はAポーズで武器を持たない。武器は別に作る。

- 場所: docs/concept/tripo/<分類>/<名前>/
- ファイル: 背景透過は front.png、side.png、back.png、three_quarter.png。白背景は同じ名前の末尾に _white が付く
- 横ビューは左を向いている（体の左側が見える）。Tripoのマルチビューでは left の枠に入れる。right の枠は空けておく
- 4ビューそろっているものはマルチビュー、1〜2枚のものは斜め前の1枚で生成するのがおすすめ
- 一覧: [contact_sheet.jpg](concept/tripo/contact_sheet.jpg)、正面・横・背面の確認用: [turnaround_check.jpg](concept/tripo/characters/protagonist/turnaround_check.jpg)、幼なじみ（現在）との比較: [compare_with_friend.jpg](concept/tripo/characters/protagonist/compare_with_friend.jpg)
- リグを付けるときは spec を unreal にする（骨の名前がマネキンと同じになり、リターゲットの仕組みがそのまま使える。既定の tripo 仕様だと L_Thigh などの名前になって使えない）
- UEに入れるときの共通メモ: FBXかGLBで書き出し、スケールは1単位1cm。結晶やガラスはTripoのテクスチャのままだと濁るので、UE側で半透明マテリアルに差し替える

## 人物

| 名前 | フォルダ | ビュー | Tripoでの使い方 | ポリゴン目安 | リグ | UE取り込みメモ |
|---|---|---|---|---|---|---|
| 主人公 カエデ | characters/protagonist | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 25k三角形 | あり | PAWアバター（VRM）のデザインを幼なじみ3人と同じ絵柄で描き直した4視点。手は袖から出してある。人型。Tripoのオートリグ後、UEマネキンにリターゲット |
| 鐘つきのリン（過去） | characters/childhood_friend_past | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 25k三角形 | あり | フード付きマントは布。揺れはクロスかボーンで後付け |
| 鈴音（現代） | characters/childhood_friend_present | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 25k三角形 | あり | 人型。Tripoのオートリグ後、UEマネキンにリターゲット |
| RIN-06（未来） | characters/childhood_friend_future | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 25k三角形 | あり | 薄いケープは透過マテリアルで作り直す |

## ボス

| 名前 | フォルダ | ビュー | Tripoでの使い方 | ポリゴン目安 | リグ | UE取り込みメモ |
|---|---|---|---|---|---|---|
| 番人（刻守） | bosses/boss_guardian | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 50k三角形 | あり | 人型。Tripoのオートリグ後、UEマネキンにリターゲット |
| 番人 過去 黒騎士 | bosses/boss_era1 | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 50k三角形 | あり | 時計の針の大剣は武器として別に作る |
| 番人 現代 トレンチコート | bosses/boss_era2 | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 50k三角形 | あり | コートの裾はクロスで後付け |
| 番人 未来 回路スーツ | bosses/boss_era3 | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 50k三角形 | あり | 回路の光はエミッシブで後付け |
| 番人 廃墟 結晶の翼 | bosses/boss_era4 | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 60k三角形 | あり | 翼は別ボーン。結晶は半透明マテリアルに差し替え |
| 止まった時間 第1形態 | bosses/boss_final_humanoid | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 50k三角形 | あり | 腕の開きが浅いので、リグ前に肩を少し開く |
| 止まった時間 第2形態（巨大な顔） | bosses/boss_final_face | 正面、横、斜め前 | 斜め前の1枚 | 60k三角形 | なし | 背面ビューなし。背中側はシーンで見せない前提。表情はモーフで後付け |

## 中ボス

| 名前 | フォルダ | ビュー | Tripoでの使い方 | ポリゴン目安 | リグ | UE取り込みメモ |
|---|---|---|---|---|---|---|
| 残鐘の大振り子 | midbosses/midboss_era1_pendulum | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 40k三角形 | あり | 翼と振り子に独自ボーン |
| 雨籠の大傘 | midbosses/midboss_era2_umbrella | 正面、横、背面 | マルチビュー（正面・左・背面） | 40k三角形 | あり | 斜め前ビューなし。房はクロスかボーンで後付け |
| 環衛の巨機 | midbosses/midboss_era3_mech | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 50k三角形 | あり | 盾は別素材 midboss_era3_shield をソケットに付ける |
| 環衛の巨機の盾 | midbosses/midboss_era3_shield | 斜め前 | 斜め前の1枚 | 8k三角形 | なし | 窓の部分は抜く。手のソケットに付ける |
| 十二刻の巨兵 | midbosses/midboss_era4_giant | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 60k三角形 | あり | 背中の大きな文字盤は弱点。別メッシュに分けると扱いやすい |

## 雑魚敵

| 名前 | フォルダ | ビュー | Tripoでの使い方 | ポリゴン目安 | リグ | UE取り込みメモ |
|---|---|---|---|---|---|---|
| 錆びた衛兵 | enemies/era1_rusted_guard | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 12k三角形 | あり | 盾と武器は持たせていない。盾は必要なら別に作る |
| 振り子コウモリ | enemies/era1_pendulum_bat | 正面、横、斜め前 | 斜め前の1枚 | 5k三角形 | あり | 中ボスの残鐘の大振り子と形が近い。大きさと色で分ける |
| 砂時計スライム | enemies/era1_hourglass_slime | 正面、斜め前 | 斜め前の1枚 | 4k三角形 | なし | 分裂と変形はモーフかスケールで表現 |
| 止まり傘 | enemies/era2_stopped_umbrella | 正面、斜め前 | 斜め前の1枚 | 8k三角形 | なし | 横ビューは斜め前と同じに見えたため外した。下の毛は透過マスクで軽くする |
| 信号の亡霊 | enemies/era2_signal_ghost | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 10k三角形 | あり | 体の糸は半透明マテリアル。信号の色はマテリアルで切り替え |
| 改札ゴーレム | enemies/era2_ticket_golem | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 12k三角形 | あり | 胸の時計が弱点。別マテリアルにする |
| 巡回ドローン（1機） | enemies/era3_patrol_drone | 正面、横、斜め前 | 斜め前の1枚 | 4k三角形 | なし | プロペラは別メッシュにして回転させる。群れはインスタンスで並べる |
| シールド・オートマタ | enemies/era3_shield_automaton | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 12k三角形 | あり | 盾は持たせていない。前面の盾は midboss_era3_shield を縮めて流用できる |
| データの幽霊 | enemies/era3_data_ghost | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 8k三角形 | あり | グリッドは半透明マテリアル。出現演出はディゾルブで |
| 止まった秒（1体） | enemies/era4_stopped_second | 正面、斜め前 | 斜め前の1枚 | 3k三角形 | なし | 最終戦の第2形態でも使う。群れはインスタンスで並べる |
| 文字盤の番兵 | enemies/era4_dial_sentinel | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 15k三角形 | あり | 背中の文字盤が弱点。剣は持たせていない |
| 結晶の残響（錆びた衛兵の結晶版） | enemies/era4_crystal_echo | 正面、横、背面、斜め前 | マルチビュー（正面・左・背面） | 12k三角形 | あり | 錆びた衛兵と同じリグを使える。半透明マテリアルに差し替え |

## 武器

| 名前 | フォルダ | ビュー | Tripoでの使い方 | ポリゴン目安 | リグ | UE取り込みメモ |
|---|---|---|---|---|---|---|
| 刻針の双剣（1本） | weapons/past_kokushin_blade | 横、斜め前 | 斜め前の1枚 | 5k三角形 | なし | 双剣は1本だけ作り、左右に複製する |
| 鐘鉄の双剣（1本） | weapons/past_kaneetsu_blade | 横、斜め前 | 斜め前の1枚 | 5k三角形 | なし | 柄の鈴は別メッシュにすると揺らせる |
| 月影の双剣（1本） | weapons/past_tsukikage_blade | 横、斜め前 | 斜め前の1枚 | 4k三角形 | なし | 双剣は1本だけ作り、左右に複製する |
| 刻銃セコンド | weapons/present_sekondo_pistol | 横、斜め前 | 斜め前の1枚 | 6k三角形 | なし | 銃口の位置にソケットを置く |
| 雨止めのライフル | weapons/present_ameyoke_rifle | 横、斜め前 | 斜め前の1枚 | 8k三角形 | なし | 銃口の位置にソケットを置く |
| 駅時計の散弾 | weapons/present_ekidokei_shotgun | 横、斜め前 | 斜め前の1枚 | 8k三角形 | なし | 銃口の位置にソケットを置く |
| 初炎の環 | weapons/future_shouen_ring | 横、斜め前 | 斜め前の1枚 | 4k三角形 | なし | 手首に付ける術式環。炎はナイアガラで後付け |
| 凍刻の環 | weapons/future_toukoku_ring | 斜め前 | 斜め前の1枚 | 4k三角形 | なし | 横ビューなし。冷気はナイアガラで後付け |
| 雷鳴の環 | weapons/future_raimei_ring | 横、斜め前 | 斜め前の1枚 | 4k三角形 | なし | 雷はナイアガラで後付け |
| 結晶化した双剣（1本） | weapons/crystal_blade | 横、斜め前 | 斜め前の1枚 | 5k三角形 | なし | 結晶は半透明マテリアルに差し替え |
| 結晶化した銃 | weapons/crystal_gun | 横、斜め前 | 斜め前の1枚 | 6k三角形 | なし | 結晶は半透明マテリアルに差し替え |
| 結晶化した環 | weapons/crystal_ring | 横、斜め前 | 斜め前の1枚 | 6k三角形 | なし | 結晶は半透明マテリアルに差し替え |

## アイテム

| 名前 | フォルダ | ビュー | Tripoでの使い方 | ポリゴン目安 | リグ | UE取り込みメモ |
|---|---|---|---|---|---|---|
| 懐中時計 | items/pocket_watch | 斜め前 | 斜め前の1枚 | 3k三角形 | なし | ふたは別メッシュにすると開閉できる。鎖は簡略化してよい |
| 刻砂の小瓶 | items/tokisuna_vial | 斜め前 | 斜め前の1枚 | 2k三角形 | なし | ガラスはTripoが苦手。瓶は自作し、中の砂だけ使うのも手 |
| 時の雫 薬草茶（過去） | items/drop_tea | 斜め前 | 斜め前の1枚 | 2k三角形 | なし |  |
| 時の雫 缶コーヒー（現代） | items/drop_coffee | 斜め前 | 斜め前の1枚 | 2k三角形 | なし |  |
| 時の雫 ナノ剤（未来） | items/drop_nano | 斜め前 | 斜め前の1枚 | 2k三角形 | なし | ガラスと液体は半透明マテリアルに差し替え |
| 鐘の鍵（過去） | items/bell_key_past | 斜め前 | 斜め前の1枚 | 2k三角形 | なし |  |
| 鐘の鍵（現代） | items/bell_key_present | 斜め前 | 斜め前の1枚 | 2k三角形 | なし |  |
| 鐘の鍵（結晶） | items/bell_key_crystal | 斜め前 | 斜め前の1枚 | 2k三角形 | なし | 半透明マテリアルに差し替え |
| 結晶片 | items/crystal_shard | 斜め前 | 斜め前の1枚 | 1k三角形 | なし | 半透明マテリアルに差し替え |
| 消えたものの結晶 | items/lost_crystal | 斜め前 | 斜め前の1枚 | 3k三角形 | なし | 中の時計は別メッシュにして結晶を半透明にすると見栄えがよい |
| リンの声の結晶 | items/voice_crystal | 斜め前 | 斜め前の1枚 | 2k三角形 | なし | 中の鈴は別メッシュにして結晶を半透明にすると見栄えがよい |
| 木箱 | items/wooden_box | 斜め前 | 斜め前の1枚 | 1k三角形 | なし | ふたは別メッシュにすると開閉できる |

## これから作るモデルは Smart Mesh P2.0（2026-12-02 の方針）

- 時計台・建物・小物・番人の体など、これから Tripo で作るモデルは、Smart Mesh（P シリーズ）の P2.0 で、Quad と目標ポリゴン数を指定してゲーム用メッシュで出す（公式: https://www.tripo3d.ai/product-doc/ai-3d-models/p-series-smart-mesh ）
- 今の Tripo Studio のツール（MCP の tripo_image_to_model。新しい API キーは作らない）で指定できることを確かめた: `family: smart_mesh`、`model_version: Nexus-v2.0-20260801`（P2）、`quad: true`、`face_limit`（Nexus v2 の上限は Quad で 25,000 面、三角で 50,000 面）
- 目安（三角形の数）: 建物・時計台 1万〜3万 → Quad の `face_limit` 5,000〜15,000、小物 2千〜8千 → Quad の `face_limit` 1,000〜4,000（Quad 1 面 ≒ 三角 2 つ）
- テクスチャは今までどおり `texture: true`、`pbr: true`、`texture_quality: standard`（2K）
- これまでに HD v3.1 で作ったもの（番人の剣、自動販売機）は、そのまま使う

## 2026-12-02 r12: Smart Mesh P2.0 で作ったもの（Tripo の使用 9 回）

設定はすべて `family: smart_mesh`、`model_version: Nexus-v2.0-20260801`、`quad: true`、`texture: true`、`pbr: true`、`texture_quality: standard`（画像から 3D）。
出てくるのは FBX（色・ラフネス・メタリック・法線が別々の 2K 画像）。`tools/blender/convert_tripo_fit.py`（FBX 対応、ORM を合成）で UE 用にし、`tools/unreal/import_tripo_r12.py` で取り込む。変換（向き 180 度）のあとのメッシュの正面は -X（写真で確かめた）。

| 参照画像 | face_limit | できた面（四角 + 三角） | 三角に直すと | UE での名前・使い方 |
|---|---|---|---|---|
| present_clocktower | 15000 | 9,030 + 2,995 = 12,025 | 21,055 | SM_TP_Present_ClockTower（10.2×9.9×33.6m）。仮の箱と差し替え、文字盤を南へ。針の BP（Clock_PresentTower）を文字盤に重ねた（tools/unreal/align_present_clock.py） |
| ruins_clocktower | 15000 | 11,849 + 4,907 = 16,756 | 28,605 | SM_TP_Ruins_ClockTower（25.5×25.1×36m）。今の塔と差し替え |
| ruins_building_a | 10000 | 5,970 + 3,108 = 9,078 | 15,048 | SM_TP_Ruins_Bldg_A。廃墟の通り B（+y 側、x -82m） |
| ruins_building_b | 10000 | 5,855 + 3,238 = 9,093 | 14,948 | SM_TP_Ruins_Bldg_B。廃墟の通り B（-y 側、x -124m） |
| future_building_a | 10000 | 8,197 + 2,804 = 11,001 | 19,198 | SM_TP_Future_Bldg_A（高さ 38m）。未来の通り B（+y 側、x -58m） |
| future_building_b | 10000 | 6,512 + 6,223 = 12,735 | 19,247 | SM_TP_Future_Bldg_B。未来の通り B（-y 側、x -96m） |
| vending_machine_nobin | 3000 | 2,205 + 721 = 2,926 | 5,131 | SM_TP_Present_VendingMachine（1.25×1.0×1.72m）を作り直し。正面を道へ |
| guardian_body_front | 12000（symmetry なし） | 10,352 + 3,518 = 13,870 | 24,222 | 番人の体。下の骨入れへ |

- 骨入れ（9 回目）: `tripo_rig_model`、`topology: biped`、`spec: unreal`。骨は前の番人と同じ 80 本・同じ名前だったので、`tools/blender/convert_tripo_rigged.py`（FBX 対応、身長 1.75m、向き -90 度）→ `tools/unreal/reimport_characters.py`（Saved/reimport_only.txt に SK_Guardian_Future）で、今の SK_Guardian_Future のスケルトンに取り込み直した。テクスチャも同じ名前で替えたので、マテリアルはそのまま。斬る・突進・時の環・歩き・走りのアニメはそのまま動く
- face_limit は目安で、廃墟の時計台は少し超えた（16,756 面）。どれも Nanite
- 写真: `Saved/Screenshots/review_20261201/after_r12_A_present`（時計台）、`after_r12_A_ruins`、`after_r12_vending`、`before_r12_body_* / after_r12_body_*`（体の寄りと構え・突進・時の環・走り）

### 点検（blender-skills の blender-asset-qa、2026-12-02）

- `tools/blender/qa_models.py` で、UE に出した FBX 8 つを `qa_check.py --profile game` にかけた
- 直したもの（`tools/blender/mesh_cleanup.py` を変換のときに通す）: 同じ位置の頂点、つぶれた面、重なった同じ面、はぐれた頂点、面の向きのそろえ。自販機は、はぐれた頂点が大きさの計算を狂わせていて実際は 0.6m 幅だったので、掃除を大きさ合わせの前にして 0.68×0.94×1.85m にした
- 認めた（直していない）もの: 面の巻き方のずれ・重なった面（AI メッシュの閉じていない所。直すにはリトポと焼き直しが要る）→ その代わり、Tripo の r12 の MI と番人の MI だけ両面描画にして、穴に見えないようにした。廃墟の浮いた小さな部品は蔦・瓦礫・結晶の作り込み。「テクスチャのファイルが無い」は Blender の中の参照で、UE は _tex/ を取り込むので関係ない

## 2026-12-02 r14: 目立つ建物 4 つと NPC（Tripo の使用 r14 で 17 回、r12 からの通算 26 回）

### 建物（文字から 3D、4 回）

設定は r12 と同じ Smart Mesh P2.0（`Nexus-v2.0-20260801`、`quad`、`texture`、`pbr`、`standard`）、`face_limit` 10,000〜15,000。
`tools/blender/convert_tripo_fit.py` に `TRIPO_WEATHER=1` を付けて、blender-skills の smart_material（角の擦れ・汚れ・埃）を掛けてから色・ラフネス・メタリックを 2K に焼き直した（bake_maps、GPU）。
取り込みは `tools/unreal/import_tripo_r14.py`（向きの直しは Saved/tripo_r14_yaw.txt）。Blender の手組みの同じ建物は `world_districts.TRIPO_LANDMARKS` で外した。

| UE での名前 | 時代・場所 | 大きさ | 面（四角+三角） | 三角に直すと |
|---|---|---|---|---|
| SM_TP_Present_Station | 現代・区画 C（駅） | 12.6×13×6.9m | 11,580 | 21,155 |
| SM_TP_Past_WaterMill | 過去・区画 D（水車小屋） | 11.9×12×14m | 13,319 | 23,746 |
| SM_TP_Present_HighSchool | 現代・区画 E（学校） | 43.7×16.6×18m | 16,293 | 28,990 |
| SM_TP_Past_Archive | 過去・区画 E（記録館） | 25.5×14.8×22m | 12,901 | 21,907 |

### NPC（画像から 3D 8 回 + 骨入れ 5 回）

参照画像は `Art/Reference/npc/tripo/`（未来の文と咲は `tripo_aged/` の白髪を強めた版。`tools/textures/age_npc_ref.py`）。`face_limit` 10,000。
骨入れは `tripo_rig_model`（`biped`、`spec: unreal`）。モデルと骨入れのタスクの ID は `Saved/tripo_r14_npc.json`。

| 人 | 3D | 骨 |
|---|---|---|
| 未来の咲（加齢）・透・和久・文（加齢） | できた | 入れた |
| 過去の凪 | できた | 入れた |
| 過去の拓・恵・灯 | できた | クレジット切れで未 |
| 現代・廃墟の 8 人 | クレジット切れで未（画像のアップロードまで済み） | ― |

- 2026-12-02 19:10 ごろ、Tripo のクレジットが足りなくなった（`insufficient_balance`）。残りは、クレジットが戻ってから `tripo_get_model_task_by_idempotency_key` で前の key（`sot-r14-npc-<名前>`、骨は `sot-r14-npc-rig-<名前>`）に何も無いことを確かめて、末尾に `-2` を付けた key で投げ直す
- UE への取り込み（r15）: 骨を入れた 5 体を `tools/blender/convert_tripo_rigged.py`（身長 凪 1.62・咲 1.55・透 1.70・湧 1.68・文 1.56m、向き -90 度）→ `tools/unreal/import_npc_r14.py` で取り込み、マネキンの待機（MM_Idle）をリターゲットして、docs/NPC案.md の地区に立たせた（Slice/NPC、Data Layer は時代ごと）。過去の凪 = F 外れの森、未来の咲 = F、未来の湧 = D 水路、未来の文 = E 書庫の丘、未来の透 = A 塔の広場
- **2026-12-02 の Tripo の使用（すべて）**: 26 回（r12: 画像から 3D 8 回 + 骨入れ 1 回、r14: 文字から 3D 4 回、画像から 3D 8 回、骨入れ 5 回）。クレジット切れで受け付けられなかった 11 回（画像から 3D 8、骨入れ 3）は数えていない。16 人のうち 3D 化 8 人・骨入れ 5 人・UE に立たせたのは 5 人。残り 11 人は、クレジットが戻ってから

## 2026-12-02 r16（Tripo の使用 0 回。今日の累計 26 回のまま）

- 水晶の形違いを Smart Mesh P2.0 で作ろうとしたが、1 回目（文字から 3D、テクスチャなし、face_limit 3000）で `insufficient_balance`。受け付けられていないので数えない。水晶は Blender で手続き的に作った（docs/単色オブジェクト一覧.md）
- NPC の残り:
  - 過去の拓・恵・灯（3D 化済み、骨入れがクレジット切れ）: 骨入れ前のモデルを落とし（ダウンロードはクレジットを使わない）、`tools/blender/rig_by_transfer.py` で、体つきの近い骨入りの人（拓 ← 未来の透、恵 ← 未来の湧、灯 ← 未来の文）から同じ 80 本の骨と重みを写して骨を入れた。待機アニメで体が崩れないことを写真で確かめた
  - 現代の 4 人（透・湧・文・咲）: **仮置き**。未来の同じ人の体を使う（文と咲は白髪のまま）。クレジットが戻ったら `Art/Reference/npc/tripo/present_*.png`（アップロード済み）から作り直す
  - 廃墟の 4 人の残響: **仮置き**。未来の体を全身の結晶（MI_RCrystalClear、動かない）にした。NPC案の「体の一部が結晶化」は、クレジットが戻ってから
  - これで 16 人すべてが各時代の地区に立っている（`tools/unreal/import_npc_r14.py`、Slice/NPC）。M_Crystal は骨入りのメッシュにも使えるようにした

## 2026-12-02 r18: NPC の仮置きの差し替え（Tripo 0 回）

- 現代の文・咲: 未来の体（白髪）から、頭の白〜灰色の面を「Hair」スロットに分け（`tools/blender/npc_variant.py hair`）、濃い茶に染めるマテリアル `M_NPCHairTint`（`tools/unreal/setup_npc_hair.py`）で若い姿にした。現代の透・湧は未来の体のまま（参照画像を加齢させていないので、見た目の年の差は小さい）
- 廃墟の 4 人の残響: 未来の体の下半身（高さの 4 割より下）と、体のところどころを「Crystal」スロットに分けて結晶（MI_RCrystalClear）にした（`npc_variant.py echo`）。NPC案の「体の一部が結晶化」の形。止まったまま
- 写真: `after_r18_npc_present_aya` / `_saki`、`after_r18_npc_ruins_aya_echo` / `_tooru_echo`

## 2026-12-03 r19: 現代の 4 人を、それぞれの参照画像から（Blender だけで）

- Tripo は使わない（クレジット切れ、購入・新規アカウントなし）。体は未来の同じ人（骨入り）を使い、色をその人の現代の参照画像（`Art/Reference/npc/tripo/present_*.png`、正面の A ポーズ）から焼き込んだ
  - `tools/textures/npc_ref_alpha.py`: 参照の背景を透明にし、人の外接矩形を出す（背景のむらを拾わないよう、前景の点が 8 つ以上ある列・行だけで決める）。後ろ用に、色だけのぼかし版も作る
  - `tools/blender/npc_reference_bake.py`: 正面（-Y）を向いた面に参照画像を正面から投影し、後ろを向いた面にはぼかし版を左右反転で投影して、元の色テクスチャ（UV）へ焼き込む（Cycles）。横の面と背景の所は元の色
  - 頭の後ろ向きの面は「Hair」スロットに入れ、`M_NPCHairTint`（ほぼ一様な濃い茶）で塗る（テクスチャの UV が前後で重なっていて、顔の模様が後ろに出たため）
- 結果: 透＝白いシャツと革のエプロン、湧＝緑のジャケットとグレーのパーカー・長靴、文＝赤いカーディガンとベージュのズボン、咲＝緑のベストとチェックのシャツ。顔も参照の若い顔になった。体の形（服の丈・シルエット）は未来の体のまま。参照の背景を近くの服の色で埋めてから投影したので、未来の体の方が広い所（文の白衣の裾など）も参照の服の色になる
- 写真: `after_r19_NPC_Present_*_front` / `_back`
- **体の形も参照に寄せた**（r19、`tools/textures/npc_ref_spans.py` → `tools/blender/npc_reshape.py`）: 参照画像の正面の輪郭（行ごとの前景の区間）を出し、未来の体の頂点のうち、正面から見て輪郭の外にあるものを左右だけ動かして輪郭の内側へ入れた（奥行きと骨の重みはそのまま）。白衣の裾・コートの広がり・ポケットのふくらみがすぼまり、カーディガンとズボン、エプロン、ベストの輪郭に近づいた（動かした頂点 透 878・湧 627・文 337・咲 540、それぞれ約 1 万のうち）。整えた体は `Art/Tripo/r14_npc/present_*.blend`、そこから焼き込みと Hair スロット分けと書き出し

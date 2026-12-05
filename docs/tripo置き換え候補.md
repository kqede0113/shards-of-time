# Tripo 置き換え候補（2026-12-03）

楓さんの問い「単調な Blender 作のオブジェクトを全部 Tripo で作り直せるか」への、いまの一覧。

**この文書は候補だけを書く。今は作り直さない。** Tripo のクレジットは 2026-12-02 に切れている（文字から 3D を 1 回試して `insufficient_balance`）。チャージするかどうかは楓さんの判断待ち。戻ったら、下の優先度の順で、同じ場所・大きさに差し替える。

参照: [単色オブジェクト一覧](単色オブジェクト一覧.md)、[Tripo用素材](Tripo用素材.md)、[マップ設計](マップ設計.md)。水晶のセットは `tools/unreal/place_crystal_set.py` に、置き場所と名前がまとめてある。

禁止: 新しいアカウントやキーを作らない。有料のプランに入らない。エンジンは上げない。楓さんの Blender（ruins_kit）と Tripo Bridge のパネルには触れない。

## 方針

- 対象は、Blender で箱や手続きで組んだ、繰り返しが多く単調に見えるもの。Tripo や CC0 で質感まで付いているものは、ここには入れない（中央の時計台 4 時代、過去・現代の Tripo の家、未来・廃墟の Tripo ビル A/B、自動販売機、街灯の一部など）
- 地形（棚田、坂、川、遠景の山、霞）や、意図して単純な物（時計の針、光そのもの）は対象外
- 作物と森の層は立体はあるが、同じ型の繰り返しなので C に置く
- 直すときは Smart Mesh を使い、同じソケットに差し替える。4 時代で破綻しないこと、浮き・埋まりなし、fps は 60 を下回らないこと

優先度: A = 遊ぶ人の目に大きく入る／ B = 背景や中くらい／ C = 小さくてもよい、または今のままでも遊べる

## 一覧

種類は 18。メッシュの型は、時代違いをまとめて数えると約 40、時代を別々に数えると約 90。

| 優先 | 名前（メッシュ） | 時代 | いまの状態 | メモ |
|---|---|---|---|---|
| A | 町の家キット `SM_Town_T0〜T3` | 4 時代 | Blender の手続き。高さ違い 4 型を繰り返して、段々の丘の家並み（1 時代あたり 600 棟前後）を埋めている | **いちばん目立つ。** 通りや鳥瞰で同じ窓・屋根が並ぶ。種類を増やすのが先 |
| A | 通り B の家 `SM_Town_B_*` | 4 時代 | Blender。大通りの両側を隙間なく埋める用 | 過去・現代は、Tripo の家を広場に近い一軒だけ残し、繰り返しはこのキット |
| A | 廃墟の抜け殻キット `SM_Ruins_Bldg_0〜4` | 廃墟 | Blender の箱に窓の穴。蔦の質感は済み | Tripo の廃墟ビルは A/B の 2 種だけ。密度の大半はこのキット |
| A | 未来のビルキット `SM_Future_Bldg_0〜4` | 未来 | Blender の箱に光る窓 | Tripo は A/B の 2 種だけ。同じ理由でキットが残る |
| A | 水晶のセット `SM_CrystalSet_Pillar` / `_Cluster` / `_Shards` / `_Fallen` / `_Mound` | 廃墟中心、塔の根元と道ばた | r16 でクレジットが切れたため、Blender の手続きで仮置き。マテリアルは新しい水晶（屈折・文字盤・発光）済み | クレジットが戻ったら最初に差し替えやすい。形のバリエーション用 |
| A | 結晶の大木 `SM_Ruins_CrystalTree` | 廃墟（塔の根元など） | 横に突き出る針を消して Blender で作り直した幹と根 | 同じメッシュが複数箇所。形の単調さを Tripo で解く |
| B | 宙で止まった瓦礫 `SM_Ruins_FloatingRubble`（と `_2`） | 廃墟 | Blender の箱の集まり（テクスチャ付き） | 空中に浮かぶ目印。形が箱っぽい |
| B | 瓦礫の山 `SM_Ruins_RubblePile`、電柱 `SM_Ruins_Pole` | 廃墟 | Blender の箱 | CC0 の電柱や瓦礫でもよい |
| B | 遠景の町 `SM_DistTown_C〜F_*`、`SM_Dist_C〜F_*` | 4 時代 | Blender で薄く作った街の塊 | 遠く用なので解像度は低くてよい。同じ塊の繰り返しが目立つ所だけ |
| B | 広場の文字盤の柱（`world_terraces.plaza_dial`） | 4 時代 | Blender。人の背より高い柱の環（現代は台座と柱頭付き、高さ 3〜4m） | 広場の中心の目印。時代ごとの意匠を、箱の積み上げ以上にしたい |
| B | 区画の目印（北の丘の塔 `SM_Land_NorthTower_*`、給水塔 `SM_Land_WaterTower_*`、西の門 `SM_Land_WestGate_*`） | 4 時代 | Blender の地物 | 通りの先に見える目印。単調だと見通しの効果が弱い |
| B | 崖と擁壁の家並みの部材 `SM_Town_Cliff_*` | 4 時代 | Blender | 段々の丘の側面。地形と一体なので、差し替えは慎重に |
| B | 未来の小物 `SM_Future_HoloKiosk` / `SecurityGate` / `TimePole` / `Drone` / `TowerHall` / `GreenPod` | 未来 | Blender のキット | 時報機や操作盤など、一部はすでに Tripo あり。残りの箱を対象に |
| B | 廃墟の車 `SM_Ruins_Car`、止まった時計 `SM_Ruins_StoppedClock` | 廃墟 | Blender | 通りのアクセント |
| B | 過去の井戸 `SM_Past_Well`、門 `SM_Past_Gate` | 過去 | Blender のキット | 広場まわり。屋台やランタンは Tripo 済み |
| B | 現代のベンチ・花壇・柵・横断歩道など（`SM_Present_Bench` / `Planter` / `Fence` / `Crosswalk` ほか、Tripo に無いもの） | 現代 | Slice の Blender キット | 駅・自販機・街灯の一部は Tripo 済み |
| C | 作物と株 `SM_Crop_*` / `SM_Tuft_*` | 田畑・草地 | Blender の手続き。高さの差はある | 数が多い。差し替えるなら種類を少し足す程度でよい |
| C | カケラ `SM_Kakera`、声の結晶の台など | 共通・廃墟 | 小物 | 手元でよく見るが、小さい |

## 対象外（今は直さない）

- 中央の時計台 4 時代（`SM_TP_*_ClockTower`。現代は中に 2 階の部屋を足してある）
- Tripo 済みの家・ビル・駅・自販機・街灯・看板・屋台・ランタン・水車・時報機・歯車・制御盤
- キャラと武器（カエデ、リン、鈴音、RIN-06、番人の剣、既存の敵）
- 地形メッシュ（`SM_World_Terrain` / `Roads` / `River`、棚田、外周 `SM_Out_*`、遠景の土地 `SM_FarLand_*`）
- 時計の針（意図して単色の鉄）
- 光そのもの（ネオン、窓の光、予告の円）
- すでに質感を付けた葉・蔦・草地

## クレジットが戻ったあとの順（案）

1. 水晶のセット 5 種（置き場所のスクリプトがすでにある）
2. 結晶の大木
3. 町の家キット T0〜T3 と通り B（各時代 3〜5 種を足し、繰り返しを崩す）
4. 廃墟の抜け殻・未来のビルの追加種（今は Tripo が 2 種だけ）
5. 広場の文字盤の柱、通りの先の目印（北の塔・給水塔・西の門）
6. 瓦礫、電柱、宙の瓦礫、残りの小物
7. 遠景の町（目立つ角度だけ）

参照画像が要るものは、[単色オブジェクト一覧](単色オブジェクト一覧.md) の「参照画像が必要なもの」と `Art/Reference/` を使う。家キットの追加種も、正面〜斜め前の無地背景の画像があると作りやすい。

## 数のまとめ

- 候補の種類: **18**
- 上位（A）: **6**（町の家キット、通り B、廃墟の抜け殻キット、未来のビルキット、水晶セット、結晶の大木）
- 作り直しはしていない。チャージの判断を待つ

## 2026-12-04 方針の広がり（楓さん）

これまで Blender で作ってしまったモデルも同じ方針にする。Tripo で生成したものか、拾ってきた（ライセンスの問題ない）3D モデルに置き換える。**置き換えは実行しない。** Tripo のクレジットは切れたまま。購入もアカウント作成もしない。部室PCの Blender（ruins_kit）と Tripo Bridge には触れない。

上の 18 種はそのまま優先候補。以前「対象外」にしたうち、出どころが Blender のものを、下に足す。CC0 の小物と、すでに Tripo のキャラ・建物は対象外のまま。

| 優先 | 名前（メッシュ） | 出どころ | メモ |
|---|---|---|---|
| A | 番人の仮面 SM_Guardian_Mask | Blender（	ools/blender/make_guardian_mask.py、2026-12-03） | 時計盤のガラスの仮面。E02 で目の前に出る。素顔は見せない |
| B | 番人の針の剣 SM_Guardian_HandHour / SM_Guardian_HandMinute、SM_Guardian_SwordHour / SM_Guardian_SwordMinute | Blender（uild_guardian_blades.py） | 古い塔時計の針を剣にしたもの。カエデの双剣は Tripo 済みなので、こちらだけ候補 |
| B | 分解の欠片 SM_PolyShard | Blender（make_poly_shard.py） | Niagara の三角形パーティクル用。形は単純でよいが Blender 製 |
| B | 時計の部品 SM_Clock_Face / SM_Clock_Hand* | Blender（uild_clock_parts.py） | 針は意図して単色。文字盤は見える |
| B | 結晶の門 SM_Ruins_CrystalGate、単純な結晶 SM_Ruins_Crystal | Blender（uild_ruins_kit.py） | 水晶セットと同じ系統 |
| B | 現代の時計台の 2 階の部屋 SM_Present_TowerRoom | Blender（uild_world.py） | Tripo の塔の内側。外からは見えにくい |
| C | 地形 SM_World_Terrain / SM_World_Roads / SM_World_River、外周 SM_Out_*、遠景の土地 SM_FarLand_* | Blender | 土地そのもの。小物のように差し替える対象ではない。候補としては残すが、優先は低い |

### 優先リストとの並び

作業の順は変えない。E02（LS_RinVanish の直しと movie_rin_vanish.mp4）→ 剣の振り → 戦闘の手触り → 心情連動の天気 → カエデの見た目 → 街 → RIN-06 の足。この一覧は、その横で更新するだけ。街のクオリティを上げるときも、新しい形を Blender でいちから作らない。

### 数（2026-12-04 時点）

- 以前の候補: 18 種（上位 A は 6）
- 今回足した Blender 製: 7 行（仮面、針の剣、分解の欠片、時計部品、結晶の門と単純な結晶、塔の 2 階、地形）
- 置き換えの実行: なし

## 2026-12-05 楓さん「あったら Tripo で、ガンガン進めて」

- Tripo は文字から 3D を 2 回試し（HD v3.1 と、いちばん安い Smart Mesh・テクスチャなし）、どちらも `insufficient_balance`。何も使われていない。買わない決まりなので、もう一つの道（ライセンスの問題ない拾い物、Poly Haven の CC0）で進めた
- 差し替えた（`tools/unreal/swap_blender_props_cc0.py`、変換は `tools/blender/convert_cc0_multi.sh` の末尾）:
  - 廃墟の電柱 `SM_Ruins_Pole` 10 本 → `SM_CC0_ElecPoleA / B / C`（変圧器・ヒューズ・腕木つきの組み上がった電柱。1.4 倍で 8.4m、3〜7 度傾ける）
  - 廃墟の車 `SM_Ruins_Car` 1 台 → `SM_CC0_CoveredCar`（ほかの廃墟の車と同じ）
  - 現代の通りの西の端の柵 `SM_Present_Fence` → `SM_CC0_RoadBarrier` 9 個
- 見送り: 金網のフェンス（半透明の網と UV の回転が要る）、過去の門（20m × 9m の町の門に合う素材が無い）、瓦礫の山（苔の岩は廃墟のコンクリートの瓦礫に合わない）、未来の物（CC0 に近未来の写実的な素材がほぼ無い）、家とビルのキット（Poly Haven の建物は外壁のモジュールだけ）
- 残りは Tripo のクレジットが戻ったら、上の順で

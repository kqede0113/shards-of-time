(fn EnemyTick (DeltaSeconds)
  ;; 敵の移動（2026-12-05 に lisp へ書き起こし。中身は前と同じで、動き出す高さだけ変えた）
  ;;   z が -60000 より上なら動く（前は -1000。街の段々の地区（z -4200 まで）と、地下の部屋の中ボスも動くように）
  ;;   しまってある敵は本来の位置の 100000 下（通しプレイの進行役が上げる）
  ;;   はじめて動いたときの高さを HomeZ に覚え、その高さ + Hover で浮く。1800 以内なら近づき、150 以内なら毎秒 25 のダメージ
  ;;   Era_Past の敵は過去でだけ、ほかの敵は過去以外で動く
  (bind pl (ゲーム|GetPlayerCharacter 0))
  (bind (px py pz) (演算|ベクター|BreakVector (Transformation|GetActorLocation pl)))
  (bind (x y z) (演算|ベクター|BreakVector (Transformation|GetActorLocation)))
  (bind homez (変数|デフォルト|HomeZを取得))
  (bind active (> z -60000.0))
  (bind basez (演算|Float|SelectFloat z homez (and active (< homez -90000.0))))
  (bind dv (演算|ベクター|MakeVector (- px x) (- py y) 0.0))
  (bind dist (演算|ベクター|VectorLength dv))
  (bind eraok (== (アクタ|ActorHasTag :Tag "Era_Past") (== (クラス|BPEraManager|CurrentEraを取得 (変数|デフォルト|EraMgrを取得)) 0)))
  (bind live (and active eraok))
  (bind movef (演算|Float|SelectFloat 1.0 0.0 (and live (and (< dist 1800.0) (> dist 130.0)))))
  (bind (sx sy sz) (演算|ベクター|BreakVector (* (演算|ベクター|Normalize dv) (* (* (変数|デフォルト|Speedを取得) DeltaSeconds) movef))))
  (bind hover (変数|デフォルト|Hoverを取得))
  (bind bob (* (演算|三角関数|Sin(Degrees) (* (ユーティリティ|タイム|GetGameTimeinSeconds) 180.0)) (演算|Float|SelectFloat 20.0 0.0 (> hover 0.0))))
  ;; 2026-12-05: はじめて動いたときの位置を StartLoc に覚える（カエデが倒れたら ReturnHome でここへ戻る）。HomeZ を書く前に
  (変数|デフォルト|SetStartLoc (演算|ベクター|SelectVector (Transformation|GetActorLocation) (変数|デフォルト|StartLocを取得) (and active (< homez -90000.0))))
  (変数|デフォルト|SetHomeZ basez)
  (Transformation|SetActorLocation :NewLocation (演算|ベクター|MakeVector (+ x sx) (+ y sy) (演算|Float|SelectFloat (+ (+ basez hover) bob) z active)) :bSweep false :bTeleport true)
  (Transformation|SetActorRotation :NewRotation (演算|ローテータ|MakeRotfromX dv) :bTeleportPhysics true)
  (ゲーム|ダメージ|ApplyDamage :DamagedActor pl :BaseDamage (演算|Float|SelectFloat (* DeltaSeconds 25.0) 0.0 (and live (< dist 150.0))) :DamageCauser self))

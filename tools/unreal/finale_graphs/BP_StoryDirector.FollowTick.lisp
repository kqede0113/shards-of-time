(fn FollowTick (DeltaSeconds)
  ;; 現代の章で、鈴音がカエデのうしろをついて来る（現代のときだけ見える）。遠く離れたら（移動のあと）すぐそばへ
  (bind sz (変数|デフォルト|Suzuneを取得))
  (if (and (変数|デフォルト|FollowSuzuneを取得) (ユーティリティ|IsValid sz))
    (bind (px py pz) (演算|ベクター|BreakVector (Transformation|GetActorLocation (ゲーム|GetPlayerCharacter 0))))
    (bind goal (演算|ベクター|MakeVector (- px 60.0) (+ py 140.0) (- pz 92.0)))
    (bind cur (Transformation|GetActorLocation sz))
    (レンダリング|SetActorHiddenInGame sz (!= (クラス|BPEraManager|CurrentEraを取得 (変数|デフォルト|EraMgrを取得)) 1))
    (Transformation|SetActorLocation sz (演算|ベクター|SelectVector goal (演算|インタポレーション|VInterpTo cur goal DeltaSeconds 2.5) (> (演算|ベクター|Distance(Vector) cur goal) 2500.0)) false true)))

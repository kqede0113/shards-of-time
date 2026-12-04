(fn FollowTick (DeltaSeconds)
  ;; 現代の章で、鈴音がカエデのうしろをついて来る（現代のときだけ見える）
  ;;   ふだんの歩きは BP_FollowerAnim（Follower タグ）が受け持つ。ここは、移動（ワープ）のあとに 1500 以上離れたら、すぐそばへ置き直すだけ
  ;;   （2026-12-05: 前はここでも毎コマ寄せていて、BP_FollowerAnim の歩きと取り合っていた）
  (bind sz (変数|デフォルト|Suzuneを取得))
  (if (and (変数|デフォルト|FollowSuzuneを取得) (ユーティリティ|IsValid sz))
    (bind (px py pz) (演算|ベクター|BreakVector (Transformation|GetActorLocation (ゲーム|GetPlayerCharacter 0))))
    (bind goal (演算|ベクター|MakeVector (- px 60.0) (+ py 140.0) (- pz 92.0)))
    (bind cur (Transformation|GetActorLocation sz))
    (レンダリング|SetActorHiddenInGame sz (!= (クラス|BPEraManager|CurrentEraを取得 (変数|デフォルト|EraMgrを取得)) 1))
    (if (> (演算|ベクター|Distance(Vector) cur goal) 1500.0)
      (Transformation|SetActorLocation sz goal false true))))

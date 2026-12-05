(fn UpdateWeapons ()
  ;; 2026-12-05: 毎コマ。武器の出し分けのあと、回避の入力を見る（UpdateDodge）。まばたき・目の表情・待機の小さな動き（UpdateFace）
  (ユーティリティ|フロー制御|Sequence
    (:then_0
        (if (not (ユーティリティ|IsValid (変数|デフォルト|EraMgrを取得)))
          (変数|デフォルト|SetEraMgr (アクタ|GetActorOfClass "/Game/ShardsOfTime/Blueprints/BP_EraManager.BP_EraManager_C")))
        (if (ユーティリティ|IsValid (変数|デフォルト|EraMgrを取得))
          (bind _returnvalue (== (クラス|BPEraManager|CurrentEraを取得 (変数|デフォルト|EraMgrを取得)) 1))
          (レンダリング|SetVisibility (変数|デフォルト|Bladeを取得) (not _returnvalue))
          (レンダリング|SetVisibility (変数|デフォルト|Pistolを取得) _returnvalue)))
    (:then_1
      (ユーティリティ|フロー制御|Sequence
        (:then_0
          (関数呼び出し|UpdateDodge))
        (:then_1
          (ユーティリティ|フロー制御|Sequence
            (:then_0
              (関数呼び出し|UpdateFace))
            (:then_1
              (関数呼び出し|UpdateSteps))))))))

(fn FinaleTick (DeltaSeconds)
  (bind sd (変数|デフォルト|SliceDirを取得))
  (bind em (変数|デフォルト|EraMgrを取得))
  (bind boss (変数|デフォルト|Bossを取得))
  (bind pl (ゲーム|GetPlayerCharacter 0))
  (bind ploc (Transformation|GetActorLocation pl))
  (bind (px py pz) (演算|ベクター|BreakVector ploc))
  (bind s (変数|デフォルト|Stageを取得))
  (bind st (+ (変数|デフォルト|StageTimeを取得) DeltaSeconds))
  (bind fut (== (クラス|BPEraManager|CurrentEraを取得 em) 2))
  (bind go0 (and (== s 0) (and (== (クラス|BPSliceDirector|Stageを取得 sd) 9) (> (クラス|BPSliceDirector|StageTimeを取得 sd) 4.8))))
  (bind go1 (and (== s 1) (> st 2.2)))
  (bind go2 (and (== s 2) (and fut (and (> st 3.0) (< (演算|ベクター|Distance(Vector) ploc (Transformation|GetActorLocation (変数|デフォルト|Rin06を取得))) 450.0)))))
  (bind go3 (and (== s 3) (and fut (and (> st 6.0) (and (< (演算|ベクター|Distance2D(Vector) ploc (Transformation|GetActorLocation (変数|デフォルト|Crystalを取得))) 500.0) (!= (クラス|BPEraManager|InteractCountを取得 em) (変数|デフォルト|LastInteractを取得)))))))
  (bind go4 (and (== s 4) (and fut (< (演算|ベクター|Distance2D(Vector) ploc (演算|ベクター|MakeVector -1050.0 0.0 0.0)) 260.0))))
  (bind go5 (and (== s 5) (> st 6.5)))
  (bind go6 (and (== s 6) (クラス|BPBossGuardian|Deadを取得 boss)))
  (bind go7 (and (== s 7) (> st 13.5)))
  (bind go (or go0 (or go1 (or go2 (or go3 (or go4 (or go5 (or go6 go7))))))))
  (bind retreat (and (or (== s 5) (== s 6)) (> pz -15000.0)))
  (ユーティリティ|フロー制御|Sequence
    (:then_0
      (if go
        (ユーティリティ|フロー制御|Sequence
          (:then_0
            (if (== s 0)
              (アクタ|ティック|SetActorTickEnabled sd false)
              (elif (== s 1)
                (クラス|BPEraManager|SetEra em 2)
                (クラス|BPEraManager|SetCanSwitchEra :self em :bCanSwitchEra true)
                (Transformation|SetActorLocation pl (演算|ベクター|MakeVector -2600.0 0.0 120.0) false true)
                (ポーン|SetControlRotation (ゲーム|GetPlayerController 0) (演算|ローテータ|MakeRotator 0.0 -8.0 0.0))
                (elif (== s 2)
                  (変数|デフォルト|SetLastInteract (クラス|BPEraManager|InteractCountを取得 em))
                  (elif (== s 3)
                    (Transformation|SetActorLocation (変数|デフォルト|Crystalを取得) (演算|ベクター|MakeVector 0.0 0.0 -90000.0) false true)
                    (elif (== s 4)
                      (関数呼び出し|EnterHall)
                      (elif (== s 5)
                        (クラス|BPBossGuardian|SetActive :self boss :Active true))))))))
          (:then_1
            (変数|デフォルト|SetStageTime 0.0)
            (変数|デフォルト|SetStage (+ s 1))))
        (else
          (変数|デフォルト|SetStageTime st))))
    (:then_1
      (if retreat
        (クラス|BPBossGuardian|ResetBoss boss)
        (クラス|BPEraManager|SetCanSwitchEra :self em :bCanSwitchEra true)
        (変数|デフォルト|SetStageTime 100.0)
        (変数|デフォルト|SetStage 4)
        (else
          (関数呼び出し|FinaleHUD))))))

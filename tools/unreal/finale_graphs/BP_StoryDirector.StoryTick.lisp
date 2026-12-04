(fn StoryTick (DeltaSeconds)
  ;; 引き継ぐまでは、日常パートの段階を見ているだけ
  ;; 引き継いだら: E と左クリックの押下を拾う → ステップに入る（EnterStep）か、終わったかを見る（CheckStep）→ 結晶・鈴音・HUD
  (if (変数|デフォルト|Activeを取得)
    (ユーティリティ|フロー制御|Sequence
      (:then_0
        (bind em (変数|デフォルト|EraMgrを取得))
        (bind ic (クラス|BPEraManager|InteractCountを取得 em))
        (bind ac (クラス|BPEraManager|AttackCountを取得 em))
        (変数|デフォルト|SetPressed (!= ic (変数|デフォルト|LastInteractを取得)))
        (変数|デフォルト|SetStruck (!= ac (変数|デフォルト|LastAttackを取得)))
        (変数|デフォルト|SetLastInteract ic)
        (変数|デフォルト|SetLastAttack ac)
        (if (変数|デフォルト|Enteredを取得)
          (変数|デフォルト|SetStepTime (+ (変数|デフォルト|StepTimeを取得) DeltaSeconds))
          (関数呼び出し|CheckStep)
          (if (変数|デフォルト|Doneを取得)
            (変数|デフォルト|SetStep (変数|デフォルト|NextStepを取得))
            (変数|デフォルト|SetEntered false))
          (else
            (関数呼び出し|EnterStep))))
      (:then_1
        ;; 時報機の間（地下 200m）と仮の部屋（地下 300m）では高さフォグが濃すぎて真っ白になるので、地下のあいだは隠す（E02 と同じ）
        ;;   ムービー（E02）の間はシーケンスがフォグを切り替えるので触らない
        (bind (qx qy qz) (演算|ベクター|BreakVector (Transformation|GetActorLocation (ゲーム|GetPlayerCharacter 0))))
        (if (and (ユーティリティ|IsValid (変数|デフォルト|Fogを取得)) (not (変数|デフォルト|HUDHiddenを取得)))
          (レンダリング|SetActorHiddenInGame (変数|デフォルト|Fogを取得) (< qz -15000.0)))
        (関数呼び出し|CrystalPickup)
        (関数呼び出し|FollowTick :DeltaSeconds DeltaSeconds)
        (関数呼び出し|StoryHUD)))
    (else
      (bind sd (変数|デフォルト|SliceDirを取得))
      (if (ユーティリティ|IsValid sd)
        (if (>= (クラス|BPSliceDirector|Stageを取得 sd) 2)
          (関数呼び出し|TakeOver))))))

(fn ApplyComboHit ()
  ;; r23: コンボの当たる瞬間に呼ばれる（DoAttack がタイマーで掛ける）。前は DoAttack でボタンを押した瞬間にダメージを出していた
  (ユーティリティ|フロー制御|Sequence
    (:then_0
      (bind em (変数|デフォルト|EraMgrを取得))
      (bind era (クラス|BPEraManager|CurrentEraを取得 em))
      (bind me (Transformation|GetActorLocation))
      (bind fwd (Transformation|GetActorForwardVector))
      (bind aim (演算|ベクター|GetForwardVector (ポーン|GetBaseAimRotation)))
      (for e (アクタ|GetAllActorswithTag "Enemy")
        (bind el (Transformation|GetActorLocation e))
        (bind dv (- el me))
        (bind dist (演算|ベクター|VectorLength dv))
        (bind facing (> (演算|ベクター|DotProduct fwd (演算|ベクター|Normalize dv)) 0.2))
        (bind past (and (and (== era 0) (or (アクタ|ActorHasTag e "Era_Past") (アクタ|ActorHasTag e "Boss"))) (and facing (< dist 260.0))))
        (bind pres (and (and (== era 1) (or (アクタ|ActorHasTag e "Era_Present") (アクタ|ActorHasTag e "Boss"))) (and (> (演算|ベクター|DotProduct aim (演算|ベクター|Normalize (- el (+ me (演算|ベクター|MakeVector 0.0 0.0 60.0))))) 0.985) (< dist 4000.0))))
        (bind fut (and (and (== era 2) (or (アクタ|ActorHasTag e "Era_Future") (アクタ|ActorHasTag e "Boss"))) (and facing (< dist 300.0))))
        (bind ruin (and (and (== era 3) (or (アクタ|ActorHasTag e "Era_Ruins") (アクタ|ActorHasTag e "Boss"))) (and facing (< dist 260.0))))
        (ゲーム|ダメージ|ApplyDamage :DamagedActor e :BaseDamage (+ (演算|Float|SelectFloat 40.0 0.0 past) (+ (演算|Float|SelectFloat 25.0 0.0 pres) (+ (演算|Float|SelectFloat 30.0 0.0 fut) (演算|Float|SelectFloat 40.0 0.0 ruin)))) :DamageCauser self)))
    (:then_1
      (ユーティリティ|タイム|SetTimerbyFunctionName :FunctionName "EndSlashTrail" :Time 0.15 :bLooping false))))

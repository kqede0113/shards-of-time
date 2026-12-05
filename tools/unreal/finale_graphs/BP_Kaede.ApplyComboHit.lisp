(fn ApplyComboHit ()
  ;; r23: コンボの当たる瞬間に呼ばれる（DoAttack がタイマーで掛ける）。前は DoAttack でボタンを押した瞬間にダメージを出していた
  ;; 2026-12-05 戦闘の手触り: 当たった敵ごとに、当たった所へ光の筋（NS_HitSpark、時代の色、敵の向こうへ散る）。
  ;;   1 体でも当たったら、カエデを一瞬止め（ヒットストップ。3 段目は長め）、カメラを小さく揺らす（CS_HitShake）。敵の側の止まりとのけぞりは BP_Enemy.EnemyHit
  (ユーティリティ|フロー制御|Sequence
    (:then_0
      (bind em (変数|デフォルト|EraMgrを取得))
      (bind era (クラス|BPEraManager|CurrentEraを取得 em))
      (bind me (Transformation|GetActorLocation))
      (bind fwd (Transformation|GetActorForwardVector))
      (bind aim (演算|ベクター|GetForwardVector (ポーン|GetBaseAimRotation)))
      (bind cr (演算|Float|SelectFloat 1.0 (演算|Float|SelectFloat 0.65 (演算|Float|SelectFloat 0.4 0.6 (== era 2)) (== era 1)) (== era 0)))
      (bind cg (演算|Float|SelectFloat 0.74 (演算|Float|SelectFloat 0.85 (演算|Float|SelectFloat 0.65 1.0 (== era 2)) (== era 1)) (== era 0)))
      (bind cb (演算|Float|SelectFloat 0.4 (演算|Float|SelectFloat 1.0 (演算|Float|SelectFloat 1.0 0.82 (== era 2)) (== era 1)) (== era 0)))
      (for e (アクタ|GetAllActorswithTag "Enemy")
        (bind el (Transformation|GetActorLocation e))
        (bind dv (- el me))
        (bind dist (演算|ベクター|VectorLength dv))
        (bind dn (演算|ベクター|Normalize dv))
        (bind facing (> (演算|ベクター|DotProduct fwd dn) 0.2))
        (bind past (and (and (== era 0) (or (アクタ|ActorHasTag e "Era_Past") (アクタ|ActorHasTag e "Boss"))) (and facing (< dist 260.0))))
        (bind pres (and (and (== era 1) (or (アクタ|ActorHasTag e "Era_Present") (アクタ|ActorHasTag e "Boss"))) (and (> (演算|ベクター|DotProduct aim (演算|ベクター|Normalize (- el (+ me (演算|ベクター|MakeVector 0.0 0.0 60.0))))) 0.985) (< dist 4000.0))))
        (bind fut (and (and (== era 2) (or (アクタ|ActorHasTag e "Era_Future") (アクタ|ActorHasTag e "Boss"))) (and facing (< dist 300.0))))
        (bind ruin (and (and (== era 3) (or (アクタ|ActorHasTag e "Era_Ruins") (アクタ|ActorHasTag e "Boss"))) (and facing (< dist 260.0))))
        (bind dmg (+ (演算|Float|SelectFloat 40.0 0.0 past) (+ (演算|Float|SelectFloat 25.0 0.0 pres) (+ (演算|Float|SelectFloat 30.0 0.0 fut) (演算|Float|SelectFloat 40.0 0.0 ruin)))))
        (ゲーム|ダメージ|ApplyDamage :DamagedActor e :BaseDamage dmg :DamageCauser self)
        (if (> dmg 0.0)
          (bind (nx ny nz) (演算|ベクター|BreakVector dn))
          ;; 光は敵の見た目の中心（衛兵は原点が足元）の、カエデ側 35cm に出す
          (bind (bo bx) (コリジョン|GetActorBounds e false false))
          (bind fx (Niagara|SpawnSystematLocation :SystemTemplate "/Game/ShardsOfTime/FX/NS_HitSpark.NS_HitSpark" :Location (+ bo (演算|ベクター|MakeVector (* nx -35.0) (* ny -35.0) 0.0))))
          (Niagara|SetNiagaraVariable(Vector3) :self fx :InVariableName "Dir" :InValue (+ dn (演算|ベクター|MakeVector 0.0 0.0 0.3)))
          (Niagara|SetNiagaraVariable(Int32) :self fx :InVariableName "Count" :InValue 30)
          (Niagara|SetNiagaraVariable(LinearColor) :self fx :InVariableName "Color" :InValue (ユーティリティ|構造体|MakeLinearColor cr cg cb 6.0))
          ;; 2026-12-05 効果音: 当たった所で鳴らす（距離で小さくなる）。3 段目は重い音
          (if (== (変数|デフォルト|ComboIdxを取得) 3)
            (オーディオ|PlaySoundatLocation :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_SwordHitHeavy.SFX_SwordHitHeavy" :Location bo :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.95 1.05))
            (else
              (オーディオ|PlaySoundatLocation :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_SwordHit.SFX_SwordHit" :Location bo :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.93 1.07))))
          (変数|デフォルト|SetHitStopPending true))))
    (:then_1
      (ユーティリティ|タイム|SetTimerbyFunctionName :FunctionName "EndSlashTrail" :Time 0.15 :bLooping false)
      (if (変数|デフォルト|HitStopPendingを取得)
        (bind heavy (== (変数|デフォルト|ComboIdxを取得) 3))
        (変数|アクタ|SetCustomTimeDilation :CustomTimeDilation 0.03)
        (ゲーム|フィードバック|ClientStartCameraShake :self (ゲーム|GetPlayerController 0) :Shake "/Game/ShardsOfTime/FX/CS_HitShake.CS_HitShake_C" :Scale (演算|Float|SelectFloat 1.5 0.8 heavy))
        (ユーティリティ|タイム|SetTimerbyFunctionName :FunctionName "EndHitStop" :Time (演算|Float|SelectFloat 0.09 0.055 heavy) :bLooping false)
        (変数|デフォルト|SetHitStopPending false)))))

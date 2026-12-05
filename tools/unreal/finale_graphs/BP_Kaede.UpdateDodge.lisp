(fn UpdateDodge ()
  ;; 2026-12-05 戦闘の手触り: 回避（Shift / パッドの B）。押した瞬間に、入力の向き（なければ前）へ 1100cm/s で跳ぶ（3m ほど）。0.55 秒に 1 回
  ;;   跳んでから 0.35 秒は、敵の攻撃が効かない（TakeHit が InvulnUntil を見る）。足元からカケラの色の光の筋が後ろへ散る
  ;;   入力はイベントではなく IA_Dodge のいまの値を毎コマ読む（UpdateWeapons から呼ぶ。setup_combat_feel.py の説明）
  (bind now (ユーティリティ|タイム|GetGameTimeinSeconds))
  (bind pressed (インプット|EnhancedActionValues|IA_Dodge))
  (bind edge (and pressed (not (変数|デフォルト|DodgeHeldを取得))))
  (bind ready (> (- now (変数|デフォルト|LastDodgeを取得)) 0.55))
  (bind (mx my mz) (演算|ベクター|BreakVector (ポーン|インプット|GetLastMovementInputVector)))
  (bind flat (演算|ベクター|MakeVector mx my 0.0))
  (bind dir (演算|ベクター|SelectVector (演算|ベクター|Normalize flat) (Transformation|GetActorForwardVector) (> (演算|ベクター|VectorLength flat) 0.1)))
  ;; ベクトル × 数（定数）は DSL ではベクトル × ベクトルのノードになり、数が入らない（0 が掛かる）。成分に分けて掛ける
  (bind (ux uy uz) (演算|ベクター|BreakVector dir))
  (ユーティリティ|フロー制御|Sequence
    (:then_0
      (if (and edge ready)
        (キャラクター|LaunchCharacter :LaunchVelocity (演算|ベクター|MakeVector (* ux 1100.0) (* uy 1100.0) 0.0) :bXYOverride true :bZOverride false)
        (変数|デフォルト|SetInvulnUntil (+ now 0.35))
        (bind fx (Niagara|SpawnSystematLocation :SystemTemplate "/Game/ShardsOfTime/FX/NS_HitSpark.NS_HitSpark" :Location (+ (Transformation|GetActorLocation) (演算|ベクター|MakeVector 0.0 0.0 -70.0))))
        (Niagara|SetNiagaraVariable(Vector3) :self fx :InVariableName "Dir" :InValue (演算|ベクター|MakeVector (* ux -1.0) (* uy -1.0) 0.2))
        (Niagara|SetNiagaraVariable(Int32) :self fx :InVariableName "Count" :InValue 14)
        (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "Speed" :InValue 420.0)
        (Niagara|SetNiagaraVariable(LinearColor) :self fx :InVariableName "Color" :InValue (ユーティリティ|構造体|MakeLinearColor 0.75 0.85 1.0 3.0))
        ;; 2026-12-05 効果音
        (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Dodge.SFX_Dodge" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.95 1.05))
        (変数|デフォルト|SetLastDodge now)))
    (:then_1
      (変数|デフォルト|SetDodgeHeld pressed))))

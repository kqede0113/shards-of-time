(fn UpdateSteps ()
  ;; 2026-12-05 効果音: 足音。毎コマ（UpdateWeapons から）。歩いた距離をためて、歩幅ぶんたまったら 1 歩鳴らす
  ;;   歩幅 = 55 + 速さ × 0.17 cm（ゆっくり歩くと 1 秒に 2 歩ほど、走ると 3.5 歩ほど）。上下の速さが大きい（跳んでいる・落ちている）あいだは鳴らさない
  ;;   止まっているときは、たまりを歩幅の 6 割にしておく（歩き出してすぐ 1 歩目が鳴る）。回避の 0.4 秒は鳴らさない（回避の音に布と着地が入っている）
  ;;   時代ごとに床の音（過去 = 石畳、現代 = コンクリート、未来 = 金属の床、廃墟 = 土と草）を 3 つから選び、高さを少し揺らす
  (bind (vx vy vz) (演算|ベクター|BreakVector (Transformation|GetVelocity)))
  (bind speed (演算|ベクター|VectorLength (演算|ベクター|MakeVector vx vy 0.0)))
  (bind stride (+ (* speed 0.17) 55.0))
  (bind dodging (< (- (ユーティリティ|タイム|GetGameTimeinSeconds) (変数|デフォルト|LastDodgeを取得)) 0.4))
  (bind walking (and (> speed 60.0) (and (< (演算|Float|Absolute(Float) vz) 20.0) (not dodging))))
  (ユーティリティ|フロー制御|Sequence
    (:then_0
      (if walking
        (変数|デフォルト|SetStepAcc (+ (変数|デフォルト|StepAccを取得) (* speed (ユーティリティ|タイム|GetWorldDeltaSeconds))))
        (else
          (変数|デフォルト|SetStepAcc (* stride 0.6)))))
    (:then_1
      (if (and walking (>= (変数|デフォルト|StepAccを取得) stride))
        (変数|デフォルト|SetStepAcc 0.0)
        (変数|デフォルト|SetStepPick (演算|ランダム|RandomIntegerinRange 0 2))
        (bind k (変数|デフォルト|StepPickを取得))
        (bind era (クラス|BPEraManager|CurrentEraを取得 (変数|デフォルト|EraMgrを取得)))
        (if (== era 0)
          (if (== k 0)
          (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Step_Past_1.SFX_Step_Past_1" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.93 1.07))
          (elif (== k 1)
            (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Step_Past_2.SFX_Step_Past_2" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.93 1.07))
            (else
              (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Step_Past_3.SFX_Step_Past_3" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.93 1.07)))))
          (elif (== era 1)
            (if (== k 0)
          (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Step_Present_1.SFX_Step_Present_1" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.93 1.07))
          (elif (== k 1)
            (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Step_Present_2.SFX_Step_Present_2" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.93 1.07))
            (else
              (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Step_Present_3.SFX_Step_Present_3" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.93 1.07)))))
            (elif (== era 2)
              (if (== k 0)
          (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Step_Future_1.SFX_Step_Future_1" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.93 1.07))
          (elif (== k 1)
            (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Step_Future_2.SFX_Step_Future_2" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.93 1.07))
            (else
              (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Step_Future_3.SFX_Step_Future_3" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.93 1.07)))))
              (else
                (if (== k 0)
          (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Step_Ruins_1.SFX_Step_Ruins_1" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.93 1.07))
          (elif (== k 1)
            (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Step_Ruins_2.SFX_Step_Ruins_2" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.93 1.07))
            (else
              (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Step_Ruins_3.SFX_Step_Ruins_3" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.93 1.07)))))))))))))

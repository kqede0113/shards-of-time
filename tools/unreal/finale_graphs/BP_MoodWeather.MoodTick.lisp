(fn MoodTick (DeltaSeconds)
  ;; 心情と天気（docs/イベントムービー.md「心情と天気・光・色調」、2026-12-05）。毎コマ
  ;;   いまの心情: 通しプレイの進行役（BP_StoryDirector）が動いていれば StepMood[Step]、でなければ日常パートの段 SliceMood[Stage]
  ;;     -1 = ムービーの中（シーケンスが天気を動かすので、こちらは何も書かない）、-2 = 前の心情のまま
  ;;   心情が変わったら 3 秒待ってから（心情が先、空はあと）、MBlend 秒ほどで値へ寄せる（0 なら暗転の中で一度に）
  ;;   過去は時間が流れているので、止まった雨の心情でも雨は降る（量は半分）
  ;;   書くもの: 雨（Rain = NS_Weather をカメラの上へ）、MPC_Weather（濡れ・雨・止まった雨）、太陽の明るさ（時代の基本 × 心情 × 雲）、
  ;;     雲の量（Cloud_GlobalCoverage）、色（PPCold / PPWarm の効き）、環境音（AmbWind / AmbRain の音量）
  (bind now (ユーティリティ|タイム|GetGameTimeinSeconds))
  (bind sd (アクタ|GetActorOfClass "/Game/ShardsOfTime/Blueprints/BP_StoryDirector.BP_StoryDirector_C"))
  (bind sl (アクタ|GetActorOfClass "/Game/ShardsOfTime/Blueprints/BP_SliceDirector.BP_SliceDirector_C"))
  (bind story (and (ユーティリティ|IsValid sd) (クラス|BPStoryDirector|Activeを取得 sd)))
  (bind slv (ユーティリティ|IsValid sl))
  (bind stage (演算|Integer|Clamp(Integer) (演算|Integer|SelectInt (クラス|BPSliceDirector|Stageを取得 sl) 0 slv) 0 9))
  (bind want0 (演算|Integer|SelectInt (ユーティリティ|配列|(コピー)を取得 (変数|デフォルト|StepMoodを取得) (クラス|BPStoryDirector|Stepを取得 sd)) (ユーティリティ|配列|(コピー)を取得 (変数|デフォルト|SliceMoodを取得) stage) story))
  (bind cur (変数|デフォルト|Moodを取得))
  (bind want (演算|Integer|SelectInt cur want0 (== want0 -2)))
  (bind pause (== want -1))
  (bind i (演算|Integer|Max(Integer) (演算|Integer|SelectInt cur want pause) 0))
  (bind blend (ユーティリティ|配列|(コピー)を取得 (変数|デフォルト|MBlendを取得) i))
  (bind snap (or (< blend 0.01) (< cur 0)))
  (bind wait (and (not snap) (< (- now (変数|デフォルト|ChangeTを取得)) 3.0)))
  (bind k (演算|Float|SelectFloat 0.0 DeltaSeconds wait))
  (bind sp (演算|Float|SelectFloat 1000.0 (/ (演算|Float|Max(Float) 3.0 0.0) (演算|Float|Max(Float) blend 0.5)) snap))
  (bind em (アクタ|GetActorOfClass "/Game/ShardsOfTime/Blueprints/BP_EraManager.BP_EraManager_C"))
  (bind era (クラス|BPEraManager|CurrentEraを取得 em))
  (bind past (== era 0))
  (bind mfz (ユーティリティ|配列|(コピー)を取得 (変数|デフォルト|MFrozenを取得) i))
  (bind tfz (演算|Float|SelectFloat 0.0 mfz past))
  (bind train (* (ユーティリティ|配列|(コピー)を取得 (変数|デフォルト|MRainを取得) i) (演算|Float|SelectFloat 0.5 1.0 (and past (> mfz 0.5)))))
  (ユーティリティ|フロー制御|Sequence
    (:then_0
      ;; 心情が変わったところ（ムービーの中は数えない）
      (if (and (not pause) (!= want cur))
        (変数|デフォルト|SetChangeT now)
        (変数|デフォルト|SetMood want)))
    (:then_1
      (ユーティリティ|フロー制御|Sequence
        (:then_0
          (変数|デフォルト|SetPaused pause)
          (if (not pause)
            (変数|デフォルト|SetCCloud (演算|インタポレーション|FInterpTo (変数|デフォルト|CCloudを取得) (ユーティリティ|配列|(コピー)を取得 (変数|デフォルト|MCloudを取得) i) k sp))
            (変数|デフォルト|SetCRain (演算|インタポレーション|FInterpTo (変数|デフォルト|CRainを取得) train k sp))
            (変数|デフォルト|SetCFrozen (演算|インタポレーション|FInterpTo (変数|デフォルト|CFrozenを取得) tfz k sp))
            (変数|デフォルト|SetCWet (演算|インタポレーション|FInterpTo (変数|デフォルト|CWetを取得) (ユーティリティ|配列|(コピー)を取得 (変数|デフォルト|MWetを取得) i) k sp))
            (変数|デフォルト|SetCSun (演算|インタポレーション|FInterpTo (変数|デフォルト|CSunを取得) (ユーティリティ|配列|(コピー)を取得 (変数|デフォルト|MSunを取得) i) k sp))
            (変数|デフォルト|SetCWarm (演算|インタポレーション|FInterpTo (変数|デフォルト|CWarmを取得) (ユーティリティ|配列|(コピー)を取得 (変数|デフォルト|MWarmを取得) i) k sp))
            (変数|デフォルト|SetCAmb (演算|インタポレーション|FInterpTo (変数|デフォルト|CAmbを取得) (ユーティリティ|配列|(コピー)を取得 (変数|デフォルト|MAmbを取得) i) k sp))
            (変数|デフォルト|SetCRainSnd (演算|インタポレーション|FInterpTo (変数|デフォルト|CRainSndを取得) (ユーティリティ|配列|(コピー)を取得 (変数|デフォルト|MRainSndを取得) i) k sp))))
        (:then_1
          (ユーティリティ|フロー制御|Sequence
            (:then_0
              (if (not pause)
                (bind cl (変数|デフォルト|CCloudを取得))
                (bind fz (変数|デフォルト|CFrozenを取得))
                (bind rn (変数|デフォルト|CRainを取得))
                ;; 雨: カメラの上に箱を置いて、そこで生む（降る 0.25 で毎秒 400 本ほど）
                (bind rc (変数|デフォルト|Rainを取得))
                (Transformation|SetWorldLocation :self rc :NewLocation (+ (カメラ|GetCameraLocation :self (ゲーム|GetPlayerCameraManager 0)) (演算|ベクター|MakeVector 0.0 0.0 300.0)) :bSweep false :bTeleport true)
                (Niagara|SetNiagaraVariable(Float) :self rc :InVariableName "Rate" :InValue (* rn 1600.0))
                (Niagara|SetNiagaraVariable(Float) :self rc :InVariableName "Frozen" :InValue fz)
                ;; 路面
                (レンダリング|マテリアル|SetScalarParameterValue@KismetMaterialLibrary :Collection "/Game/ShardsOfTime/Materials/MPC_Weather.MPC_Weather" :ParameterName "Wetness" :ParameterValue (変数|デフォルト|CWetを取得))
                (レンダリング|マテリアル|SetScalarParameterValue@KismetMaterialLibrary :Collection "/Game/ShardsOfTime/Materials/MPC_Weather.MPC_Weather" :ParameterName "RainAmount" :ParameterValue (* rn (+ (* fz -1.0) 1.0)))
                (レンダリング|マテリアル|SetScalarParameterValue@KismetMaterialLibrary :Collection "/Game/ShardsOfTime/Materials/MPC_Weather.MPC_Weather" :ParameterName "RainFrozen" :ParameterValue fz)
                ;; 太陽: 時代の基本（BP_EraManager.ApplyEra と同じ: 未来 1.3、廃墟 2.6、ほか 3.0）× 心情 × 雲（雲 0.2 を基準に、増えると少し暗く）
                (bind base (演算|Float|SelectFloat 1.3 (演算|Float|SelectFloat 2.6 3.0 (== era 3)) (== era 2)))
                (レンダリング|コンポーネント|ライト|SetIntensity (クラス|ライト|LightComponentを取得 (アクタ|GetActorOfClass "/Script/Engine.DirectionalLight")) (* (* base (変数|デフォルト|CSunを取得)) (+ (* cl -0.3) 1.06)))
                ;; 雲: 既定の -0.2 から、雲 0.7 で +0.1 くらいまで
                (if (ユーティリティ|IsValid (変数|デフォルト|CloudMIDを取得))
                  (レンダリング|マテリアル|SetScalarParameterValue@MaterialInstanceDynamic :self (変数|デフォルト|CloudMIDを取得) :ParameterName "Cloud_GlobalCoverage" :Value (+ (* cl 0.6) -0.32)))
                ;; 色: 冷たい / あたたかい の効き
                (bind w (変数|デフォルト|CWarmを取得))
                (クラス|ポストプロセスコンポーネント|SetBlendWeight :self (変数|デフォルト|PPColdを取得) :BlendWeight (演算|Float|Clamp(Float) (* w -1.0) 0.0 1.0))
                (クラス|ポストプロセスコンポーネント|SetBlendWeight :self (変数|デフォルト|PPWarmを取得) :BlendWeight (演算|Float|Clamp(Float) w 0.0 1.0))
                ;; 環境音
                (オーディオ|コンポーネント|オーディオ|SetVolumeMultiplier@AudioComponent :self (変数|デフォルト|AmbWindを取得) :NewVolumeMultiplier (演算|Float|Max(Float) (変数|デフォルト|CAmbを取得) 0.001))
                (オーディオ|コンポーネント|オーディオ|SetVolumeMultiplier@AudioComponent :self (変数|デフォルト|AmbRainを取得) :NewVolumeMultiplier (演算|Float|Max(Float) (* (変数|デフォルト|CRainSndを取得) (+ (* fz -1.0) 1.0)) 0.001))))
            (:then_1
              ;; ムービーの中は、こちらの雨を止め、音を下げる（シーケンスが自分の雨と音を出す）
              (if pause
                (Niagara|SetNiagaraVariable(Float) :self (変数|デフォルト|Rainを取得) :InVariableName "Rate" :InValue 0.0)
                (オーディオ|コンポーネント|オーディオ|SetVolumeMultiplier@AudioComponent :self (変数|デフォルト|AmbWindを取得) :NewVolumeMultiplier 0.001)
                (オーディオ|コンポーネント|オーディオ|SetVolumeMultiplier@AudioComponent :self (変数|デフォルト|AmbRainを取得) :NewVolumeMultiplier 0.001)))))))))

(event イベントBeginPlay
  (変数|デフォルト|SetEraMgr (アクタ|GetActorOfClass "/Game/ShardsOfTime/Blueprints/BP_EraManager.BP_EraManager_C"))
  (変数|デフォルト|SetLastEra (クラス|BPEraManager|CurrentEraを取得 (変数|デフォルト|EraMgrを取得))))

(event イベントTick (DeltaSeconds)
  (bind em (変数|デフォルト|EraMgrを取得))
  (if (ユーティリティ|IsValid em)
    (bind cur (クラス|BPEraManager|CurrentEraを取得 em))
    (bind last (変数|デフォルト|LastEraを取得))
    (if (!= cur last)
      (ユーティリティ|フロー制御|Sequence
        (:then_0
          (for a (アクタ|GetAllActorswithTag "Showcase")
            (bind e (演算|Integer|SelectInt 0 (演算|Integer|SelectInt 1 (演算|Integer|SelectInt 2 3 (アクタ|ActorHasTag a "Era_Future")) (アクタ|ActorHasTag a "Era_Present")) (アクタ|ActorHasTag a "Era_Past")))
            (bind c (アクタ|GetComponentbyClass :self a :ComponentClass "/Script/Engine.StaticMeshComponent"))
            (bind (origin ext radius) (コリジョン|GetComponentBounds :Component c))
            (if (or (== e last) (== e cur))
              (bind fx (Niagara|SpawnSystematLocation :SystemTemplate "/Game/ShardsOfTime/FX/NS_PolyDecompose.NS_PolyDecompose" :Location (Transformation|GetWorldLocation c) :Rotation (Transformation|GetWorldRotation c) :Scale (Transformation|GetWorldScale c) :bAutoDestroy true :bAutoActivate true))
              (Niagara|SetNiagaraStaticMeshComponent :NiagaraSystem fx :OverrideName "SourceMesh" :StaticMeshComponent c)
              (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "Mode" :InValue (演算|Float|SelectFloat 1.0 0.0 (== e cur)))
              (Niagara|SetNiagaraVariable(Int32) :self fx :InVariableName "Count" :InValue 600)
              (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "ShardSize" :InValue (演算|Float|Clamp(Float) (ユーティリティ|オペレータ|除算する radius 8.0) 6.0 18.0))
              (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "Spread" :InValue (演算|Float|Clamp(Float) (ユーティリティ|オペレータ|乗算する radius 1.2) 80.0 300.0))
              (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "Duration" :InValue 1.0)
              (レンダリング|SetVisibility :self c :bNewVisibility (!= e cur) :bPropagateToChildren true))))
        (:then_1
          (ユーティリティ|タイム|ClearTimerbyFunctionName :FunctionName "RevealShowcase")
          (ユーティリティ|タイム|SetTimerbyFunctionName :FunctionName "RevealShowcase" :Time 1.0 :bLooping false)
          (変数|デフォルト|SetLastEra cur))))))

(event イベントBeginPlay
  (変数|デフォルト|SetEraMgr (アクタ|GetActorOfClass "/Game/ShardsOfTime/Blueprints/BP_EraManager.BP_EraManager_C"))
  (変数|デフォルト|SetLastEra (クラス|BPEraManager|CurrentEraを取得 (変数|デフォルト|EraMgrを取得))))

(event イベントTick (DeltaSeconds)
  ;; r23: 時代の変わり目の分解・作り直し（Showcase）と、カケラ（結晶壁・声の結晶）を手に入れた瞬間の分解
  ;; 結晶は進行役（BP_FinaleDirector）が地下へ移して消すので、消えた瞬間を見張り、直前の位置と向きで、その形のまま分解する
  (ユーティリティ|フロー制御|Sequence
    (:then_0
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
    (:then_1
      (ユーティリティ|フロー制御|Sequence
        (:then_0
          (for a (アクタ|GetAllActorswithTag "CrystalWall")
          (bind loc (Transformation|GetActorLocation a))
          (bind (lx ly lz) (演算|ベクター|BreakVector loc))
          (bind prev (変数|デフォルト|WallLocを取得))
          (bind (px py pz) (演算|ベクター|BreakVector prev))
          (bind c (アクタ|GetComponentbyClass :self a :ComponentClass "/Script/Engine.StaticMeshComponent"))
          (ユーティリティ|フロー制御|Sequence
            (:then_0
              (if (and (< lz -50000.0) (> pz -50000.0))
                (bind fx (Niagara|SpawnSystematLocation :SystemTemplate "/Game/ShardsOfTime/FX/NS_PolyDecompose.NS_PolyDecompose" :Location prev :Rotation (変数|デフォルト|WallRotを取得) :Scale (Transformation|GetWorldScale c) :bAutoDestroy true :bAutoActivate true))
                (Niagara|SetNiagaraStaticMeshDirectly :NiagaraSystem fx :OverrideName "SourceMesh" :StaticMesh (クラス|スタティックメッシュコンポーネント|StaticMeshを取得 c))
                (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "Mode" :InValue 0.0)
                (Niagara|SetNiagaraVariable(Int32) :self fx :InVariableName "Count" :InValue 1500)
                (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "ShardSize" :InValue 18.0)
                (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "Spread" :InValue 260.0)
                (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "Lift" :InValue 160.0)
                (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "Duration" :InValue 1.6)))
            (:then_1
              (変数|デフォルト|SetWallLoc loc)
              (変数|デフォルト|SetWallRot (Transformation|GetActorRotation a))))))
        (:then_1
          (for a (アクタ|GetAllActorswithTag "VoiceCrystal")
          (bind loc (Transformation|GetActorLocation a))
          (bind (lx ly lz) (演算|ベクター|BreakVector loc))
          (bind prev (変数|デフォルト|VoiceLocを取得))
          (bind (px py pz) (演算|ベクター|BreakVector prev))
          (bind c (アクタ|GetComponentbyClass :self a :ComponentClass "/Script/Engine.StaticMeshComponent"))
          (ユーティリティ|フロー制御|Sequence
            (:then_0
              (if (and (< lz -50000.0) (> pz -50000.0))
                (bind fx (Niagara|SpawnSystematLocation :SystemTemplate "/Game/ShardsOfTime/FX/NS_PolyDecompose.NS_PolyDecompose" :Location prev :Rotation (変数|デフォルト|VoiceRotを取得) :Scale (Transformation|GetWorldScale c) :bAutoDestroy true :bAutoActivate true))
                (Niagara|SetNiagaraStaticMeshDirectly :NiagaraSystem fx :OverrideName "SourceMesh" :StaticMesh (クラス|スタティックメッシュコンポーネント|StaticMeshを取得 c))
                (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "Mode" :InValue 0.0)
                (Niagara|SetNiagaraVariable(Int32) :self fx :InVariableName "Count" :InValue 700)
                (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "ShardSize" :InValue 10.0)
                (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "Spread" :InValue 180.0)
                (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "Lift" :InValue 160.0)
                (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "Duration" :InValue 1.4)))
            (:then_1
              (変数|デフォルト|SetVoiceLoc loc)
              (変数|デフォルト|SetVoiceRot (Transformation|GetActorRotation a))))))))))

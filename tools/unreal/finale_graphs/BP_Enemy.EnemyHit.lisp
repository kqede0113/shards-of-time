(fn EnemyHit (Damage)
  (bind hp (変数|デフォルト|HPを取得))
  (bind left (ユーティリティ|オペレータ|減算する hp Damage))
  (bind died (<= left 0.0))
  (bind body (変数|デフォルト|Bodyを取得))
  (ユーティリティ|フロー制御|Sequence
    (:then_0
      (if died
        (bind (origin ext radius) (コリジョン|GetComponentBounds :Component body))
        (bind fx (Niagara|SpawnSystematLocation :SystemTemplate "/Game/ShardsOfTime/FX/NS_PolyDecompose.NS_PolyDecompose" :Location (Transformation|GetWorldLocation body) :Rotation (Transformation|GetWorldRotation body) :Scale (Transformation|GetWorldScale body) :bAutoDestroy true :bAutoActivate true))
        (Niagara|SetNiagaraStaticMeshComponent :NiagaraSystem fx :OverrideName "SourceMesh" :StaticMeshComponent body)
        (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "Mode" :InValue 0.0)
        (Niagara|SetNiagaraVariable(Int32) :self fx :InVariableName "Count" :InValue 700)
        (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "ShardSize" :InValue (演算|Float|Clamp(Float) (ユーティリティ|オペレータ|除算する radius 7.0) 8.0 20.0))
        (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "Spread" :InValue (演算|Float|Clamp(Float) (ユーティリティ|オペレータ|乗算する radius 1.6) 120.0 320.0))
        (Niagara|SetNiagaraVariable(Float) :self fx :InVariableName "Duration" :InValue 1.1)
        (レンダリング|SetVisibility :self body :bNewVisibility false :bPropagateToChildren true)
        (コリジョン|SetActorEnableCollision :bNewActorEnableCollision false)
        (アクタ|SetLifeSpan :InLifespan 0.6)))
    (:then_1
      (変数|デフォルト|SetHP left))))

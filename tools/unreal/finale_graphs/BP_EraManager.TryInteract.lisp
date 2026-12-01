(fn TryInteract (Loc)
  (変数|デフォルト|SetSaplingPlanted (or (変数|デフォルト|SaplingPlantedを取得) (and (< (演算|ベクター|Distance(Vector) Loc (演算|ベクター|MakeVector 0.0 -1300.0 100.0)) 400.0) (== (変数|デフォルト|CurrentEraを取得) 0))))
  (関数呼び出し|ApplyEra)
  (変数|デフォルト|SetInteractCount (+ (変数|デフォルト|InteractCountを取得) 1)))

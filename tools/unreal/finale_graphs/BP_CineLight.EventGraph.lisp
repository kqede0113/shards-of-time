;; BP_CineLight: 明るさ = Glow（シーケンスで動かす）× Scale（毎コマ）。色 Color と届く距離 Radius は始めに（影は落とさない）
(event イベントBeginPlay
  (レンダリング|コンポーネント|ライト|SetLightColor :self (変数|デフォルト|Lightを取得) :NewLightColor (変数|デフォルト|Colorを取得) :bSRGB true)
  (レンダリング|ライティング|SetAttenuationRadius :self (変数|デフォルト|Lightを取得) :NewRadius (変数|デフォルト|Radiusを取得))
  (レンダリング|コンポーネント|ライト|SetCastShadows :self (変数|デフォルト|Lightを取得) :bNewValue false))

(event イベントTick (DeltaSeconds)
  (レンダリング|コンポーネント|ライト|SetIntensity :self (変数|デフォルト|Lightを取得) :NewIntensity (* (変数|デフォルト|Glowを取得) (変数|デフォルト|Scaleを取得))))

(event イベントBeginPlay
  ;; 雲の量を動かすため、空の雲のマテリアル（エンジンの m_SimpleVolumetricCloud_Inst）を動的インスタンスにして付け替える
  (変数|デフォルト|SetMood -1)
  (bind cc (アクタ|GetComponentbyClass :self (アクタ|GetActorOfClass "/Script/Engine.VolumetricCloud") :ComponentClass "/Script/Engine.VolumetricCloudComponent"))
  (if (ユーティリティ|IsValid cc)
    (bind mid (レンダリング|マテリアル|CreateDynamicMaterialInstance@KismetMaterialLibrary :Parent "/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst.m_SimpleVolumetricCloud_Inst"))
    (レンダリング|SetMaterial@VolumetricCloudComponent :self cc :NewValue mid)
    (変数|デフォルト|SetCloudMID mid)))

(event イベントTick (DeltaSeconds)
  (関数呼び出し|MoodTick :DeltaSeconds DeltaSeconds))

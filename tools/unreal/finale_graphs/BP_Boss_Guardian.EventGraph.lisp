(event イベントBeginPlay
  (変数|デフォルト|SetParkLoc (Transformation|GetActorLocation))
  (変数|デフォルト|SetHomeLoc (Transformation|GetActorLocation))
  (Transformation|AttachComponentToComponent :self (変数|デフォルト|BladeRを取得) :Parent (変数|キャラクター|Meshを取得) :SocketName "hand_r")
  (Transformation|AttachComponentToComponent :self (変数|デフォルト|BladeLを取得) :Parent (変数|キャラクター|Meshを取得) :SocketName "hand_l")
  (Transformation|AttachComponentToComponent :self (変数|デフォルト|Maskを取得) :Parent (変数|キャラクター|Meshを取得) :SocketName "head")
  (Transformation|AttachComponentToComponent :self (変数|デフォルト|TrailRを取得) :Parent (変数|デフォルト|BladeRを取得))
  (Transformation|AttachComponentToComponent :self (変数|デフォルト|TrailLを取得) :Parent (変数|デフォルト|BladeLを取得))
  (関数呼び出し|ResetBoss))

(event イベントTick (DeltaSeconds)
  (関数呼び出し|BossTick :DeltaSeconds DeltaSeconds))

(event ゲーム|ダメージ|イベントAnyDamage (Damage DamageType InstigatedBy DamageCauser)
  (関数呼び出し|BossHit :Damage Damage))

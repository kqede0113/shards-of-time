(event イベントBeginPlay
  (変数|デフォルト|SetHomeLoc (Transformation|GetActorLocation))
  (関数呼び出し|ResetBoss))

(event イベントTick (DeltaSeconds)
  (関数呼び出し|BossTick :DeltaSeconds DeltaSeconds))

(event ゲーム|ダメージ|イベントAnyDamage (Damage DamageType InstigatedBy DamageCauser)
  (関数呼び出し|BossHit :Damage Damage))

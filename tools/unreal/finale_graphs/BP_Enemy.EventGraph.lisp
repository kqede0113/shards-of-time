(event イベントBeginPlay
  (関数呼び出し|InitEnemy)
  (関数呼び出し|SetupAnim))

(event コリジョン|イベントActorBeginOverlap (OtherActor))

(event イベントTick (DeltaSeconds)
  ;; 移動の前の位置を覚え → 移動（EnemyTick）→ 動き（EnemyAnim。モーション中は覚えた位置へ戻す）
  (ユーティリティ|フロー制御|Sequence
    (:then_0
      (変数|デフォルト|SetPreLoc (Transformation|GetActorLocation)))
    (:then_1
      (関数呼び出し|EnemyTick :DeltaSeconds DeltaSeconds)
      (関数呼び出し|EnemyAnim))))

(event ゲーム|ダメージ|イベントAnyDamage (Damage DamageType InstigatedBy DamageCauser)
  (関数呼び出し|EnemyHit :Damage Damage))

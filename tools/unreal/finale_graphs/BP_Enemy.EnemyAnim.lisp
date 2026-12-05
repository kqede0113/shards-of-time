(fn EnemyAnim ()
  ;; r23: 雑魚敵の動き（EnemyTick のあとに毎コマ）
  ;;   攻撃・被弾・やられのあいだは、EnemyTick が動かした分を戻して足を止める（モーション中に滑らない）
  ;;   骨入り（衛兵）: 1.9m まで近づいたら攻撃のモーション（1.4 秒に 1 回）。歩き・走りは ABP_EnemyGuard のブレンドスペースが速さに合わせる
  ;;   骨なし（コウモリ・傘）: 体を動かす。コウモリ（過去）は上下に揺れて前に傾く、傘（現代）は進む速さに合わせて跳ねる（1 回で 70cm、滑らない）。被弾で震える
  (bind dt (ユーティリティ|タイム|GetWorldDeltaSeconds))
  (bind now (ユーティリティ|タイム|GetGameTimeinSeconds))
  (bind busy (< now (変数|デフォルト|BusyUntilを取得)))
  (bind dead (変数|デフォルト|Deadを取得))
  (bind me (Transformation|GetActorLocation))
  (bind (mx my mz) (演算|ベクター|BreakVector me))
  (bind active (> mz -1000.0))
  (bind dist (演算|ベクター|Distance2D(Vector) me (Transformation|GetActorLocation (ゲーム|GetPlayerCharacter 0))))
  (bind rig (変数|デフォルト|RigMeshを取得))
  (bind rigok (ユーティリティ|IsValid rig))
  (bind moving (and active (not (or busy dead))))
  (bind t (+ (変数|デフォルト|AnimTを取得) dt))
  (bind bat (アクタ|ActorHasTag "Era_Past"))
  (bind hop (* (演算|Float|Absolute(Float) (演算|三角関数|Sin(Radians) (* t (/ (* (変数|デフォルト|Speedを取得) 3.14159) 70.0)))) 14.0))
  (bind bob (* (演算|三角関数|Sin(Radians) (* t 6.0)) 8.0))
  (bind z (演算|Float|SelectFloat bob (演算|Float|SelectFloat hop 0.0 moving) bat))
  (bind pitch (演算|Float|SelectFloat (演算|Float|SelectFloat -14.0 -4.0 moving) 0.0 bat))
  (bind roll (演算|Float|SelectFloat (* (演算|三角関数|Sin(Radians) (* now 70.0)) 10.0) 0.0 (< now (変数|デフォルト|HitUntilを取得))))
  (ユーティリティ|フロー制御|Sequence
    (:then_0
      (if (and active (or busy dead))
        (Transformation|SetActorLocation :NewLocation (変数|デフォルト|PreLocを取得) :bSweep false :bTeleport true))
      ;; 2026-12-05: のけぞり（EnemyHit が KnockVel を入れる）。足を止める戻しのあとに足す。止まっている（ヒットストップ）あいだは進まない。0 へ向かって速さ 8 で弱まる（VInterpTo）
      (bind kdt (演算|Float|Clamp(Float) (* dt (変数|アクタ|CustomTimeDilationを取得)) 0.0 1.0))
      (bind kv (変数|デフォルト|KnockVelを取得))
      (if (> (演算|ベクター|VectorLength kv) 5.0)
        (Transformation|SetActorLocation :NewLocation (+ (Transformation|GetActorLocation) (* kv kdt)) :bSweep false :bTeleport true)
        (変数|デフォルト|SetKnockVel (演算|インタポレーション|VInterpTo kv (演算|ベクター|MakeVector 0.0 0.0 0.0) kdt 8.0))))
    (:then_1
      (ユーティリティ|フロー制御|ブランチ rigok
        (:then
          (if (and moving (< dist 190.0))
            (アニメーション|モンタージュ|MontagePlay :self (コンポーネント|スケルタルメッシュ|GetAnimInstance rig) :MontageToPlay "/Game/ShardsOfTime/Characters/Enemy/AM_Guard_Attack.AM_Guard_Attack" :InPlayRate 1.0 :InTimeToStartMontageAt 0.0 :bStopAllMontages true)
            (変数|デフォルト|SetBusyUntil (+ now 1.4))))
        (:else
          (Transformation|SetRelativeLocationAndRotation :self (変数|デフォルト|Bodyを取得) :NewLocation (演算|ベクター|MakeVector 0.0 0.0 z) :NewRotation (演算|ローテータ|MakeRotator roll pitch 0.0) :bSweep false :bTeleport true)
          (変数|デフォルト|SetAnimT t))))))

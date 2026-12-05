(fn EnemyHit (Damage)
  ;; r23: 被弾は短く足を止めて（骨入りは被弾のモーション、骨なしは震え）、やられは骨入りならやられのモーションのあと 0.55 秒で分解
  (bind hp (変数|デフォルト|HPを取得))
  (bind left (ユーティリティ|オペレータ|減算する hp Damage))
  (bind died (<= left 0.0))
  (bind now (ユーティリティ|タイム|GetGameTimeinSeconds))
  (bind rig (変数|デフォルト|RigMeshを取得))
  (bind rigok (ユーティリティ|IsValid rig))
  (ユーティリティ|フロー制御|Sequence
    (:then_0
      (if (not (変数|デフォルト|Deadを取得))
        (ユーティリティ|フロー制御|ブランチ died
          (:then
            (変数|デフォルト|SetDead true)
            (コリジョン|SetActorEnableCollision :bNewActorEnableCollision false)
            (ユーティリティ|フロー制御|ブランチ rigok
              (:then
                (アニメーション|モンタージュ|MontagePlay :self (コンポーネント|スケルタルメッシュ|GetAnimInstance rig) :MontageToPlay "/Game/ShardsOfTime/Characters/Enemy/AM_Guard_Death.AM_Guard_Death" :InPlayRate 1.3 :InTimeToStartMontageAt 0.0 :bStopAllMontages true)
                (ユーティリティ|タイム|SetTimerbyFunctionName :FunctionName "ShatterNow" :Time 0.55 :bLooping false))
              (:else
                (関数呼び出し|ShatterNow))))
          (:else
            (変数|デフォルト|SetHitUntil (+ now 0.3))
            (変数|デフォルト|SetBusyUntil (+ now 0.45))
            (if rigok
              (アニメーション|モンタージュ|MontagePlay :self (コンポーネント|スケルタルメッシュ|GetAnimInstance rig) :MontageToPlay "/Game/ShardsOfTime/Characters/Enemy/AM_Guard_Hit.AM_Guard_Hit" :InPlayRate 1.2 :InTimeToStartMontageAt 0.0 :bStopAllMontages true)
              (ユーティリティ|タイム|SetTimerbyFunctionName :FunctionName "EndHitReact" :Time 0.32 :bLooping false))))))
    (:then_1
      ;; 2026-12-05 戦闘の手触り: 当たったら一瞬止まり（ヒットストップ。カエデの側と同じくらい）、そのあとカエデから離れる向きへのける（KnockVel。EnemyAnim が動かす）
      (bind pl (Transformation|GetActorLocation (ゲーム|GetPlayerCharacter 0)))
      (bind (ax ay az) (演算|ベクター|BreakVector (- (Transformation|GetActorLocation) pl)))
      (変数|デフォルト|SetKnockVel (* (演算|ベクター|Normalize (演算|ベクター|MakeVector ax ay 0.0)) (* (演算|Float|Clamp(Float) Damage 0.0 40.0) 18.0)))
      (変数|アクタ|SetCustomTimeDilation :CustomTimeDilation 0.03)
      (ユーティリティ|タイム|SetTimerbyFunctionName :FunctionName "EndHitStop" :Time 0.07 :bLooping false)
      (変数|デフォルト|SetHP left))))

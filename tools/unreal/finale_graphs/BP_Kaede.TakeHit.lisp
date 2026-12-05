(fn TakeHit (Damage)
  ;; 2026-12-05: 回避してから InvulnUntil までは効かない（UpdateDodge）
  (bind dmg (演算|Float|SelectFloat 0.0 (演算|Float|Clamp(Float) Damage 0.0 100000.0) (< (ユーティリティ|タイム|GetGameTimeinSeconds) (変数|デフォルト|InvulnUntilを取得))))
  (bind nh (- (変数|デフォルト|HPを取得) dmg))
  (bind dead (<= nh 0.0))
  (bind (lx ly lz) (演算|ベクター|BreakVector (Transformation|GetActorLocation)))
  ;; 2026-12-05: 通しプレイの進行役が StoryRespawn を立てていたら、倒れたら RespawnLoc（いまのステップの始めの場所。中ボス戦は固定の生き返り地点）へ
  (bind back (演算|ベクター|SelectVector (変数|デフォルト|RespawnLocを取得) (演算|ベクター|SelectVector (演算|ベクター|MakeVector -2600.0 0.0 120.0) (変数|デフォルト|RespawnLocを取得) (> lz -9000.0)) (変数|デフォルト|StoryRespawnを取得)))
  (Transformation|SetActorLocation :NewLocation (演算|ベクター|SelectVector back (Transformation|GetActorLocation) dead) :bSweep false :bTeleport true)
  ;; 2026-12-05: 中ボス戦の固定の生き返り地点（RespawnYaw が -900 より大きいとき。進行役が決める）で戻るときは、
  ;;   戦いの場のほうを向き、敵（BP_Enemy）を、はじめに動き出した所へ戻す（体力はそのまま）。
  ;;   敵が生き返り地点までついてきて、倒れるたびに戻ったときの敵までの距離が縮むのを防ぐ（歩き確認 walk3）
  ;;   dead は HP から計算し直されるので、SetHP より前に置く
  (if (and dead (and (変数|デフォルト|StoryRespawnを取得) (> (変数|デフォルト|RespawnYawを取得) -900.0)))
    (ポーン|SetControlRotation (ゲーム|GetPlayerController 0) (演算|ローテータ|MakeRotator 0.0 -6.0 (変数|デフォルト|RespawnYawを取得)))
    (for e (アクタ|GetAllActorsOfClass "/Game/ShardsOfTime/Blueprints/BP_Enemy.BP_Enemy_C")
      (クラス|BPEnemy|ReturnHome e)))
  ;; 2026-12-05: 効いたら、ぎゅっと目を閉じる（UpdateFace が HurtUntil まで）
  (if (> dmg 0.0)
    (変数|デフォルト|SetHurtUntil (+ (ユーティリティ|タイム|GetGameTimeinSeconds) 0.3))
    ;; 2026-12-05 効果音（声は入れない）
    (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Hurt.SFX_Hurt" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.94 1.06)))
  (変数|デフォルト|SetHP (演算|Float|Clamp(Float) (演算|Float|SelectFloat 100.0 nh dead) 0.0 100.0)))

(fn TakeHit (Damage)
  (bind dmg (演算|Float|Clamp(Float) Damage 0.0 100000.0))
  (bind nh (- (変数|デフォルト|HPを取得) dmg))
  (bind dead (<= nh 0.0))
  (bind (lx ly lz) (演算|ベクター|BreakVector (Transformation|GetActorLocation)))
  ;; 2026-12-05: 通しプレイの進行役が StoryRespawn を立てていたら、倒れたら RespawnLoc（いまのステップの始めの場所）へ
  (bind back (演算|ベクター|SelectVector (変数|デフォルト|RespawnLocを取得) (演算|ベクター|SelectVector (演算|ベクター|MakeVector -2600.0 0.0 120.0) (変数|デフォルト|RespawnLocを取得) (> lz -9000.0)) (変数|デフォルト|StoryRespawnを取得)))
  (Transformation|SetActorLocation :NewLocation (演算|ベクター|SelectVector back (Transformation|GetActorLocation) dead) :bSweep false :bTeleport true)
  (変数|デフォルト|SetHP (演算|Float|Clamp(Float) (演算|Float|SelectFloat 100.0 nh dead) 0.0 100.0)))

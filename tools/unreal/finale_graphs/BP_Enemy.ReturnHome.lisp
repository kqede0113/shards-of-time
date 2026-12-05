(fn ReturnHome ()
  ;; 2026-12-05: カエデが倒れたら（BP_Kaede.TakeHit が呼ぶ）、はじめに動き出した所（StartLoc）へ戻る。体力はそのまま
  ;;   中ボス戦（固定の生き返り地点 story_steps.py の RESPAWN_* のある戦い）だけ。生き返り地点のそばに敵が居座り、戻ったとたんにまた倒れるのを防ぐ
  ;;   まだ動き出していない敵（しまってある・出番の前）はそのまま。高さはいまのまま（EnemyTick が毎コマ決める）
  (bind (sx sy sz) (演算|ベクター|BreakVector (変数|デフォルト|StartLocを取得)))
  (bind (x y z) (演算|ベクター|BreakVector (Transformation|GetActorLocation)))
  (bind home (演算|ベクター|MakeVector sx sy z))
  (if (and (> (変数|デフォルト|HomeZを取得) -90000.0) (> z -60000.0))
    (変数|デフォルト|SetPreLoc home)
    (Transformation|SetActorLocation :NewLocation home :bSweep false :bTeleport true)))

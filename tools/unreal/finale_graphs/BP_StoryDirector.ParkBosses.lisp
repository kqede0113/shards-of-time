(fn ParkBosses ()
  ;; いまの番人を止めて、置き場（ParkLoc。置いた場所）へ戻す。戻すと体力も戻る（ResetBoss）
  (bind ob (変数|デフォルト|Bossを取得))
  (if (ユーティリティ|IsValid ob)
    (クラス|BPBossGuardian|SetActive :self ob :Active false)
    (クラス|BPBossGuardian|SetHomeLoc :self ob :HomeLoc (クラス|BPBossGuardian|ParkLocを取得 ob))
    (クラス|BPBossGuardian|ResetBoss ob)))

(fn SkipMovie ()
  (変数|デフォルト|SetStarted true)
  (if (ユーティリティ|IsValid (変数|デフォルト|SeqPlayerを取得))
    (シーケンサー|プレイヤー|GotoEndandStop :self (変数|デフォルト|SeqPlayerを取得))))

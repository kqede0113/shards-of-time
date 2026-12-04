(fn SwitchEra_Mid ()
;; 2026-12-05: 渡れるいちばん先を MaxEra までにする（通しプレイの進行役が章ごとに広げる。既定 3 で前と同じ: 廃墟は RuinsUnlocked のときだけ）
  (bind era (変数|デフォルト|CurrentEraを取得))
  (bind mx (変数|デフォルト|MaxEraを取得))
  (bind lim (演算|Integer|SelectInt mx (演算|Integer|SelectInt mx 2 (< mx 2)) (変数|デフォルト|RuinsUnlockedを取得)))
  (変数|デフォルト|SetCurrentEra (演算|Integer|SelectInt 0 (+ era 1) (>= era lim)))
  (関数呼び出し|ApplyEra)
  (カメラフェード|StartCameraFade (ゲーム|GetPlayerCameraManager 0) 1.0 0.0 0.6 "(R=1.0,G=0.78,B=0.35,A=1.0)")
  (ユーティリティ|タイム|SetTimerbyFunctionName self "SwitchEra_End" 0.6))

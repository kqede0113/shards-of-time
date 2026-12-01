(event イベントBeginPlay
  (関数呼び出し|UpdateHands))

(event イベントTick (DeltaSeconds)
  (if (変数|デフォルト|Runningを取得)
    (if (> (変数|デフォルト|Delayを取得) 0.0)
      (変数|デフォルト|SetDelay (- (変数|デフォルト|Delayを取得) DeltaSeconds))
      (else
        (変数|デフォルト|SetSeconds (+ (変数|デフォルト|Secondsを取得) DeltaSeconds))
        (関数呼び出し|UpdateHands)))))

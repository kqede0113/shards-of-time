(fn UpdateFace ()
  ;; 2026-12-05 カエデの見た目: まばたきと目の表情、待機の小さな動き。毎コマ（UpdateWeapons から呼ぶ）
  ;;   まぶたの閉じ具合を KaedeMesh の Custom Primitive Data 0 に書く（M_KaedeToon が目の上に、まぶたとまつ毛の線を描く。setup_kaede_toon.py）
  ;;     まばたき: 0.07 秒で閉じ、0.03 秒そのまま、0.1 秒で開く。次は 2.2〜5.5 秒あと（ときどき続けて 2 回）
  ;;     表情: 攻撃のあと 0.9 秒は少し目を細める（0.22）、回避の直後（0.3）、攻撃を受けた直後はぎゅっと閉じる（0.85、TakeHit が HurtUntil を立てる）
  ;;   待機: 止まって 7〜12 秒たつと（攻撃のあと 2 秒は待つ）、AM_Kaede_IdleLook / Breath / Glance のどれかを流す（build_kaede_idles.py）。動き出したら止める
  (bind now (ユーティリティ|タイム|GetGameTimeinSeconds))
  (bind bt (- now (変数|デフォルト|BlinkStartを取得)))
  (bind blink (演算|Float|Clamp(Float) (演算|Float|Min(Float) (/ bt 0.07) (* (- bt 0.2) -10.0)) 0.0 1.0))
  (bind hurt (演算|Float|SelectFloat 0.85 0.0 (< now (変数|デフォルト|HurtUntilを取得))))
  (bind focus (演算|Float|SelectFloat 0.22 0.0 (< (- now (変数|デフォルト|LastAttackTimeを取得)) 0.9)))
  (bind dodge (演算|Float|SelectFloat 0.3 0.0 (< (- now (変数|デフォルト|LastDodgeを取得)) 0.4)))
  (bind lid (演算|Float|Max(Float) blink (演算|Float|Max(Float) hurt (演算|Float|Max(Float) focus dodge))))
  (bind still (< (演算|ベクター|VectorLength (Transformation|GetVelocity)) 10.0))
  (bind ai (コンポーネント|スケルタルメッシュ|GetAnimInstance (変数|デフォルト|KaedeMeshを取得)))
  (bind busy (アニメーション|モンタージュ|IsAnyMontagePlaying ai))
  (bind calm (> (- now (変数|デフォルト|LastAttackTimeを取得)) 2.0))
  (ユーティリティ|フロー制御|Sequence
    (:then_0
      (レンダリング|マテリアル|SetCustomPrimitiveDataFloat :self (変数|デフォルト|KaedeMeshを取得) :DataIndex 0 :Value lid)
      (if (>= now (変数|デフォルト|NextBlinkを取得))
        (変数|デフォルト|SetBlinkStart now)
        (変数|デフォルト|SetNextBlink (+ now (演算|Float|SelectFloat 0.28 (演算|ランダム|RandomFloatinRange 2.2 5.5) (< (演算|ランダム|RandomFloat) 0.15))))))
    (:then_1
      (ユーティリティ|フロー制御|Sequence
        (:then_0
          ;; 動き出したら、待機の小さな動きを止める（攻撃のあと 1.5 秒は攻撃のモンタージュかもしれないので止めない）
          (if (and (and (not still) (変数|デフォルト|IdlePlayingを取得)) (> (- now (変数|デフォルト|LastAttackTimeを取得)) 1.5))
            (アニメーション|モンタージュ|MontageStop :self ai :InBlendOutTime 0.3)
            (変数|デフォルト|SetIdlePlaying false))
          (if (not busy)
            (変数|デフォルト|SetIdlePlaying false)))
        (:then_1
          (if (or (not still) (or busy (not calm)))
            (変数|デフォルト|SetIdleSince now)
            (elif (> (- now (変数|デフォルト|IdleSinceを取得)) (変数|デフォルト|IdleWaitを取得))
              (変数|デフォルト|SetIdlePick (演算|ランダム|RandomIntegerinRange 0 2))
              (if (== (変数|デフォルト|IdlePickを取得) 0)
                (アニメーション|モンタージュ|MontagePlay :self ai :MontageToPlay "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/AM_Kaede_IdleLook.AM_Kaede_IdleLook" :InPlayRate 1.0 :InTimeToStartMontageAt 0.0 :bStopAllMontages true)
                (elif (== (変数|デフォルト|IdlePickを取得) 1)
                  (アニメーション|モンタージュ|MontagePlay :self ai :MontageToPlay "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/AM_Kaede_IdleBreath.AM_Kaede_IdleBreath" :InPlayRate 1.0 :InTimeToStartMontageAt 0.0 :bStopAllMontages true)
                  (else
                    (アニメーション|モンタージュ|MontagePlay :self ai :MontageToPlay "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/AM_Kaede_IdleGlance.AM_Kaede_IdleGlance" :InPlayRate 1.0 :InTimeToStartMontageAt 0.0 :bStopAllMontages true))))
              (変数|デフォルト|SetIdlePlaying true)
              (変数|デフォルト|SetIdleSince now)
              (変数|デフォルト|SetIdleWait (演算|ランダム|RandomFloatinRange 7.0 12.0)))))))))

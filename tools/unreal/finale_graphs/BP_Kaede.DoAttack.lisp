(fn DoAttack ()
  ;; r23: 3 段コンボ。前の攻撃から 0.3〜1.2 秒の間に押すと次の段、それより遅いと 1 段目から。0.3 秒より早い連打は流し直さない
  ;; 2026-12-05: 動きは剣の振り（AM_Kaede_Slash1〜3: 横薙ぎ・斬り上げ・振り下ろし。tools/unreal/build_kaede_slashes.py）。前はマネキンの素手の連打（AM_Kaede_Combo1〜3）
  ;; アニメ BP は上半身だけモンタージュを使う（kaede_upper_body_layer.py）ので、歩き・走りのまま振れる
  (bind now (ユーティリティ|タイム|GetGameTimeinSeconds))
  (bind since (- now (変数|デフォルト|LastAttackTimeを取得)))
  (bind nxt (演算|Integer|SelectInt (+ (演算|Integer|%(Integer) (変数|デフォルト|ComboIdxを取得) 3) 1) 1 (< since 1.2)))
  (bind ai (コンポーネント|スケルタルメッシュ|GetAnimInstance (変数|デフォルト|KaedeMeshを取得)))
  (ユーティリティ|フロー制御|Sequence
    (:then_0
      (if (> since 0.3)
        (if (== nxt 1)
          (アニメーション|モンタージュ|MontagePlay :self ai :MontageToPlay "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/AM_Kaede_Slash1.AM_Kaede_Slash1" :InPlayRate 1.35 :InTimeToStartMontageAt 0.0 :bStopAllMontages true)
          (elif (== nxt 2)
            (アニメーション|モンタージュ|MontagePlay :self ai :MontageToPlay "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/AM_Kaede_Slash2.AM_Kaede_Slash2" :InPlayRate 1.35 :InTimeToStartMontageAt 0.0 :bStopAllMontages true)
            (elif (== nxt 3)
              (アニメーション|モンタージュ|MontagePlay :self ai :MontageToPlay "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/AM_Kaede_Slash3.AM_Kaede_Slash3" :InPlayRate 1.2 :InTimeToStartMontageAt 0.0 :bStopAllMontages true))))
        ;; 当たる瞬間（手の速さがいちばん大きいコマ 0.40 / 0.40 / 0.80 秒を再生の速さ 1.35 / 1.35 / 1.2 で割った時刻）にダメージ
        ;; 剣の光の軌跡（SlashTrail）を振り始めから光らせ、当たる瞬間の 0.15 秒あとに消す（EndSlashTrail は ApplyComboHit が掛ける）
        ;; 2026-12-05 効果音: 振りの音（段ごとに 3 種、高さを少し揺らす）。現代は刻銃を撃つ音（tools/audio/make_combat_sfx.py）
        (if (== (クラス|BPEraManager|CurrentEraを取得 (変数|デフォルト|EraMgrを取得)) 1)
          (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_TimeGun.SFX_TimeGun" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.95 1.05))
          (else
            (if (== nxt 1)
              (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Swing1.SFX_Swing1" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.95 1.05))
              (elif (== nxt 2)
                (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Swing2.SFX_Swing2" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.95 1.05))
                (else
                  (オーディオ|PlaySound2D :Sound "/Game/ShardsOfTime/Audio/SFX/Combat/SFX_Swing3.SFX_Swing3" :PitchMultiplier (演算|ランダム|RandomFloatinRange 0.95 1.05)))))))
        (ユーティリティ|タイム|ClearTimerbyFunctionName :FunctionName "EndSlashTrail")
        (コンポーネント|アクティベート|SetActive :self (変数|デフォルト|SlashTrailを取得) :bNewActive true :bReset true)
        (ユーティリティ|タイム|ClearTimerbyFunctionName :FunctionName "ApplyComboHit")
        (ユーティリティ|タイム|SetTimerbyFunctionName :FunctionName "ApplyComboHit" :Time (演算|Float|SelectFloat 0.67 0.296 (== nxt 3)) :bLooping false)
        (変数|デフォルト|SetComboIdx nxt)
        (変数|デフォルト|SetLastAttackTime now)))
    (:then_1
        (bind em (変数|デフォルト|EraMgrを取得))
        (クラス|BPEraManager|SetAttackCount :self em :AttackCount (+ (クラス|BPEraManager|AttackCountを取得 em) 1)))))

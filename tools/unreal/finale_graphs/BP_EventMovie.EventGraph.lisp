;; BP_EventMovie: イベントムービー（Movie）を始めの 0.3 秒後に 1 回だけ再生。左クリック / Esc で飛ばす。ほかの Level Sequence が動いていれば再生しない（MRQ の書き出し中など）
;;   再生中はカエデ（ポーン）の入力を切る（移動・視点・攻撃・時代の切り替えはすべてカエデの Enhanced Input）。
;;   飛ばしたクリックで攻撃が出ないように、入力を戻すのは、再生が止まり、左クリックと Esc が離れてから
(event イベントTick (DeltaSeconds)
  (bind t (+ (変数|デフォルト|Tを取得) DeltaSeconds))
  (bind pc (ゲーム|GetPlayerController 0))
  (bind pawn (ゲーム|GetPlayerPawn 0))
  (ユーティリティ|フロー制御|Sequence
    (:then_0
      (変数|デフォルト|SetT t)
      (if (and (not (変数|デフォルト|Startedを取得)) (> t 0.3))
        (変数|デフォルト|SetStarted true)
        (if (== (ユーティリティ|配列|Length (アクタ|GetAllActorsOfClass "/Script/LevelSequence.LevelSequenceActor")) 0)
          (シーケンサー|プレイヤー|CreateLevelSequencePlayer :LevelSequence (変数|デフォルト|Movieを取得)
            (:then
              (変数|デフォルト|SetSeqPlayer _returnvalue)
              (シーケンサー|プレイヤー|Play :self (変数|デフォルト|SeqPlayerを取得))
              (入力|DisableInput :self pawn :PlayerController pc)
              (入力|SetIgnoreMoveInput :self pc :bNewMoveInput true)
              (入力|SetIgnoreLookInput :self pc :bNewLookInput true)
              (変数|デフォルト|SetPlaying true))))))
    (:then_1
      (if (変数|デフォルト|Playingを取得)
        (ユーティリティ|フロー制御|Sequence
          (:then_0
            (if (or (ゲーム|プレイヤー|WasInputKeyJustPressed :self pc :Key "LeftMouseButton") (ゲーム|プレイヤー|WasInputKeyJustPressed :self pc :Key "Escape"))
              (シーケンサー|プレイヤー|GotoEndandStop :self (変数|デフォルト|SeqPlayerを取得))))
          (:then_1
            (if (and (not (シーケンサー|プレイヤー|IsPlaying :self (変数|デフォルト|SeqPlayerを取得)))
                     (and (not (ゲーム|プレイヤー|IsInputKeyDown :self pc :Key "LeftMouseButton"))
                          (not (ゲーム|プレイヤー|IsInputKeyDown :self pc :Key "Escape"))))
              (入力|ResetIgnoreMoveInput :self pc)
              (入力|ResetIgnoreLookInput :self pc)
              (入力|EnableInput :self pawn :PlayerController pc)
              (変数|デフォルト|SetPlaying false))))))))

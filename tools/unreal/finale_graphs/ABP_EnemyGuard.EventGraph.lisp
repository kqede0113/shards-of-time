;; path: /Game/ShardsOfTime/Characters/Enemy
(event イベントを追加|イベントBlueprintUpdateAnimation (DeltaTimeX)
  ;; 敵は SetActorLocation で動くので、持ち主の位置の前のコマからの水平の変化 ÷ 時間を、なめらかにして MoveSpeed にする（ブレンドスペースの X）
  (bind o (Animation|GetOwningActor))
  (if (ユーティリティ|IsValid o)
    (bind (x y z) (演算|ベクター|BreakVector (Transformation|GetActorLocation o)))
    (bind dx (- x (変数|デフォルト|LastLocXを取得)))
    (bind dy (- y (変数|デフォルト|LastLocYを取得)))
    (bind raw (ユーティリティ|オペレータ|除算する (演算|ベクター|VectorLength (演算|ベクター|MakeVector dx dy 0.0)) (演算|Float|Max(Float) DeltaTimeX 0.001)))
    (ユーティリティ|フロー制御|Sequence
      (:then_0
        (変数|デフォルト|SetMoveSpeed (演算|インタポレーション|FInterpTo (変数|デフォルト|MoveSpeedを取得) (演算|Float|SelectFloat 0.0 raw (> raw 1500.0)) DeltaTimeX 10.0)))
      (:then_1
        ;; マネキンの BS_Idle_Walk_Run は、歩きを 300、走りを 600 に置いている（アニメのルートが進む速さ: 歩き 300・走り 593）。速さはそのまま入れる
        ;; 歩きの範囲（〜300cm/s）: 60cm/s 以上は歩きだけを流し（300）、再生の速さを 速さ ÷ 300 にする（待機と混ぜると足が滑った）
        ;; 確かめ: tools/unreal/foot_slide_probe.py（接地した足の、体の進む向きの速さ。0 に近いほど滑らない）
        (変数|デフォルト|SetBSSpeed (演算|Float|SelectFloat (演算|Float|Min(Float) (* (変数|デフォルト|MoveSpeedを取得) 5.0) 300.0) (変数|デフォルト|MoveSpeedを取得) (< (変数|デフォルト|MoveSpeedを取得) 300.0)))
        (変数|デフォルト|SetBSRate (演算|Float|SelectFloat (演算|Float|Clamp(Float) (/ (変数|デフォルト|MoveSpeedを取得) 300.0) 0.35 1.0) 1.0 (< (変数|デフォルト|MoveSpeedを取得) 300.0)))
        (変数|デフォルト|SetLastLocX x)
        (変数|デフォルト|SetLastLocY y)))))

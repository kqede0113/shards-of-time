(event イベントBeginPlay
  (for a (アクタ|GetAllActorswithTag "Pacer")
    (変数|デフォルト|SetPaceActor a)
    (変数|デフォルト|SetHome (Transformation|GetActorLocation a))))

(event イベントTick (DeltaSeconds)
  (bind pa (変数|デフォルト|PaceActorを取得))
  (if (ユーティリティ|IsValid pa)
    (bind t (+ (変数|デフォルト|PaceTimeを取得) DeltaSeconds))
    (bind s (演算|三角関数|Sin(Radians) (* t 0.7)))
    (bind cs (演算|三角関数|Cos(Radians) (* t 0.7)))
    (bind moving (> (演算|Float|Absolute(Float) cs) 0.2))
    (bind yaw (演算|Float|SelectFloat -90.0 90.0 (> cs 0.0)))
    (ユーティリティ|フロー制御|Sequence
      (:then_0
        (Transformation|SetActorLocation :self pa :NewLocation (+ (変数|デフォルト|Homeを取得) (演算|ベクター|MakeVector (* s 150.0) 0.0 0.0)) :bSweep false :bTeleport true)
        (Transformation|SetActorRotation :self pa :NewRotation (演算|ローテータ|SelectRotator (演算|インタポレーション|RInterpTo (Transformation|GetActorRotation pa) (演算|ローテータ|MakeRotator 0.0 0.0 yaw) DeltaSeconds 3.0) (Transformation|GetActorRotation pa) moving) :bTeleportPhysics true))
      (:then_1
        (変数|デフォルト|SetPaceTime t)))))

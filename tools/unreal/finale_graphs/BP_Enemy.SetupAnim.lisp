(fn SetupAnim ()
  ;; 骨入りの体（子の BP の Rig）があれば、元の体（Body、スタティックメッシュ）は隠す（撃破の分解の形として残す）
  (bind r (アクタ|GetComponentbyClass :ComponentClass "/Script/Engine.SkeletalMeshComponent"))
  (変数|デフォルト|SetRigMesh r)
  (if (ユーティリティ|IsValid r)
    (レンダリング|SetVisibility :self (変数|デフォルト|Bodyを取得) :bNewVisibility false :bPropagateToChildren false)))

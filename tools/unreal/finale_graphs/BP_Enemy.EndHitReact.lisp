(fn EndHitReact ()
  ;; 被弾（後ろへ倒れるやられの、最初ののけぞりだけ）を 0.32 秒で止めて、元の動きへ戻す
  (if (ユーティリティ|IsValid (変数|デフォルト|RigMeshを取得))
    (アニメーション|モンタージュ|MontageStop :self (コンポーネント|スケルタルメッシュ|GetAnimInstance (変数|デフォルト|RigMeshを取得)) :InBlendOutTime 0.25)))

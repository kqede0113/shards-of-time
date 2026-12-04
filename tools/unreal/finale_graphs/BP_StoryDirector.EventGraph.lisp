;; BP_StoryDirector: 通しプレイの進行役（2026-12-05）。日常パート（BP_SliceDirector）が 5時59分（Stage 2）に入ったら引き継ぎ、エンディングまで進める
;;   ステップの中身は配列（tools/unreal/story_steps.py → setup_story_steps.py）。グラフは汎用で、待ち方（CurWait）と行動（SAct）の番号で分ける
(event イベントBeginPlay
  (関数呼び出し|InitStory))

(event イベントTick (DeltaSeconds)
  (関数呼び出し|StoryTick :DeltaSeconds DeltaSeconds))

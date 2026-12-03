#!/bin/sh
# スタンドアロン（-game、1920×1200 の 126.5% = 2560×1440 相当）で、4 時代 × 重い所の fps を測る（r20）
#   EnableCheats + Ghost + BugItGo でカメラを動かし、csvprofile の最後の 1/8 の平均を出す（tools/unreal/csv_summary.py）
#   エディタは閉じておく。結果は Saved/fps_sweep.txt
# 使い方: sh tools/unreal/fps_sweep.sh
OUT=Saved/fps_sweep.txt
: > $OUT
UE="/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe"
run(){
  if [ -n "$ONLY" ] && ! echo ",$ONLY," | grep -q ",$1,"; then return; fi
  LOG="$(cygpath -w $TEMP)\sweep_$1.log"; rm -f "$TEMP/sweep_$1.log"
  "$UE" "$(pwd -W)/ShardsOfTime.uproject" -game -fullscreen -ResX=1920 -ResY=1200 -nosplash -NoSound \
    -ExecCmds="r.ScreenPercentage 126.5,r.VSync 0,t.MaxFPS 0,$2,EnableCheats,Ghost,$3,csvprofile frames=1800" -abslog="$LOG" > /dev/null 2>&1 &
  sleep 40
  G=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader)
  C=$(powershell -NoProfile -Command "[math]::Round(((Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 1 -MaxSamples 3).CounterSamples | Measure-Object CookedValue -Average).Average,1)")
  for i in $(seq 1 60); do sleep 5; grep -aq "Capture Ended" "$TEMP/sweep_$1.log" 2>/dev/null && break; done
  taskkill //IM UnrealEditor.exe > /dev/null 2>&1
  for i in $(seq 1 20); do tasklist | grep -q UnrealEditor.exe || break; sleep 3; done
  f=$(ls -t Saved/Profiling/CSV/*.csv | head -1)
  echo "$1 | $(python tools/unreal/csv_summary.py "$f" | tail -1 | cut -c13-140) | GPU使用率 $G CPU $C%" >> $OUT
}
# r22b: ONLY="present_plaza" のように名前を渡すと、その所だけ測る（結果は Saved/fps_sweep_only.txt）
if [ -n "$ONLY" ]; then OUT=Saved/fps_sweep_only.txt; : > $OUT; fi
for e in 0:past 1:present 2:future 3:ruins; do
  n=${e#*:}; k="ke * SetEra ${e%%:*}"
  run ${n}_plaza "$k" "BugItGo -2500 -2500 250 0 45"
  run ${n}_streetB "$k" "BugItGo -9000 0 250 2 0"
  run ${n}_forest "$k" "BugItGo -60000 40000 3000 -15 45"
  run ${n}_paddies "$k" "BugItGo -45000 25000 3000 -35 45"   # 西の棚田（上から。東の畑の座標では BugItGo が効かず、広場の近くのままだった）
  run ${n}_bird "$k" "BugItGo -95000 -62000 32000 -17 33"
done
# 2026-12-03: カエデが画面に映った状態（Chiffon の髪と裾が動く）。BugItGo を使わず、始めの三人称のカメラのまま
run kaede_start "ke * SetEra 0" "stat none"
echo DONE >> $OUT

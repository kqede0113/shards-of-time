#!/bin/sh
# r23: 動きの短い動画（mp4）を撮る（プレイ中に）。使い方: sh tools/unreal/fx_record.sh <場面 kill|combo|rin06> <ゲームの秒数> <名前>
#   tools/unreal/fx_record.py が毎コマ Shot を保存し、撮れたコマ数とゲームの秒数から、実時間の速さになるコマ速度で ffmpeg でつなぐ
#   出力: Saved/Screenshots/review_20261203/<名前>.mp4
D=Saved/Screenshots/review_20261203
FF="/c/Program Files/ffmpeg-8.1.2-essentials_build/ffmpeg-8.1.2-essentials_build/bin/ffmpeg.exe"
rm -rf Saved/Screenshots/WindowsEditor Saved/fx_record.txt
echo "$1 $2" > Saved/fx_record_cfg.txt
python tools/unreal/run_in_editor.py tools/unreal/fx_record.py >/dev/null 2>&1
until [ -f Saved/fx_record.txt ]; do sleep 1; done
sleep 3
read N T < Saved/fx_record.txt
echo "frames $N game seconds $T"
FPS=$(python -c "print(max(10, min(60, round($N / $T))))")
mkdir -p Saved/fx_frames && rm -f Saved/fx_frames/*.png
i=0
for f in $(ls Saved/Screenshots/WindowsEditor/ScreenShot*.png | sort); do
  cp "$f" "Saved/fx_frames/f_$(printf %05d $i).png"; i=$((i+1))
done
"$FF" -y -loglevel error -framerate "$FPS" -i Saved/fx_frames/f_%05d.png -vf "scale=1280:-2" -c:v libx264 -pix_fmt yuv420p -crf 22 "$D/$3.mp4"
ls -la "$D/$3.mp4"

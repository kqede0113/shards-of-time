#!/bin/sh
# イベントムービーを MRQ で書き出して mp4 にする。使い方: sh tools/unreal/render_movie.sh <Level Sequence のパス> <名前> [幅 高さ]
#   出力: Saved/Screenshots/review_20261203/movie_<名前>.mp4（60fps）。音はシーケンスの音のトラックから、元の wav を後で重ねる（MRQ の PIE は音を書けない）
D=Saved/Screenshots/review_20261203
FF="/c/Program Files/ffmpeg-8.1.2-essentials_build/ffmpeg-8.1.2-essentials_build/bin/ffmpeg.exe"
rm -rf "Saved/MovieRenders/$2" Saved/render_movie_done.txt
echo "$1 $2 $3 $4" > Saved/render_movie_cfg.txt
python tools/unreal/run_in_editor.py tools/unreal/export_sequence_audio.py
python tools/unreal/run_in_editor.py tools/unreal/render_movie.py > /dev/null 2>&1
until [ -f Saved/render_movie_done.txt ]; do sleep 5; done
cat Saved/render_movie_done.txt; echo
"$FF" -y -loglevel error -framerate 60 -i "Saved/MovieRenders/$2/f_%05d.png" -c:v libx264 -pix_fmt yuv420p -crf 20 "$D/movie_$2.mp4"
python tools/unreal/mix_sequence_audio.py "$2"
ls -la "$D/movie_$2.mp4"

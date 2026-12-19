#!/bin/bash
# sheet.sh video.mp4 out.jpg : 4x4 grid of frames
f=$1; d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f"); r=$(python3 -c "print(16/$d)")
ffmpeg -v error -y -i "$f" -vf "fps=$r,scale=270:-1,tile=8x2" -frames:v 1 "$2"

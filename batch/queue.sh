#!/bin/bash
# Renders every videos/NNN-*/ that has storyboard.json + a .queued marker, 3 at a time; loops forever.
cd /home/user/youtube-studio/videos
while true; do
  for q in */.queued; do
    [ -e "$q" ] || continue
    while [ $(pgrep -fc "make_video.py render") -ge 3 ]; do sleep 10; done
    d=$(dirname $q); rm -f $q
    (cd $d && python3 ~/.claude/skills/youtube-studio/scripts/make_video.py render storyboard.json -o video.mp4 > render.log 2>&1 && touch .rendered) &
    sleep 5
  done
  sleep 15
done

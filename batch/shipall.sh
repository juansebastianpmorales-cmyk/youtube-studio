#!/bin/bash
# publish every QC'd (.ok) video not yet published, oldest first; stop at the first failure
cd "$(dirname "$0")"/../videos
for d in */; do d=${d%/}; [ -e $d/.ok ] && [ ! -e $d/published.txt ] || continue
  python3 "$(dirname "$0")"/ship.py $d || exit 1
done

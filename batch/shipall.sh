#!/bin/bash
# publish every QC'd (.ok) video not yet published, oldest first; stop at the first failure
S=$(cd "$(dirname "$0")" && pwd)
cd "$S/../videos"
for d in */; do d=${d%/}; [ -e $d/.ok ] && [ ! -e $d/published.txt ] || continue
  python3 "$S/ship.py" $d || exit 1
done

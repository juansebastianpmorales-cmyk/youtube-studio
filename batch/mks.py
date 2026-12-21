"""mks.py DIR < scenes.json : story-look storyboard (narrator voice only, 3D world, 2D characters)."""
import json, sys, os
d = sys.argv[1]; os.makedirs(d, exist_ok=True)
sc = json.load(sys.stdin)
sb = {"format": "short", "look": "story", "voice": "auto",
      "style": {"fg": "#FFFFFF", "accent": "#FFB000"}, "scenes": sc}
json.dump(sb, open(os.path.join(d, "storyboard.json"), "w"), ensure_ascii=False, indent=1)
print("wrote", d)

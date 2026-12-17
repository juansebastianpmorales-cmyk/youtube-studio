#!/bin/bash
# Installs the youtube + youtube-studio Claude skills from this repo. Safe to re-run.
set -e
cd "$(dirname "$0")"
pip install -q --root-user-action=ignore yt-dlp youtube-transcript-api requests pillow numpy faster-whisper || true
command -v ffmpeg >/dev/null || apt-get install -y -qq ffmpeg >/dev/null 2>&1 || true
command -v espeak-ng >/dev/null || apt-get install -y -qq espeak-ng >/dev/null 2>&1 \
  || (apt-get update -qq >/dev/null 2>&1 && apt-get install -y -qq espeak-ng >/dev/null 2>&1) || true
fc-list | grep -qi "color emoji" || apt-get install -y -qq fonts-noto-color-emoji >/dev/null 2>&1 || true
# Optional natural Spanish voice (needs huggingface.co reachable)
V=~/.local/share/piper; HF=https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/sharvard/medium
if [ ! -f "$V/es_ES-sharvard-medium.onnx" ]; then
  mkdir -p "$V"
  if pip install -q --root-user-action=ignore piper-tts \
     && curl -fsSL -o "$V/es_ES-sharvard-medium.onnx.json" "$HF/es_ES-sharvard-medium.onnx.json" \
     && curl -fsSL -o "$V/es_ES-sharvard-medium.onnx" "$HF/es_ES-sharvard-medium.onnx"; then
    echo "piper voice installed"
  else
    rm -f "$V"/es_ES-sharvard-medium.*; echo "piper voice not installed (espeak-ng will be used)"
  fi
fi
mkdir -p ~/.claude/skills
for s in skills/*/; do
  n=$(basename "$s"); rm -rf ~/.claude/skills/"$n"; cp -r "$s" ~/.claude/skills/"$n"
done
echo "installed skills: $(ls skills | tr '\n' ' ')"

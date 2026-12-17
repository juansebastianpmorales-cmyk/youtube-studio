---
name: youtube
description: >-
  Fetch YouTube transcripts, video metadata, search results, and channel or playlist video lists, with no API key.
  Use when the user shares a YouTube link or asks to summarize, quote, translate or analyze a video, search YouTube, or list a channel's or playlist's videos.
---
# YouTube
Helper next to this file; needs network access to www.youtube.com.
```bash
S=~/.claude/skills/youtube/yt.py
python3 $S transcript <URL_or_ID> [--lang es,en] [--timestamps]
python3 $S info <URL_or_ID>       # title, channel, date, duration, views, description, chapters
python3 $S search "query" -n 10   # one JSON line per video
python3 $S channel @handle -n 20  # latest uploads
python3 $S playlist <URL_or_ID> -n 50
```
- Long transcripts: save to a scratchpad file and read in parts before summarizing.
- Cite timestamps when summarizing. No captions or restricted video: say so, don't guess.
- HTTP 429 from YouTube means rate limiting: wait and retry later.

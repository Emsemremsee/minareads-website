"""Fetch mina's current Instagram stories via the official Instagram Graph API
and write them into <out>/stories/ (media files + stories.json).

Env: IG_USER_ID, IG_ACCESS_TOKEN (GitHub secrets). Without them, an empty
stories.json is written and the site falls back to the stories menu.
"""
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://graph.facebook.com/v26.0"
out = Path(sys.argv[1] if len(sys.argv) > 1 else "_site") / "stories"
out.mkdir(parents=True, exist_ok=True)

user_id = os.environ.get("IG_USER_ID", "").strip()
token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
stories = []

if user_id and token:
    q = urllib.parse.urlencode({
        "fields": "id,media_type,media_url,thumbnail_url,timestamp,permalink",
        "access_token": token,
    })
    try:
        with urllib.request.urlopen(f"{API}/{user_id}/stories?{q}", timeout=30) as r:
            data = json.load(r).get("data", [])
    except Exception as e:  # never break the deploy because of Instagram
        print(f"Could not fetch stories: {type(e).__name__}", file=sys.stderr)
        data = []
    # Instagram returns newest first; stories play oldest first
    for item in reversed(data):
        is_video = item.get("media_type") == "VIDEO"
        url = item.get("media_url")
        kind = "video" if (is_video and url) else "image"
        if not url:  # e.g. video with licensed music: media_url is omitted
            url = item.get("thumbnail_url")
        if not url:
            continue
        ext = ".mp4" if kind == "video" else ".jpg"
        name = f"{item['id']}{ext}"
        try:
            urllib.request.urlretrieve(url, out / name)
        except Exception as e:
            print(f"Skipping {item['id']}: {type(e).__name__}", file=sys.stderr)
            continue
        stories.append({
            "id": item["id"],
            "type": kind,
            "file": f"stories/{name}",
            "timestamp": item.get("timestamp"),
            "permalink": item.get("permalink"),
            "source": "Instagram",
        })
else:
    print("IG_USER_ID / IG_ACCESS_TOKEN not set: publishing without stories.")

(out / "stories.json").write_text(json.dumps(stories, indent=1), encoding="utf-8")
print(f"{len(stories)} stories written.")

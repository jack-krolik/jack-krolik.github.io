#!/usr/bin/env python3
"""Fetch the Substack RSS feed and write the newest posts to posts.json.

Run by .github/workflows/substack.yml on a schedule. Standard library only.
Usage: python3 scripts/update_posts.py [feed_url] [output_path]
"""
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED = sys.argv[1] if len(sys.argv) > 1 else "https://themonthlyjack.substack.com/feed"
OUT = sys.argv[2] if len(sys.argv) > 2 else "posts.json"
KEEP = 12


def main():
    req = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0 (feed reader)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        root = ET.fromstring(resp.read())

    posts = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not title or not link.startswith("https://"):
            continue
        date = ""
        try:
            date = parsedate_to_datetime(item.findtext("pubDate")).date().isoformat()
        except (TypeError, ValueError):
            pass
        posts.append({
            "title": title,
            "subtitle": (item.findtext("description") or "").strip(),
            "url": link,
            "date": date,
        })

    if not posts:
        # Keep the existing file rather than blanking the site's list.
        sys.exit("No posts found in feed; posts.json left unchanged.")

    posts.sort(key=lambda p: p["date"], reverse=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(json.dumps(p, ensure_ascii=False) for p in posts[:KEEP]) + "\n]\n")
    print(f"Wrote {min(len(posts), KEEP)} posts to {OUT}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Fetch the Substack RSS feed and write the newest posts to posts.json.

Run by .github/workflows/substack.yml on a schedule. Standard library only.
Usage: python3 scripts/update_posts.py [feed_url] [output_path]

Substack answers GitHub's servers with 403, so when the direct request fails
the feed is read through the rss2json.com relay instead.
"""
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED = sys.argv[1] if len(sys.argv) > 1 else "https://themonthlyjack.substack.com/feed"
OUT = sys.argv[2] if len(sys.argv) > 2 else "posts.json"
RELAY = "https://api.rss2json.com/v1/api.json?rss_url="
KEEP = 12


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (feed reader)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def clean(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text or "")).strip()


def direct():
    posts = []
    for item in ET.fromstring(get(FEED)).iter("item"):
        date = ""
        try:
            date = parsedate_to_datetime(item.findtext("pubDate")).date().isoformat()
        except (TypeError, ValueError):
            pass
        posts.append((item.findtext("title"), item.findtext("description"), item.findtext("link"), date))
    return posts


def relay():
    data = json.loads(get(RELAY + urllib.parse.quote(FEED, safe="")))
    if data.get("status") != "ok":
        raise ValueError("relay: " + str(data.get("message")))
    return [(i.get("title"), i.get("description"), i.get("link"), (i.get("pubDate") or "")[:10])
            for i in data.get("items", [])]


def main():
    try:
        raw, source = direct(), "Substack"
    except (urllib.error.URLError, ET.ParseError, TimeoutError) as err:
        print(f"Direct fetch failed ({err}); trying the relay.")
        raw, source = relay(), "rss2json relay"

    posts = []
    for title, subtitle, link, date in raw:
        title, link = clean(title), (link or "").strip()
        if not title or not link.startswith("https://"):
            continue
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date or ""):
            date = ""
        posts.append({"title": title, "subtitle": clean(subtitle), "url": link, "date": date})

    if not posts:
        # Keep the existing file rather than blanking the site's list.
        sys.exit("No posts found in feed; posts.json left unchanged.")

    posts.sort(key=lambda p: p["date"], reverse=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(json.dumps(p, ensure_ascii=False) for p in posts[:KEEP]) + "\n]\n")
    print(f"Wrote {min(len(posts), KEEP)} posts to {OUT} (via {source})")


if __name__ == "__main__":
    main()

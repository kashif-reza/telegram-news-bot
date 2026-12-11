#!/usr/bin/env python3
"""Live feed test — no Telegram token needed.

Fetches every feed in bot.py (50 feeds as of 10 Dec 2026: 33 Bangladesh
+ 17 world), prints how many items each returned, and shows real
headlines with dates, sources and links.
Also dry-runs the /bd (top 10), /world (top 5), /trending (top 10 BD
+ top 5 world) and /latest (top 5) logic.

Run:  python test_feeds.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from bot import ALL_FEEDS, BD_FEEDS, WORLD_FEEDS, fetch_bd, fetch_world, fetch_all


def main() -> int:
    print("=== Per-feed check (live) ===")
    ok = 0
    for name, url in ALL_FEEDS:
        from bot import _fetch_feed

        items = _fetch_feed(name, url)
        status = "OK " if items else "EMPTY/FAILED"
        if items:
            ok += 1
        print(f"[{status}] {name:22} {len(items):3} items  {url}")
        if items:
            print(f"       e.g. {items[0]['title'][:100]}")
    print(f"\n{ok}/{len(ALL_FEEDS)} feeds returned items.\n")

    print("=== /bd — top 10 Bangladesh ===")
    for i, it in enumerate(fetch_bd()[:10], 1):
        print(f"{i}. [{it['source']}] {it['title']}\n   {it['link']}")

    print("\n=== /world — top 5 international ===")
    for i, it in enumerate(fetch_world()[:5], 1):
        print(f"{i}. [{it['source']}] {it['title']}\n   {it['link']}")

    print("\n=== /trending — 10 BD + 5 world, newest first ===")
    combined = fetch_bd()[:10] + fetch_world()[:5]
    combined.sort(key=lambda x: x["ts"], reverse=True)
    for i, it in enumerate(combined, 1):
        print(f"{i}. [{it['source']}] {it['title']}")

    print("\n=== /latest — latest 5 across all sources ===")
    for i, it in enumerate(fetch_all()[:5], 1):
        print(f"{i}. [{it['source']}] {it['title']}")

    # Dedupe check
    all_items = fetch_all()
    links = [it["link"] for it in all_items]
    print(f"\nTotal unique items across all feeds: {len(all_items)} "
          f"(duplicates removed: {len(links) == len(set(links))})")
    return 0 if ok >= 5 else 1


if __name__ == "__main__":
    raise SystemExit(main())

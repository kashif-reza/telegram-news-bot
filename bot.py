#!/usr/bin/env python3
"""
Telegram News Bot — trending news from Bangladesh + the world.

Free public RSS feeds only, no paid API key needed.
Token is read from the TELEGRAM_BOT_TOKEN environment variable only
(never hard-coded). See README.md and .env.example.

Commands:
  /start     - welcome (English + Bangla)
  /bd        - top 10 Bangladesh news
  /world     - top 5 international news
  /trending  - top 10 BD + top 5 world, newest first
  /latest    - latest 5 across all sources
  /help      - list of commands

Delivery: BOTH — ask anytime (commands above) AND an automatic
morning/evening digest, sent to you only (never auto-posted to a
channel). The digest is OFF unless DIGEST_CHAT_ID is set; see
README.md. Default digest times are 08:00 and 20:00 Asia/Dhaka,
changeable with DIGEST_TIMES="08:00,20:00".

Run:  pip install -r requirements.txt
      TELEGRAM_BOT_TOKEN=... python bot.py
"""

import asyncio
import calendar
import html
import logging
import os
import time
import urllib.request
from datetime import datetime, time as dtime, timezone
from zoneinfo import ZoneInfo

import feedparser
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from telegram.request import HTTPXRequest

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger("newsbot")

USER_AGENT = {"User-Agent": "Mozilla/5.0 TelegramNewsBot/1.0 (RSS reader)"}
FETCH_TIMEOUT = 15  # seconds per feed
CACHE_TTL = 600  # 10 minutes
DHAKA = ZoneInfo("Asia/Dhaka")

# ---------------------------------------------------------------- feeds ----
# Only feeds verified live (see test_feeds.py output).
#   Original 7 verified 8 Dec 2026.
#   15 more added 9 Dec 2026 after live-testing all 50 media on the list
#   (22 feeds total now). Each added feed returned HTTP 200 with >=1
#   entry with title + link.
# Dropped (do not re-add without re-testing):
#   Dhaka Tribune  - https://www.dhakatribune.com/rss -> HTTP 403
#   bdnews24       - https://bdnews24.com/feed -> HTTP 200 but 0 entries
#   Reuters        - https://www.reuters.com/rssfeed/topNews -> HTTP 401
#   AP News        - https://apnews.com/rss -> HTTP 403 (was: connection closed)
#   Jugantor, Kaler Kantho, Samakal, Inqilab, Jagonews24, Somoy TV,
#     Jamuna TV, RTV -> HTTP 403 on /feed, /rss and /rss.xml
#   Ittefaq        - /feed 404, /rss and /rss.xml 403
#   Bangladesh Pratidin, Channel 24, Ekattor TV, TRT World
#                  - HTTP 200 but 0 entries on /feed, /rss and /rss.xml
#   Naya Diganta, Bangla Tribune, Independent TV, DBC News
#                  - connection closed, no response
#   Janakantha     - /rss connection closed, /feed and /rss.xml 403
#   Amader Shomoy, ATN News -> HTTP 404 on /rss, /feed and /rss.xml
#   France 24, Euronews, AFP -> VM proxy tunnel 403 Forbidden
#   NDTV           - FeedBurner 200 but 0 entries, /rss 403
#   VOA            - /rss 200 but 0 entries, /z/1708 404
#   9 Dec 2026, second BD pass (7 more BD feeds added, 12 BD total):
#   New Age, Daily Sun, The Observer, RisingBD, Bangla News24,
#     Dhaka Post, BSS -> HTTP 403 on /feed, /rss and /rss.xml
#   Financial Express -> HTTP 404 on /rss.xml, /feed, /rss, /rss/feed
#   VOA Bangla     -> 404 on /rss.xml and /feed; 200 but 0 entries on
#                     /rss and /api/zy$ote$ir
#   DW Bangla /rdf/rss-be-all and /xml/rss-be-all -> 200 but 0 entries
#     (only /rdf/rss-ben-all works, 9 items)
#   Manab Zamin, UNB -> HTTP 404; Sarabangla -> HTTP 525
#   Daily Observer BD, Ittefaq, Naya Diganta, Janakantha, Independent TV,
#     DBC News, Somoy TV -> connection closed / 403 on alt URLs
#   Dhaka Tribune  -> 404 on /feed and /feed.xml, connection closed on
#                     /rss.xml (still blocked, as on 8-9 Dec)
#   bdnews24, Channel 24, Ekattor TV, RTV -> 200 but 0 entries on
#     /rss.xml and /feed.xml
#   Al Jazeera Bangla -> same URL as Al Jazeera world feed already in
#     WORLD_FEEDS, not added twice.
#   Daily Star Bangla -> only 1 usable item on /rss.xml (retested
#     twice); added anyway, it meets the >=1 rule but contributes little.
#   10 Dec 2026, Facebook-first BD media pass (4 more BD feeds added,
#     16 BD total): Hi News, Ajker Patrika, Tech BD all fresh + live;
#     Tech Bongo has no website RSS (YouTube-only creator) so its
#     official YouTube channel RSS is used instead (channel
#     UCEzjxFqzJ5k-M7iIL04HS0A, verified from youtube.com/@techbongo).
#   Failed / NOT added in this pass (do not re-add without re-testing):
#   Nutshell Today - Next.js site, /feed returns HTML homepage, /rss,
#     /rss.xml, /api/rss all 404 -> NO RSS at all (Facebook-only)
#   Cablgram       - cablgram.com/feed, /rss, /rss.xml all 404 -> no RSS
#   BVNews24       - /feed returns HTML, /rss.xml 404 -> no RSS
#   Banglanews24   - 403 / connection closed (same as 9 Dec)
#   Sozoo Today    - SPA site, /feed returns HTML shell, 0 entries
#   Bengaliverse   - /feed, /rss 404 -> no RSS found
#   The Front Page - feed EXISTS (15 entries) but STALE: newest item
#     13 Apr 2026, rest 2025 -> rejected, would inject old news
#   Yet Fresh      - feed exists (10 entries) but STALE: all Mar 2025
#   Infogram, The Headlines, Bongo Wiki, Noiseless Today, The Click,
#     NexFront     - 404 / connection closed / timeout, no usable RSS
#   Publician      - publician.com is a domain-for-sale page, not the
#     Facebook page; no RSS
#   Barta24, Dhaka Post, Desh Rupantor, Bangla Telegraph, Bangla Take,
#     TechBongo24, TechWorld BD - 403 / 404 / connection closed
#   Facebook itself has no public RSS for pages, so a Facebook page
#     can only be covered via its website RSS or its YouTube RSS.
#   10 Dec 2026, second expansion pass (17 more BD feeds added,
#     33 BD total, 50 feeds overall): Amar Desh, BD24Live, MTnews24,
#     Zoom Bangla, NewsBangla24, Agamir Somoy, Somoyer Konthosor,
#     Daily Bangladesh, Sangbad, Sobdik, Desher Sangbad, HBnews24,
#     Bangla News Express, Daily Eaibangla — all fresh 10 Dec 2026
#     (Bangla News Express newest 7 Dec, within 7 days) — plus
#     Somoy TV, Jamuna TV and Ekattor TV via official YouTube RSS
#     (their websites are 403 / connection-closed from this VM;
#     channel IDs verified via search: UCxHoBXkY88Tb8z1Ssj6CWsQ,
#     UCN6sm8iHiPd0cnoUardDAnw, UCtqvtAVmad5zywaziN6CbfA).
#   Failed / NOT added in this pass (do not re-add without re-testing):
#   Kalbela, Shomoyer Alo, Vorer Pata, Dhaka Mail, Boishakhi News
#     -> HTTP 403 / connection closed (Cloudflare-style blocking)
#   Alokito Bangladesh, Amar Sangbad, Manobkantha, Desh News,
#     DhakaTimes24, AwaazBD, Bonik Barta, The Report 24, 52BanglaTV,
#     Asia Post -> HTTP 200 but 0 entries
#   Bhorer Kagoj, Rupali Bangladesh, Dainik Shiksha, Protidiner
#     Bangladesh, Daily Sangram, Star News, The News24, Daily Nawroj
#     -> HTTP 404 on /feed, /rss, /rss.xml, /feed.xml
#   Bangladesh Journal -> connection closed on all variants
#   Sarabangla -> HTTP 525 on all variants (same as 9 Dec)
#   RTV / Channel 24 / DBC News YouTube -> channel IDs not confirmed
#     in full (truncated in search results), not added; do not guess.
BD_FEEDS = [
    ("Prothom Alo", "https://www.prothomalo.com/feed"),
    ("Prothom Alo English", "https://en.prothomalo.com/feed"),
    ("Daily Star", "https://www.thedailystar.net/rss.xml"),
    ("BBC Bangla", "https://feeds.bbci.co.uk/bengali/rss.xml"),
    ("NTV", "https://www.ntvbd.com/rss.xml"),
    ("The Business Standard", "https://www.tbsnews.net/rss.xml"),
    ("TBS Bangla", "https://www.tbsnews.net/bangla/rss.xml"),
    ("DW Bangla", "https://rss.dw.com/rdf/rss-ben-all"),
    ("Google News BD (English)", "https://news.google.com/rss/search?q=Bangladesh&hl=en-BD&gl=BD&ceid=BD:en"),
    ("Google News BD (Bangla)", "https://news.google.com/rss/search?q=%E0%A6%AC%E0%A6%BE%E0%A6%82%E0%A6%B2%E0%A6%BE%E0%A6%A6%E0%A7%87%E0%A6%B6&hl=bn&gl=BD&ceid=BD:bn"),
    ("Channel i", "https://www.channelionline.com/rss.xml"),
    ("Daily Star Bangla", "https://bangla.thedailystar.net/rss.xml"),
    ("Hi News", "https://www.hinewsbd.com/rss.xml"),
    ("Ajker Patrika", "https://www.ajkerpatrika.com/feed"),
    ("Tech BD", "https://tech-bd.com/feed"),
    ("Tech Bongo (YouTube)", "https://www.youtube.com/feeds/videos.xml?channel_id=UCEzjxFqzJ5k-M7iIL04HS0A"),
    ("Amar Desh", "https://dailyamardesh.com/feed"),
    ("BD24Live", "https://www.bd24live.com/feed"),
    ("MTnews24", "https://www.mtnews24.com/feed"),
    ("Zoom Bangla", "https://www.zoombangla.com/feed"),
    ("NewsBangla24", "https://www.newsbangla24.com/rss.xml"),
    ("Agamir Somoy", "https://www.agamirsomoy.com/feed.xml"),
    ("Somoyer Konthosor", "https://www.somoyerkonthosor.com/feed"),
    ("Daily Bangladesh", "https://www.daily-bangladesh.com/feed"),
    ("Sangbad", "https://www.sangbad.net.bd/rss.xml"),
    ("Sobdik", "https://sobdik.com/feed"),
    ("Desher Sangbad", "https://deshersangbad.com/feed"),
    ("HBnews24", "https://hbnews24.com/feed"),
    ("Bangla News Express", "https://banglanewsexpress.com/feed"),
    ("Daily Eaibangla", "https://dailyeaibangla.com/feed"),
    ("Somoy TV (YouTube)", "https://www.youtube.com/feeds/videos.xml?channel_id=UCxHoBXkY88Tb8z1Ssj6CWsQ"),
    ("Jamuna TV (YouTube)", "https://www.youtube.com/feeds/videos.xml?channel_id=UCN6sm8iHiPd0cnoUardDAnw"),
    ("Ekattor TV (YouTube)", "https://www.youtube.com/feeds/videos.xml?channel_id=UCtqvtAVmad5zywaziN6CbfA"),
]

WORLD_FEEDS = [
    ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
    ("CNN World", "http://rss.cnn.com/rss/edition_world.rss"),
    ("The Guardian", "https://www.theguardian.com/world/rss"),
    ("New York Times", "https://rss.nytimes.com/services/xml/rss/nyt/World.xml"),
    ("Washington Post", "https://feeds.washingtonpost.com/rss/world"),
    ("Sky News", "https://feeds.skynews.com/feeds/rss/world.xml"),
    ("Deutsche Welle", "https://rss.dw.com/rdf/rss-en-all"),
    ("Anadolu Agency", "https://www.aa.com.tr/en/rss/default?cat=guncel"),
    ("Bloomberg", "https://feeds.bloomberg.com/markets/news.rss"),
    ("Fox News", "https://moxie.foxnews.com/google-publisher/world.xml"),
    ("NBC News", "https://feeds.nbcnews.com/nbcnews/public/news"),
    ("ABC News", "https://abcnews.go.com/abcnews/internationalheadlines"),
    ("The Times of India", "https://timesofindia.indiatimes.com/rssfeedstopstories.cms"),
    ("Dawn", "https://www.dawn.com/feeds/home"),
    ("Arab News", "https://www.arabnews.com/rss.xml"),
    ("Xinhua", "http://www.xinhuanet.com/english/rss/worldrss.xml"),
]

ALL_FEEDS = BD_FEEDS + WORLD_FEEDS

# ---------------------------------------------------------------- cache ----
_cache: dict[str, tuple[float, list[dict]]] = {}


def _fetch_feed(name: str, url: str) -> list[dict]:
    """Fetch one RSS feed, return a list of news items (never raises)."""
    try:
        req = urllib.request.Request(url, headers=USER_AGENT)
        with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as resp:
            data = resp.read()
        parsed = feedparser.parse(data)
    except Exception as exc:  # feed down / blocked / timeout -> skip it
        logger.warning("Feed failed, skipping %s (%s): %s", name, url, exc)
        return []

    items = []
    for entry in parsed.entries:
        link = (entry.get("link") or "").strip()
        title = (entry.get("title") or "").strip()
        if not link or not title:
            continue
        published = entry.get("published_parsed") or entry.get("updated_parsed")
        ts = calendar.timegm(published) if published else 0
        items.append(
            {"title": title, "link": link, "source": name, "ts": ts}
        )
    return items


def fetch_news(feeds: list[tuple[str, str]]) -> list[dict]:
    """Fetch feeds (10-minute cache), dedupe by link, newest first."""
    key = "|".join(url for _, url in feeds)
    now = time.time()
    if key in _cache and now - _cache[key][0] < CACHE_TTL:
        return _cache[key][1]

    seen_links: set[str] = set()
    seen_titles: set[str] = set()
    items: list[dict] = []
    for name, url in feeds:
        for item in _fetch_feed(name, url):
            link_key = item["link"].split("?")[0].rstrip("/").lower()
            title_key = item["title"].lower().strip()
            if link_key in seen_links or title_key in seen_titles:
                continue
            seen_links.add(link_key)
            seen_titles.add(title_key)
            items.append(item)

    # Newest first; items with no date (ts=0) go last, in feed order.
    items.sort(key=lambda i: i["ts"], reverse=True)
    _cache[key] = (now, items)
    return items


def fetch_bd() -> list[dict]:
    return fetch_news(BD_FEEDS)


def fetch_world() -> list[dict]:
    return fetch_news(WORLD_FEEDS)


def fetch_all() -> list[dict]:
    return fetch_news(ALL_FEEDS)


# -------------------------------------------------------------- formatting --
def _when(ts: int) -> str:
    if not ts:
        return ""
    dt = datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(DHAKA)
    return dt.strftime("%d %b, %I:%M %p")


def format_items(items: list[dict], heading: str) -> str:
    """One short Telegram message: title, source, time, link. HTML-escaped."""
    if not items:
        return (
            f"{heading}\n\n"
            "No news could be fetched right now — the sources may be down. "
            "Please try again in a few minutes."
        )
    lines = [f"<b>{html.escape(heading)}</b>", ""]
    for i, item in enumerate(items, 1):
        when = _when(item["ts"])
        when_part = f" · {when}" if when else ""
        lines.append(
            f"{i}. <b>{html.escape(item['title'])}</b>\n"
            f"   📰 {html.escape(item['source'])}{when_part}\n"
            f"   🔗 <a href=\"{html.escape(item['link'], quote=True)}\">Read more</a>"
        )
    return "\n\n".join(lines)


# --------------------------------------------------------------- handlers --
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "👋 <b>Welcome to Trending News Bot!</b>\n\n"
        "I collect the most trending news from Bangladesh and around "
        "the world — fresh from free news feeds, updated every 10 minutes.\n\n"
        "🇧🇩 <b>বাংলাদেশ ও বিশ্বের সবচেয়ে আলোচিত খবর — এক জায়গায়!</b>\n"
        "সর্বশেষ খবর পেতে নিচের কমান্ডগুলো ব্যবহার করুন।\n\n"
        "📰 /bd — Top 10 Bangladesh news\n"
        "🌍 /world — Top international news\n"
        "🔥 /trending — Top 10 Bangladesh + top 5 world news\n"
        "🕐 /latest — Latest news from all sources\n"
        "❓ /help — All commands"
    )
    await update.message.reply_text(text, parse_mode="HTML")


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "❓ <b>Commands</b>\n\n"
        "/bd — Top 10 Bangladesh news 🇧🇩\n"
        "/world — Top 5 international news 🌍\n"
        "/trending — Top 10 BD + top 5 world, newest first 🔥\n"
        "/latest — Latest 5 across all sources 🕐\n"
        "/start — Welcome message\n"
        "/help — This list\n\n"
        "News is cached for 10 minutes so feeds are not hammered."
    )
    await update.message.reply_text(text, parse_mode="HTML")


async def _reply_news(
    update: Update, items: list[dict], heading: str
) -> None:
    await update.message.reply_text(
        format_items(items, heading),
        parse_mode="HTML",
        disable_web_page_preview=True,
    )


async def bd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("🇧🇩 Fetching Bangladesh news…")
    await _reply_news(update, fetch_bd()[:10], "🇧🇩 Top Bangladesh News")


async def world(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("🌍 Fetching world news…")
    await _reply_news(update, fetch_world()[:5], "🌍 Top World News")


def trending_text() -> str:
    """Top 10 BD + top 5 world, merged and sorted newest first."""
    combined = fetch_bd()[:10] + fetch_world()[:5]
    combined.sort(key=lambda i: i["ts"], reverse=True)
    return format_items(combined, "🔥 Trending Now — Bangladesh + World")


async def trending(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("🔥 Fetching trending news…")
    await update.message.reply_text(
        trending_text(), parse_mode="HTML", disable_web_page_preview=True
    )


async def _send_digest(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Morning/evening digest job — sends the trending list to the
    owner only (DIGEST_CHAT_ID). Never posts to a channel."""
    job = context.job
    chat_id = job.data["chat_id"]
    label = job.data["label"]
    try:
        text = trending_text().replace(
            "🔥 Trending Now", f"🔥 {label} Digest — Trending Now", 1
        )
        await context.bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
        logger.info("Sent %s digest to %s", label, chat_id)
    except Exception as exc:
        logger.warning("Digest failed (%s): %s", label, exc)


def setup_digest(app: Application) -> None:
    """Schedule morning/evening digests if DIGEST_CHAT_ID is set.
    Times from DIGEST_TIMES env, e.g. "08:00,20:00" (Asia/Dhaka).
    No chat id -> no digest, commands still work."""
    chat_id = os.environ.get("DIGEST_CHAT_ID", "").strip()
    if not chat_id:
        logger.info("DIGEST_CHAT_ID not set — digest off, commands only.")
        return
    times = os.environ.get("DIGEST_TIMES", "08:00,20:00").split(",")
    labels = ["Morning", "Evening"]
    for i, t in enumerate(times):
        try:
            hour, minute = (int(x) for x in t.strip().split(":"))
        except ValueError:
            logger.warning("Bad DIGEST_TIMES entry %r, skipping", t)
            continue
        label = labels[i] if i < len(labels) else f"Digest {i + 1}"
        app.job_queue.run_daily(
            _send_digest,
            time=dtime(hour=hour, minute=minute, tzinfo=DHAKA),
            data={"chat_id": chat_id, "label": label},
            name=f"digest-{label.lower()}",
        )
        logger.info("Digest scheduled: %s at %02d:%02d Asia/Dhaka", label, hour, minute)


async def latest(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("🕐 Fetching latest news…")
    await _reply_news(update, fetch_all()[:5], "🕐 Latest News")


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit(
            "TELEGRAM_BOT_TOKEN is not set.\n"
            "Create your bot with @BotFather on Telegram, then run:\n"
            "  export TELEGRAM_BOT_TOKEN=your_token_here\n"
            "  python bot.py\n"
            "See README.md for the full steps."
        )
    # Longer timeouts: Telegram via this VM's proxy can be slow on the
    # first connect (default 5s timed out on 8 Dec 2026).
    request = HTTPXRequest(
        connect_timeout=30.0,
        read_timeout=30.0,
        write_timeout=30.0,
        pool_timeout=30.0,
    )
    app = Application.builder().token(token).request(request).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("bd", bd))
    app.add_handler(CommandHandler("world", world))
    app.add_handler(CommandHandler("trending", trending))
    app.add_handler(CommandHandler("latest", latest))
    setup_digest(app)
    logger.info("News bot started. Listening for commands…")
    app.run_polling()


if __name__ == "__main__":
    main()

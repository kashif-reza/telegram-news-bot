# 📰 Telegram Trending News Bot

A Telegram bot that collects the **most trending news from Bangladesh and the world** — from free public RSS feeds only. No paid API key needed.

**Important:** this bot does **NOT** auto-post to any channel. It only sends the news to **you** in a private chat, so you can read it, edit it, and use your own headline before posting to your news channel yourself.

## What it does

| Command | What you get |
|---|---|
| `/start` | Welcome message (English + Bangla) |
| `/bd` | Top 5 Bangladesh news — title, source, time, link |
| `/world` | Top 5 international news |
| `/trending` | Top 5 Bangladesh + top 5 world, newest first |
| `/latest` | Latest 5 across all sources, newest first |
| `/help` | List of commands |

News is cached for **10 minutes**, so repeated commands don't hammer the feeds. If a feed is down, that source is skipped — the bot never crashes and never invents news. Every item is a real headline with its real link.

## Sources (verified live, 8 Dec 2026)

**Bangladesh**
- Prothom Alo (Bangla) — prothomalo.com/feed
- Prothom Alo English — en.prothomalo.com/feed
- Daily Star — thedailystar.net/rss.xml
- BBC Bangla — feeds.bbci.co.uk/bengali/rss.xml

**International**
- BBC World — feeds.bbci.co.uk/news/world/rss.xml
- Al Jazeera — aljazeera.com/xml/rss/all.xml
- CNN World — rss.cnn.com/rss/edition_world.rss

**Dropped (tested, do not work — do not re-add without re-testing)**
- Dhaka Tribune — feed returns HTTP 403
- bdnews24 — feed returns HTTP 200 but 0 items
- Reuters — feed returns HTTP 401
- AP News — connection closed, no response

## Step-by-step setup

### 1. Create the bot in Telegram (2 minutes)
1. Open Telegram and search for **@BotFather**.
2. Send `/newbot`.
3. BotFather asks for a name — e.g. `Trending News BD`.
4. Then it asks for a username — it must end in `bot`, e.g. `trending_news_bd_bot`.
5. BotFather gives you a **token** — a long code like `1234567890:AAxxx...`. **Keep it secret.** Never share it or post it anywhere.

### 2. Set the token
```bash
cd telegram-news-bot
cp .env.example .env
# open .env and paste your token after TELEGRAM_BOT_TOKEN=
```
Or set it directly in the terminal (no file needed):
```bash
export TELEGRAM_BOT_TOKEN=your_token_here
```

### 3. Install the requirements
```bash
pip install -r requirements.txt
```
(Python 3.10+ needed. Tested with Python 3.12 and python-telegram-bot 22.8.)

### 4. Run the bot
```bash
python bot.py
```
You should see `News bot started. Listening for commands…`

### 5. Test it
1. Open Telegram, find your bot by its username, press **Start**.
2. Try `/bd`, `/world`, `/trending`, `/latest`, `/help`.
3. The bot replies with the top headlines, each with its source and a "Read more" link.

## Automatic morning/evening digest (optional)

The bot can also send you a **trending digest twice a day** — morning and evening — in addition to the commands you can ask anytime. It is sent to **you only**, never auto-posted to your channel, so you can edit the headline yourself before posting.

1. Find your Telegram chat ID: message **@userinfobot** on Telegram, it replies with your id.
2. In `.env`, set:
   ```
   DIGEST_CHAT_ID=your_chat_id_here
   DIGEST_TIMES=08:00,20:00
   ```
   Change the times if you want different ones — **confirm the times you want** (default is 8:00 AM and 8:00 PM, Asia/Dhaka).
3. Restart the bot. Leave `DIGEST_CHAT_ID` empty to turn the digest off.

## Test the feeds without a token

```bash
python test_feeds.py
```
This fetches every feed live, prints how many items each returned, and dry-runs the `/bd`, `/world`, `/trending` and `/latest` logic. No Telegram token needed, nothing is sent to Telegram.

## Run it 24/7

See **[DEPLOY.md](DEPLOY.md)** — step-by-step, for Railway (free to
start, no card). Railway runs the bot day and night, even when your
computer is off. The files `railway.json`, `Procfile` and `runtime.txt`
are already in this folder for Railway, and `render.yaml` is there as a
paid fallback (about $7/month — Render's free tier will NOT work for
this bot, it sleeps and has no free worker).

If you want to keep it on your own computer instead:
```bash
nohup python bot.py > bot.log 2>&1 &
```
But then it stops when the computer is off. The bot only needs the
token and internet — no database, no paid service.

## Files

- `bot.py` — the bot (token from `TELEGRAM_BOT_TOKEN` env var only, never hard-coded)
- `test_feeds.py` — live feed test + dry-run of the trending logic
- `requirements.txt` — python-telegram-bot, feedparser, python-dotenv
- `.env.example` — copy to `.env` and add your token (`.env` is never committed)
- `README.md` — this file

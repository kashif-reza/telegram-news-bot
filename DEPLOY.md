# Make the bot live 24 hours — Railway (free to start)

Right now the bot only works while your computer is on and the black
window is open. After this, Railway (a computer on the internet) will
run it for you, day and night, even when your computer is off.

**Do one step at a time. Tell Muse "done" after each step if you get stuck.**

> **Never put your token in GitHub, in a chat, or in any file you upload.**
> The token goes ONLY in Railway's Variables page in step 3 below.

## What you need before you start

- Your bot token — the long code BotFather gave you for @tubiramasenjubot.
  (If you lost it, open @BotFather in Telegram, send `/mybots`, pick your
  bot, then API Token, and copy it again. Do not send it to anyone.)
- Your chat ID number — only if you want the 8 AM and 8 PM digest.
  Get it from @userinfobot in Telegram: open it, press Start, send "hi",
  and it replies with your number. If you skip this, the bot still works
  with /bd, /world and /trending — only the automatic digest stays off.
- A GitHub account (you already have one: kashif-reza).
- A Railway account — free to start, no card needed (see "What it costs"
  at the bottom).

## Step 1 — Put the files on GitHub

1. Go to https://github.com/new and sign in.
2. Repository name: `telegram-news-bot`
3. Choose **Public**.
4. Click **Create repository**.
5. On the new empty repo page, click **uploading an existing file**.
6. Upload ALL of these files from your `telegram-news-bot` folder:
   `bot.py`, `requirements.txt`, `railway.json`, `Procfile`,
   `runtime.txt`, `.env.example`, `README.md`, `DEPLOY.md`,
   `render.yaml`, `test_feeds.py`, `.gitignore`
7. **Do NOT upload `.env`** — that file has your secret token in it.
   (If you do not see a `.env` file, good — just upload the files listed above.)
8. Click **Commit changes**.

Done? The repo page should now list `bot.py` and the other files.

## Step 2 — Create the Railway project

1. Go to https://railway.com and click **Start a New Project** / **Sign up**.
2. Sign up **with GitHub** (use the same GitHub account as step 1).
   Railway will show a free trial: $5 of credit for 30 days, no card.
   Accept it — that is the free start.
3. Click **New Project**, then **Deploy from GitHub repo**.
4. Pick the `telegram-news-bot` repo you just made.
5. Railway will build it by itself — it finds `requirements.txt` and
   installs what the bot needs. Wait until it says the build is done.
   (It may fail at first with "TELEGRAM_BOT_TOKEN is not set" — that is
   normal, because we have not added the token yet. That is step 3.)

## Step 3 — Add the secret token and the digest settings

1. In Railway, click your service (it is called `telegram-news-bot`).
2. Click the **Variables** tab.
3. Click **+ New Variable** and add these, one by one:

   | Name | Value |
   |---|---|
   | `TELEGRAM_BOT_TOKEN` | paste your real token from BotFather here |
   | `DIGEST_CHAT_ID` | your number from @userinfobot (skip this one if you do not want the digest yet) |
   | `DIGEST_TIMES` | `08:00,20:00` |

4. After adding the variables, click **Deploy** / **Redeploy** so the bot
   restarts with the token.

## Step 4 — Check that it is running

1. In Railway, click **Deployments**, then the newest one, then **Logs**.
2. You should see this line:
   `News bot started. Listening for commands…`
3. If you see `TELEGRAM_BOT_TOKEN is not set` instead, the token
   variable is missing or wrong — go back to step 3 and check it.
   (Make sure there is no space before or after the token.)

## Step 5 — Test it in Telegram

1. **Close the black window on your own computer** (the one where you
   ran `python bot.py`). Do not run the bot in two places at once —
   your computer and Railway would fight over the same bot.
2. Open Telegram, find **@tubiramasenjubot**, press **Start**.
3. Send `/trending`. The bot should reply with news in a few seconds.
4. Also try `/bd` and `/world`.

If it replies, you are done — the bot is now live 24 hours, and your
computer can be off.

## Step 6 — Leave it running

- You do not need to do anything else. Railway keeps the bot running.
- The 8 AM and 8 PM digest will arrive by itself, but ONLY if you added
  `DIGEST_CHAT_ID` in step 3. Without it, commands still work and the
  digest stays off.

## If you change the bot later

Change the file on GitHub (edit it there, or upload a new version),
and Railway will rebuild and restart the bot by itself. You do not
need to touch Railway again.

## What it costs (checked 9 Dec 2026, prices can change)

- **Trial:** $5 of credit for 30 days, no card. Every new account gets this.
- **Free plan after the trial:** $0 a month, $5 of usage credit every
  month, no card. Railway says a bot like this one — it sits quietly
  most of the time, only waking up when you send a command — should
  fit inside that $5. If the credit runs out, the bot stops until next
  month. There is no surprise bill on the Free plan, because no card
  is saved.
- **Sleeping:** on the Free plan, a service sleeps after 5–10 minutes
  with no traffic. This bot is always talking to Telegram (it keeps
  asking Telegram "any new messages?"), so Railway counts that as
  traffic and the bot should stay awake. If you ever find it asleep
  and missing the 8 AM digest, that is the sign the free credit is
  running low, or it is time for the paid plan.
- **Paid plan:** if you want a guarantee it never sleeps, Railway's
  paid plan needs a card. Check the price on railway.com/pricing
  before you pay anything — do not pay without asking first.

## If Railway does not work — Render (paid fallback)

Render is **not** a free fallback for this bot:

- Render's free service sleeps after 15 minutes with no visitors,
  and this bot has no website, so it would sleep and miss your digest.
- Render has **no free background worker** — a worker costs about
  $7 a month and needs a card.

Only use Render if Railway fails. The file `render.yaml` is already
in the folder for that case: push the same GitHub repo, then in
Render go to New + > Blueprint, pick the repo, and set the same
3 variables from step 3. Do not use Render's free web service for
this bot.

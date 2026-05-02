# [ENCPLUSBOT] — Enhanced Telegram Video Encoder

[![pyLint](https://github.com/Nubuki-all/Tg-encoder/actions/workflows/pyLint.yml/badge.svg?branch=main)](https://github.com/Nubuki-all/Tg-encoder/actions/workflows/pyLint.yml)
[![Deploy to Heroku](https://www.herokucdn.com/deploy/button.svg)](https://heroku.com/deploy)

> **Fork of [ENC](https://github.com/Nubuki-all/Enc)** — full AI integration (Claude), Heroku one-click deploy, MongoDB persistence, health-check endpoint, auto-clean, and more commands.

---

## ✨ What's New in This Fork

| Feature | Description |
|---------|-------------|
| 🤖 **Claude AI** | 8 new AI commands powered by Anthropic's Claude API |
| 🚀 **Heroku deploy** | One-click `app.json` + `Procfile` + mLab MongoDB addon |
| 🩺 **Health-check** | Lightweight HTTP server for Heroku uptime monitoring |
| 🧹 **Auto-clean** | Scheduled cleanup of temp/download dirs |
| 📦 **MongoDB options** | Atlas or mLab — full persistence on every platform |
| 🎛️ **AI presets** | Switchable system prompts: `default` `ffmpeg` `anime` `debug` `caption` |
| 🔒 **Role-gated AI** | Control who can call AI: `owner`, `allowed`, or `all` |

---

## 🔧 Variables

> **Local/VPS:** rename [`.env.sample`](.env.sample) → `.env` and fill in values.
> **Heroku:** set vars in the dashboard or via the `app.json` deploy form.

### Compulsory

| Variable | Description |
|----------|-------------|
| `APP_ID` | From [my.telegram.org](https://my.telegram.org) |
| `API_HASH` | From [my.telegram.org](https://my.telegram.org) |
| `BOT_TOKEN` | From [@BotFather](https://t.me/botfather) |
| `OWNER` | Space-separated Telegram user IDs of owners |

### Core Optional

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | MongoDB URI — required for persistence (queue/settings survive restarts) |
| `FFMPEG` | Full FFmpeg command with `"""{}"""` for input/output |
| `FFMPEG2` `FFMPEG3` `FFMPEG4` | Additional encode presets |
| `MUX_ARGS` | FFmpeg args for post-encode muxing step |
| `THUMBNAIL` `ICON` | Telegraph URL for default thumbnail / watermark |
| `LOG_CHANNEL` | Channel/group ID for bot logs (bot must be admin) |
| `ENCODER` | Name tag included in output captions |
| `FCHANNEL` | Channel ID to forward encoded outputs |
| `FCHANNEL_STAT` | Message ID in channel to use as live encode status |
| `TEMP_USERS` | Space-separated IDs of temporary allowed users |
| `CMD_SUFFIX` | Suffix for all commands (e.g. `_enc`) |
| `WORKERS` | Pyrogram worker threads (default `2`; set `1` to force strict queue) |
| `LOCK_ON_STARTUP` | Start bot in paused state (`True`/`False`) |
| `ALWAYS_DEPLOY_LATEST` | Pull latest upstream code on every start |
| `UPSTREAM_REPO` `UPSTREAM_BRANCH` | Custom upstream for `/update` |
| `RSS_CHAT` `RSS_DELAY` `RSS_DIRECT` | RSS feed config |
| `TELEGRAPH_API` `TELEGRAPH_AUTHOR` | Telegraph API overrides |
| `FLOOD_SLEEP_THRESHOLD` | FloodWait sleep cap in seconds |
| `ALLOW_ACTION` | Show encoding chat action (`True`/`False`, default `True`) |
| `LOGS_IN_CHANNEL` | Dump error tracebacks to `LOG_CHANNEL` (`True`/`False`) |
| `REPORT_FAILED` `REPORT_FAILED_DL` `REPORT_FAILED_ENC` | Failure reporting |

### 🤖 AI Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `AI_ENABLED` | `False` | Master switch — must be `True` to enable AI commands |
| `ANTHROPIC_API_KEY` | — | API key from [console.anthropic.com](https://console.anthropic.com/) |
| `AI_MODEL` | `claude-sonnet-4-20250514` | Anthropic model to use |
| `AI_MAX_TOKENS` | `1024` | Max tokens per AI response |
| `AI_ALLOWED_ROLES` | `owner` | Who may use AI: `owner`, `allowed`, `all` (comma-sep) |
| `AI_SYSTEM_PROMPT` | *(encoding assistant)* | Default system prompt |

### 🚀 Heroku / Infra Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `HEALTH_PORT` | `0` | HTTP health-check port (`$PORT` on Heroku, `0` = disabled) |
| `AUTO_CLEAN_INTERVAL` | `0` | Auto-clean temp dirs every N seconds (`0` = disabled) |

---

## 💬 Commands

### General

```
start         - check if bot is alive
help          - same as start
ping          - latency check
status        - server + bot stats
showthumb     - show current thumbnail
```

### Queue & Download

```
add           - add replied video to queue
leech / l     - add direct/aria2 link to queue
qbleech / ql  - add torrent/magnet via qBittorrent
select / s    - select files in a batch torrent
queue         - view encode queue (live)
batch / gb    - manage queued batches
list          - list files in a torrent
clear         - remove item(s) from queue
cancelall     - nuke queue + temp files
```

### Encoding & Filters

```
set           - set custom FFmpeg command
get           - view current FFmpeg command
reset         - reset FFmpeg to default
mset          - set/reset mux_args
mget          - view mux_args
filter        - set filename/tag filter
vfilter       - view current filter
delfilter     - delete filter
name          - add anime name filter
vname         - list name filters
delname       - delete name filter
setrename     - set custom_rename format
v             - set version tag (v2, v3…)
parse         - toggle anilist/caption parsing
groupenc      - toggle encoding in groups
```

### File Operations

```
rename / rn   - download, rename & upload
mux           - remux/encode with custom args
download / dl - download file/link locally
upload / ul   - upload file/folder/link
mediainfo / m - get media info for a file/link
forward       - forward message to FCHANNEL
```

### Anime / Info

```
anime         - get anime info from AniList
airing        - get airing schedule
```

### RSS

```
rss -s        - subscribe to RSS feed
rss -l        - list subscriptions
rss -d        - delete subscription
rss -e        - edit subscription
rss -g        - get latest entries
```

### Management

```
pause / lock  - pause/unpause encoding
permit        - add temporary user
unpermit      - remove temporary user
```

### Owner / Dev

```
restart       - restart bot
update        - pull latest & restart
nuke          - stop bot process
bash          - run shell command
eval          - evaluate Python code
peval         - eval with Pyrogram context
logs          - get bot log file
```

### 🤖 AI Commands *(requires `AI_ENABLED=True`)*

```
ai            - multi-turn chat with Claude (persistent history per user)
aiask         - single-shot question (no history saved)
aiclr         - clear your AI conversation history
aipreset      - list / view / add / delete AI system prompt presets
aiinfo        - show AI config & usage stats (owner only)
aiff          - generate FFmpeg command with AI
aiex          - explain FFmpeg command or error log with AI
aiset         - get AI-recommended encoding settings for a use-case
```

**AI command flags:**

| Command | Flag | Effect |
|---------|------|--------|
| `/ai` `/aiask` | `-p <preset>` | Switch system prompt preset |
| `/ai` `/aiask` | `-s <text>` | Custom system prompt for this session/request |
| `/aiask` | `-m <model>` | Override model for this request only |
| `/ai` | `--reset` | Clear your conversation history |
| `/aipreset add <name> <prompt>` | — | Save new preset (owner only) |
| `/aipreset del <name>` | — | Delete a custom preset (owner only) |

**Built-in presets:** `default`, `ffmpeg`, `anime`, `debug`, `caption`

All commands accept `-h` / `--help` for detailed usage.

---

## 🚀 Deployment

### Heroku (One-Click)

1. Click **Deploy to Heroku** above.
2. Fill in `APP_ID`, `API_HASH`, `BOT_TOKEN`, `OWNER`.
3. **mLab MongoDB** addon is provisioned automatically — `DATABASE_URL` is set for you.
4. For AI features: add `AI_ENABLED=True` and `ANTHROPIC_API_KEY`.
5. Add config var `HEALTH_PORT` = `$PORT` after deploy finishes.
6. Scale the `worker` dyno to 1 in the Resources tab.

> **Note:** Heroku removed free dynos. Use Eco ($5/mo) or Basic ($7/mo) dynos. Bot runs as `worker` (not `web`).

#### MongoDB on Heroku

`app.json` provisions **mLab sandbox** automatically. For production, use [MongoDB Atlas](https://www.mongodb.com/atlas):

```
DATABASE_URL=mongodb+srv://<user>:<password>@<cluster>.mongodb.net/ENC
```

**What persists with MongoDB:**
- Encode queue + batch queue
- Custom FFmpeg presets (ffmpeg1–4)
- Mux args, filter, rename filter
- RSS subscriptions
- Temp user list
- Custom rename format

**Without MongoDB** the bot falls back to local pickle files — these are lost on Heroku dyno restart/sleep.

---

### Docker

```bash
# Optional: pre-bake latest ffmpeg into image for faster builds
python3 scripts/update_docker.py

docker build . -t enc-ai
docker run --env-file .env enc-ai

# Undo pre-bake
python3 scripts/update_docker.py undo
```

---

### VPS / Local

Requirements: `python3.10+`, `ffmpeg`, `ffprobe`, `mediainfo`, `aria2c`, `qbittorrent-nox`

```bash
pip3 install -r requirements.txt
cp .env.sample .env && nano .env
bash run.sh       # start normally
bash srun.sh      # start silently
```

---

## 📄 Source

- **[Original: CompressorQueue by Danish_00](https://github.com/1Danish-00/CompressorQueue)**
- **[Upstream Fork: ENC by Nubuki-all](https://github.com/Nubuki-all/Enc)**
- This fork adds Claude AI, Heroku deploy, health-check, auto-clean, and extended commands.

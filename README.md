# EncPlusBot — TheMisfitDK Fork

A fast, clean Telegram video encoding bot built on FFmpeg and HandBrake.

**Forked from:** [Nubuki-all/Enc](https://github.com/Nubuki-all/Enc) and [Danish_00/compressorqueue](https://github.com/1Danish-00/compressorqueue)  
**Maintained by:** [TheMisfitDK](https://github.com/TheMisfitDK)

---

## What's changed in this fork

- ❌ **AI/Claude features removed** — no external API dependencies, faster startup
- 🔕 **Auto-encode on file send is OFF by default** — use `/add` to queue manually
  - Set `AUTO_ENCODE=True` in `.env` to restore old auto-queue behaviour
- 📋 **Cleaner command menu** — reorganised by category, easier to scan
- 🔗 **Updated attribution** — properly credits original authors

---

## Quick Start

### 1. Clone
```bash
git clone https://github.com/TheMisfitDK/EncPlusBot
cd EncPlusBot
```

### 2. Configure
```bash
cp env.sample .env
nano .env
```

**Required vars:**
```
APP_ID=        # from https://my.telegram.org
API_HASH=      # from https://my.telegram.org
BOT_TOKEN=     # from @BotFather
OWNER=         # your Telegram user ID
```

### 3. Run
```bash
pip install -r requirements.txt
bash run.sh
```

### Docker
```bash
docker build -t encplusbot .
docker run --env-file .env encplusbot
```

---

## Basic Usage

| Action | Command |
|--------|---------|
| Queue a replied video | Reply to video → `/add` |
| Queue a direct link | `/leech <url>` |
| Queue a torrent | `/qbleech <magnet>` |
| View queue | `/queue` |
| View FFmpeg cmd | `/get` |
| Set FFmpeg cmd | `/set <params>` |
| Reset FFmpeg | `/reset` |
| Pause bot | `/pause` |
| Bot status | `/status` |
| Help | `/start` or `/help` |

> **Files sent to the bot will not auto-encode by default.**  
> Reply to the file and use `/add` — or set `AUTO_ENCODE=True` to re-enable.

---

## Key Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `AUTO_ENCODE` | `False` | Auto-queue files sent to bot/group |
| `FFMPEG` | x265/AAC | Default encode command |
| `DATABASE_URL` | None | MongoDB URI (recommended) |
| `LOG_CHANNEL` | 0 | Telegram channel for logs |
| `FCHANNEL` | 0 | Forward completed encodes here |
| `USE_ANILIST` | True | Anime metadata from Anilist |
| `WORKERS` | 2 | Parallel workers |

See `env.sample` for all options.

---

## Credits

- **Original:** [Danish_00](https://github.com/1Danish-00) — [compressorqueue](https://github.com/1Danish-00/compressorqueue)
- **Forked from:** [Nubuki-all](https://github.com/Nubuki-all) — [Enc](https://github.com/Nubuki-all/Enc)
- **This fork:** [TheMisfitDK](https://github.com/TheMisfitDK)

Licensed under GPL v3. See [License](License).

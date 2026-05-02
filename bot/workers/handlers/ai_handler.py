#  AI integration handler for ENC bot
#  Provides /ai, /aiask, /aiclr, /aipreset, /aiinfo commands
#  Powered by the Anthropic Claude API

import json

import aiohttp

from bot.config import _bot, conf
from bot.utils.log_utils import logger
from bot.utils.msg_utils import get_args, try_delete, user_is_allowed, user_is_owner

_ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
_ANTHROPIC_VERSION = "2023-06-01"

# ─── built-in presets ────────────────────────────────────────────────────────
_PRESETS = {
    "default": (
        "You are a helpful assistant for a Telegram video encoding bot. "
        "You help users with encoding questions, FFmpeg parameters, codec choices, "
        "and general video processing knowledge. Be concise and technical."
    ),
    "ffmpeg": (
        "You are an FFmpeg expert. When given a task, output the exact ffmpeg command "
        "with brief explanation of each flag. Prefer libx265/AAC/copy-subs unless asked otherwise."
    ),
    "anime": (
        "You are an anime release encoder assistant. You know about x265, opus/aac audio, "
        "subtitle muxing, AniList metadata, seasonal release conventions, and typical "
        "mini-encode settings. Be concise."
    ),
    "debug": (
        "You are a video encoding debugger. Analyse the provided ffmpeg stderr or error "
        "log and suggest the most likely fix. Output: root cause, fix command, explanation."
    ),
    "caption": (
        "You generate release captions for Telegram anime/media channels. "
        "Given a filename or metadata, return a well-formatted Telegram caption "
        "using bold/italic/code markdown."
    ),
}


def _is_ai_allowed(user_id: int) -> bool:
    """Check whether user may use AI features."""
    roles = (conf.AI_ALLOWED_ROLES or "owner").lower().split(",")
    roles = [r.strip() for r in roles]
    if "all" in roles:
        return True
    if "owner" in roles and user_is_owner(user_id):
        return True
    if "allowed" in roles and user_is_allowed(user_id):
        return True
    return False


async def _call_claude(messages: list, system: str = None) -> str:
    """Make a single call to the Anthropic messages API."""
    if not conf.ANTHROPIC_API_KEY:
        return "⚠️ `ANTHROPIC_API_KEY` not set in environment."

    headers = {
        "x-api-key": conf.ANTHROPIC_API_KEY,
        "anthropic-version": _ANTHROPIC_VERSION,
        "content-type": "application/json",
    }
    payload = {
        "model": conf.AI_MODEL,
        "max_tokens": conf.AI_MAX_TOKENS,
        "messages": messages,
    }
    if system:
        payload["system"] = system

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                _ANTHROPIC_URL, headers=headers, json=payload, timeout=aiohttp.ClientTimeout(total=60)
            ) as resp:
                data = await resp.json()
                if resp.status != 200:
                    err = data.get("error", {}).get("message", str(data))
                    _bot.ai_last_error = err
                    return f"❌ API error {resp.status}: `{err}`"
                _bot.ai_request_count += 1
                return data["content"][0]["text"]
    except aiohttp.ClientError as e:
        _bot.ai_last_error = str(e)
        return f"❌ Network error: `{e}`"
    except Exception as e:
        _bot.ai_last_error = str(e)
        await logger(Exception)
        return f"❌ Unexpected error: `{e}`"


# ─── commands ─────────────────────────────────────────────────────────────────


async def ai_ask(event, args, client):
    """
    Ask Claude AI a single question (no conversation history).

    Usage: /aiask <question>

    Flags:
        -p <preset>  Use a named preset system prompt
                     Available: default, ffmpeg, anime, debug, caption
        -s <text>    Use a custom system prompt for this request
        -m <model>   Override the AI model for this request
    """
    if not conf.AI_ENABLED:
        return await event.reply("`AI features are disabled. Set AI_ENABLED=True in env.`")
    if not _is_ai_allowed(event.sender_id):
        return await try_delete(event)

    flag, args = get_args(
        "-p",
        "-s",
        "-m",
        to_parse=args,
        get_unknown=True,
    )
    if not args:
        return await event.reply(f"`{ai_ask.__doc__}`")

    system = conf.AI_SYSTEM_PROMPT
    if flag.p:
        system = _PRESETS.get(flag.p.lower(), system)
    if flag.s:
        system = flag.s

    model_override = flag.m or conf.AI_MODEL
    original_model = conf.AI_MODEL
    conf.AI_MODEL = model_override

    e = await event.reply("🤖 `Thinking…`")
    reply = await _call_claude([{"role": "user", "content": args}], system)
    conf.AI_MODEL = original_model

    # split long replies
    if len(reply) > 4000:
        for chunk in _split_text(reply, 4000):
            await e.reply(chunk)
        await e.delete()
    else:
        await e.edit(f"🤖 **Claude says:**\n\n{reply}")


async def ai_chat(event, args, client):
    """
    Chat with Claude AI – keeps per-user conversation history.

    Usage: /ai <message>

    Flags:
        -p <preset>  Switch system prompt preset
        -s <system>  Set a custom system prompt (persists for this session)
        --reset      Clear conversation history

    Notes:
        • History is per-user and stored in memory (cleared on bot restart).
        • /aiclr also clears history.
        • Use /aiinfo to see usage stats.
    """
    if not conf.AI_ENABLED:
        return await event.reply("`AI features are disabled. Set AI_ENABLED=True in env.`")
    if not _is_ai_allowed(event.sender_id):
        return await try_delete(event)

    flag, args = get_args(
        "-p",
        "-s",
        ["--reset", "store_true"],
        to_parse=args,
        get_unknown=True,
    )

    uid = event.sender_id
    hist = _bot.ai_conversation_history.setdefault(uid, {"messages": [], "system": conf.AI_SYSTEM_PROMPT})

    if flag.reset:
        _bot.ai_conversation_history.pop(uid, None)
        return await event.reply("`🧹 Conversation history cleared.`")

    if flag.p:
        hist["system"] = _PRESETS.get(flag.p.lower(), hist["system"])
        await event.reply(f"`✅ Switched to preset: {flag.p}`")
        if not args:
            return
    if flag.s:
        hist["system"] = flag.s
        await event.reply("`✅ Custom system prompt set.`")
        if not args:
            return

    if not args:
        return await event.reply(f"`{ai_chat.__doc__}`")

    hist["messages"].append({"role": "user", "content": args})
    # keep last 20 turns to avoid token overflow
    if len(hist["messages"]) > 40:
        hist["messages"] = hist["messages"][-40:]

    e = await event.reply("🤖 `Thinking…`")
    reply = await _call_claude(hist["messages"], hist["system"])

    hist["messages"].append({"role": "assistant", "content": reply})

    if len(reply) > 4000:
        await e.delete()
        for chunk in _split_text(reply, 4000):
            await event.reply(chunk)
    else:
        await e.edit(f"🤖 **Claude:**\n\n{reply}")


async def ai_clear(event, args, client):
    """Clear your AI conversation history. Usage: /aiclr"""
    uid = event.sender_id
    if not _is_ai_allowed(uid):
        return await try_delete(event)
    _bot.ai_conversation_history.pop(uid, None)
    await event.reply("`🧹 Your AI conversation history has been cleared.`")


async def ai_preset(event, args, client):
    """
    Manage AI system prompt presets.

    Usage:
        /aipreset           — list available presets
        /aipreset <name>    — show prompt for preset
        /aipreset add <name> <prompt>  — add/overwrite custom preset (owner only)
        /aipreset del <name>           — delete a custom preset (owner only)
    """
    if not _is_ai_allowed(event.sender_id):
        return await try_delete(event)

    if not args:
        names = ", ".join(f"`{k}`" for k in _PRESETS)
        return await event.reply(f"**Available presets:**\n{names}")

    parts = args.split(maxsplit=2)
    cmd = parts[0].lower()

    if cmd == "add":
        if not user_is_owner(event.sender_id):
            return await event.reply("`Only owners can add presets.`")
        if len(parts) < 3:
            return await event.reply("`Usage: /aipreset add <name> <prompt>`")
        _PRESETS[parts[1].lower()] = parts[2]
        return await event.reply(f"`✅ Preset '{parts[1]}' saved.`")

    if cmd == "del":
        if not user_is_owner(event.sender_id):
            return await event.reply("`Only owners can delete presets.`")
        if len(parts) < 2:
            return await event.reply("`Usage: /aipreset del <name>`")
        name = parts[1].lower()
        if name in ("default", "ffmpeg", "anime", "debug", "caption"):
            return await event.reply("`Cannot delete built-in presets.`")
        removed = _PRESETS.pop(name, None)
        msg = f"`✅ Preset '{name}' deleted.`" if removed else f"`Preset '{name}' not found.`"
        return await event.reply(msg)

    # show preset
    name = parts[0].lower()
    prompt = _PRESETS.get(name)
    if not prompt:
        return await event.reply(f"`Preset '{name}' not found.`")
    return await event.reply(f"**Preset `{name}`:**\n\n`{prompt}`")


async def ai_info(event, args, client):
    """Show AI usage stats and current configuration. Usage: /aiinfo"""
    if not user_is_owner(event.sender_id):
        return await try_delete(event)

    uid_count = len(_bot.ai_conversation_history)
    last_err = _bot.ai_last_error or "None"
    enabled = "✅ Yes" if conf.AI_ENABLED else "❌ No"
    has_key = "✅ Set" if conf.ANTHROPIC_API_KEY else "❌ Missing"

    await event.reply(
        f"**🤖 AI Integration Info**\n\n"
        f"**Enabled:** {enabled}\n"
        f"**API Key:** {has_key}\n"
        f"**Model:** `{conf.AI_MODEL}`\n"
        f"**Max Tokens:** `{conf.AI_MAX_TOKENS}`\n"
        f"**Allowed Roles:** `{conf.AI_ALLOWED_ROLES}`\n\n"
        f"**Total API Calls:** `{_bot.ai_request_count}`\n"
        f"**Active Conversations:** `{uid_count}`\n"
        f"**Last Error:** `{last_err}`\n\n"
        f"**Presets:** {', '.join(f'`{k}`' for k in _PRESETS)}"
    )


async def ai_ffmpeg(event, args, client):
    """
    Ask Claude to generate or explain an FFmpeg command.

    Usage: /aiff <task description>
    Example: /aiff compress video to 720p h265 with aac audio, keep subtitles
    """
    if not conf.AI_ENABLED:
        return await event.reply("`AI features are disabled.`")
    if not _is_ai_allowed(event.sender_id):
        return await try_delete(event)
    if not args:
        return await event.reply(f"`{ai_ffmpeg.__doc__}`")

    e = await event.reply("🤖 `Generating FFmpeg command…`")
    reply = await _call_claude(
        [{"role": "user", "content": f"Generate an FFmpeg command for: {args}"}],
        _PRESETS["ffmpeg"],
    )
    await e.edit(f"🎬 **FFmpeg suggestion:**\n\n{reply}")


async def ai_explain(event, args, client):
    """
    Ask Claude to explain an FFmpeg command or encoding error.

    Usage: /aiex <ffmpeg command or error>
    """
    if not conf.AI_ENABLED:
        return await event.reply("`AI features are disabled.`")
    if not _is_ai_allowed(event.sender_id):
        return await try_delete(event)
    if not args:
        if event.is_reply:
            rep = await event.get_reply_message()
            args = rep.text or rep.caption
        if not args:
            return await event.reply(f"`{ai_explain.__doc__}`")

    e = await event.reply("🤖 `Analysing…`")
    prompt = f"Explain the following FFmpeg command or error:\n\n```\n{args}\n```"
    reply = await _call_claude(
        [{"role": "user", "content": prompt}],
        _PRESETS["debug"],
    )
    await e.edit(f"📖 **Explanation:**\n\n{reply}")


async def ai_suggest_settings(event, args, client):
    """
    Get AI-powered encoding setting recommendations.

    Usage: /aiset <description>
    Example: /aiset 4K anime, keep quality, target ~300MB/ep
    """
    if not conf.AI_ENABLED:
        return await event.reply("`AI features are disabled.`")
    if not _is_ai_allowed(event.sender_id):
        return await try_delete(event)
    if not args:
        return await event.reply(f"`{ai_suggest_settings.__doc__}`")

    e = await event.reply("🤖 `Analysing encoding requirements…`")
    prompt = (
        f"Recommend optimal encoding settings for this use case:\n\n{args}\n\n"
        "Output: recommended FFmpeg command, CRF/bitrate, codec reasoning, and estimated file size impact."
    )
    reply = await _call_claude(
        [{"role": "user", "content": prompt}],
        _PRESETS["ffmpeg"],
    )
    await e.edit(f"⚙️ **Recommended Settings:**\n\n{reply}")


# ─── helpers ──────────────────────────────────────────────────────────────────

def _split_text(text: str, limit: int) -> list:
    chunks = []
    while len(text) > limit:
        split_at = text.rfind("\n", 0, limit)
        if split_at == -1:
            split_at = limit
        chunks.append(text[:split_at])
        text = text[split_at:].lstrip("\n")
    if text:
        chunks.append(text)
    return chunks

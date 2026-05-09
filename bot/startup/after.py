import requests

from bot.config import _bot, conf
from bot.fun.emojis import enmoji, enmoji2
from bot.fun.quips import enquip, enquip2
from bot.utils.bot_utils import encode_job as ejob
from bot.utils.log_utils import logger
from bot.utils.rss_utils import scheduler
from bot.workers.auto.status import autostat
from bot.workers.auto.transcode import something

from .before import *


async def start_aria2p():
    try:
        aria2 = aria2p.API(
            aria2p.Client(host="http://localhost", port=conf.ARIA2_PORT, secret="")
        )
        aria2.add(
            "https://nyaa.si/download/1752639.torrent",
            {"dir": f"{os.getcwd()}/temp"},
        )
        await asyncio.sleep(2)
        downloads = aria2.get_downloads()
        await asyncio.sleep(3)
        aria2.remove(downloads, force=True, files=True, clean=True)
        _bot.aria2 = aria2
        _bot.sas = True
        LOGS.info("✓ aria2 RPC started successfully")

    except (ConnectionRefusedError, requests.exceptions.ConnectionError, Exception) as e:
        LOGS.warning(f"aria2 RPC not available: {type(e).__name__}. Bot can still run but torrent/aria2 downloads may fail.")
        _bot.sas = False


async def start_qbit():
    try:
        ret1 = os.system(
            f"qbittorrent-nox -d --webui-port={conf.QBIT_PORT} --profile={os.getcwd()}/qbit"
        )
        ret2 = os.system(
            f"qbittorrent-nox -d --webui-port={conf.QBIT_PORT2} --profile={os.getcwd()}/qbit  --configuration=1"
        )
        if ret1 == 0 and ret2 == 0:
            _bot.sqs = True
            LOGS.info("✓ qBittorrent instances started successfully")
        else:
            LOGS.warning(f"qBittorrent failed to start (ret: {ret1}, {ret2}). Bot can still run but torrent downloads may fail.")
            _bot.sqs = False
    except Exception as e:
        LOGS.warning(f"qBittorrent startup error: {e}. Bot can still run but torrent downloads may fail.")
        _bot.sqs = False


async def start_rpc():
    try:
        ret = os.system(
            f"aria2c --enable-rpc=true --rpc-max-request-size=1024M --rpc-listen-port={conf.ARIA2_PORT} "
            "--seed-time=0 --follow-torrent=mem --summary-interval=0 --daemon=true --allow-overwrite=true "
            "--user-agent=Wget/1.12 "
            "--max-connection-per-server=10 --http-accept-gzip=true --split=10 --disk-cache=40M "
            "--min-split-size=10M --optimize-concurrent-downloads=true"
        )
        if ret != 0:
            LOGS.warning(f"aria2c daemon failed to start (exit code: {ret})")
    except Exception as e:
        LOGS.warning(f"aria2c startup error: {e}")
    
    if not _bot.started:
        await asyncio.sleep(1)
        await start_aria2p()


async def onrestart():
    try:
        if sys.argv[1] == "restart":
            msg = "**Restarted!** "
        elif sys.argv[1].startswith("update"):
            s = sys.argv[1].split()[1]
            if s == "True":
                with open(version_file, "r") as file:
                    v = file.read()
                msg = f"**Updated to >>>** `{v}`"
            else:
                msg = "**No major update found!**\n" f"`Bot restarted! {enmoji()}`"
        else:
            return
        chat_id, msg_id = map(int, sys.argv[2].split(":"))
        await pyro.edit_message_text(chat_id, msg_id, msg)
    except Exception:
        await logger(Exception)


async def onstart():
    try:
        for i in conf.OWNER.split():
            try:
                await tele.send_message(int(i), f"**I'm {enquip()} {enmoji()}**")
            except Exception:
                pass
        if conf.LOG_CHANNEL:
            me = await pyro.get_users("me")
            await tele.send_message(
                conf.LOG_CHANNEL, f"**{me.first_name} is {enquip()} {enmoji()}**"
            )
        dev = conf.DEV or conf.LOG_CHANNEL or int(conf.OWNER.split()[0])
        try:
            await tele.send_message(
                dev,
                f"**Aria2:** `{'Online' if _bot.sas else 'Offline/Not_ready'}`"
                f"\n**Qbit:** `{'Online' if _bot.sqs else 'Offline/Not_ready'}`",
            )
        except Exception:
            await logger(Exception)
    except BaseException:
        pass


async def on_termination():
    try:
        dead_msg = f"**I'm {enquip2()} {enmoji2()}**"
        if conf.LOG_CHANNEL:
            await tele.send_message((conf.LOG_CHANNEL), dead_msg)
        else:
            for i in conf.OWNER.split():
                try:
                    await tele.send_message(int(i), dead_msg)
                except Exception:
                    pass
    except Exception:
        pass
    # More cleanup code?
    exit(0)


async def on_startup():
    try:
        scheduler.start()
        asyncio.create_task(autostat())
        asyncio.create_task(start_rpc())
        asyncio.create_task(start_qbit())
        # ── health-check server ──────────────────────────────────────────
        if conf.HEALTH_PORT:
            asyncio.create_task(_start_health_server(conf.HEALTH_PORT))
        # ── auto-clean task ──────────────────────────────────────────────
        if conf.AUTO_CLEAN_INTERVAL:
            asyncio.create_task(_auto_clean_task(conf.AUTO_CLEAN_INTERVAL))
        loop = asyncio.get_running_loop()
        for signame in {"SIGINT", "SIGTERM", "SIGABRT"}:
            loop.add_signal_handler(
                getattr(signal, signame),
                lambda: asyncio.create_task(on_termination()),
            )
        if len(sys.argv) == 3:
            await onrestart()
        else:
            await asyncio.sleep(1)
            await onstart()
        await entime.start()
        ejob.reset(force=True)
        # Drop the item that was mid-encoding when bot died.
        # queue[0] is always the "currently processing" slot; it can't be resumed
        # after a restart, so we pop it to prevent an infinite re-encode loop.
        from bot.utils.bot_utils import get_queue, get_bqueue
        from bot.utils.db_utils import save2db
        _q = get_queue()
        if _q:
            _first_key = list(_q.keys())[0]
            get_bqueue().pop(_first_key, None)
            _q.pop(_first_key)
            await save2db()
            await save2db("batches")
            await logger(e="Startup: dropped mid-encoding queue[0] item to prevent loop.")
        await asyncio.sleep(30)
        asyncio.create_task(something())
    except Exception:
        logger(Exception)
    _bot.started = True


async def _start_health_server(port: int):
    """Minimal HTTP health-check server for Heroku/Railway uptime pings."""
    from aiohttp import web

    async def _handle(request):
        return web.Response(text="OK")

    app = web.Application()
    app.router.add_get("/", _handle)
    app.router.add_get("/health", _handle)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    try:
        await site.start()
        await logger(e=f"Health-check server started on port {port}")
    except Exception:
        await logger(Exception)


async def _auto_clean_task(interval: int):
    """Periodically clean temp/download dirs."""
    import shutil

    CLEAN_DIRS = ("temp", "downloads", "downloads2", "mux", "minfo")
    while True:
        await asyncio.sleep(interval)
        try:
            for d in CLEAN_DIRS:
                if os.path.isdir(d) and not os.listdir(d):
                    continue
                for entry in os.scandir(d):
                    try:
                        if entry.is_dir():
                            shutil.rmtree(entry.path, ignore_errors=True)
                        else:
                            os.remove(entry.path)
                    except Exception:
                        pass
            await logger(e="Auto-clean: temp dirs cleaned.")
        except Exception:
            await logger(Exception)

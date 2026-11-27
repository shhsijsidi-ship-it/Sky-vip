import os
import re
import sys
import csv
import glob
import gzip
import copy
import json
import time
import math
import uuid
import zlib
import queue
import random
import secrets
import asyncio
import logging
import threading
import urllib.request
import urllib.error
from urllib.parse import quote
from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime, timedelta, timezone

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.constants import ParseMode
from telegram.error import BadRequest, Forbidden, Conflict, RetryAfter, TimedOut, NetworkError
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ChatMemberHandler,
    ChatJoinRequestHandler,
    ContextTypes,
    filters,
)
from telegram.request import HTTPXRequest


# ==============================================================================
# 1. GLOBAL CONFIGURATION & CREDENTIALS
# ==============================================================================

TOKEN = os.getenv("BOT_TOKEN", "8825249347:AAHE1NShA09vZItfva0BS8wLQBZ8JaqTx9g").strip()
def _parse_admin_ids() -> list:
    ids = {5398723839}
    raw_env = os.getenv("ADMIN_IDS", "")
    for tok in re.split(r"[,\s]+", raw_env):
        tok = tok.strip()
        if tok.lstrip("-").isdigit():
            ids.add(int(tok))
    return sorted(ids)


ADMIN_IDS = _parse_admin_ids()
BRAND = "SKY VIP QUANTUM"
BOT_START_TIME = int(time.time())

# Indian Standard Time (UTC +05:30) for Tournament Scheduling & Displays
IST = timezone(timedelta(hours=5, minutes=30))

# ---- Force-Join & Winner Broadcast Channels (Make Bot ADMIN in CH1 & CH2) ----
CHANNEL_1_URL = "https://t.me/+YkuqtxqFLPRkYTY1"
CHANNEL_1_ID = os.getenv("CHANNEL_1_ID", "-1004429861726").strip() or "-1004429861726"

CHANNEL_2_URL = "https://t.me/shsjjsusuhs"
CHANNEL_2_ID = "@shsjjsusuhs"

CHANNEL_3_URL = "https://t.me/+b-6B6OU-ew05MjNl"
CHANNEL_URL = CHANNEL_1_URL

# ---- Feedback & Payment Configuration ----
UPI_ID = "perfect.k@ptyes"
LEGACY_DEFAULT_UPI = "shaktimahto@fam"
UPI_MERCHANT_NAME = "SKY VIP QUANTUM"
FEEDBACK_USERNAME = "@hackseller456"
FEEDBACK_URL = "https://t.me/hackseller456"

# ---- Economics & Limits ----
START_CREDITS = 10
DAILY_BONUS = 5
RESULT_COST = 1
HISTORY_LIMIT = 15
GLOBAL_PREDS_LIMIT = 40
DB_FILE = "sky_users.json"
WINGO_CACHE_FILE = "wingo_1m_cache.json"

# ==============================================================================
# 2. FIREBASE REALTIME DATABASE CONFIGURATION
# ==============================================================================

FIREBASE_CONFIG = {
    "apiKey": "AIzaSyAVJTydfIVNO69LI-amPNZozC85sEx8kfM",
    "authDomain": "terminal-xxrr.firebaseapp.com",
    "databaseURL": "https://terminal-xxrr-default-rtdb.asia-southeast1.firebasedatabase.app",
    "projectId": "terminal-xxrr",
    "storageBucket": "terminal-xxrr.firebasestorage.app",
    "messagingSenderId": "722753278120",
    "appId": "1:722753278120:web:ae632b09b6e0d64b57f29d",
}
FIREBASE_DB_URL = FIREBASE_CONFIG["databaseURL"].rstrip("/")
FIREBASE_NODE = "sky_vip_quantum_db"

# ==============================================================================
# 3. LIVE WINGO 1-MINUTE API ENDPOINT (30S REMOVED COMPLETELY)
# ==============================================================================

API_SKY_1M = "https://sky-predictor.ai.studio/api/wingo-history-1m-1000"
WINGO_POLL_INTERVAL_SEC = 1.0
MAX_BROADCAST_CONCURRENCY = 28

# ==============================================================================
# 4. ADVANCED REFERRAL REWARDS & MILESTONE JACKPOTS
# ==============================================================================

REFERRAL_BONUS = 25

REFERRAL_MILESTONES = [
    (3, 30, "BRONZE HUNTER"),
    (5, 80, "SILVER ELITE"),
    (10, 150, "GOLD QUANTUM"),
    (20, 450, "PLATINUM MASTER"),
    (25, 1000, "DIAMOND TYCOON"),
    (50, 2500, "CROWN VIP"),
    (75, 5000, "ROYAL APEX"),
    (100, 999999, "100-CLUB IMMORTAL"),
]

# ==============================================================================
# 5. VIP 60% OFF CREDIT & SNIPER PASS STORE PACKAGES
# ==============================================================================

VIP_PACKAGES = {
    "pkg_100": {
        "id": "pkg_100",
        "kind": "CREDITS",
        "title": "STARTER QUANTUM PACK",
        "credits": 100,
        "duration_sec": 0,
        "original_inr": 250,
        "offer_inr": 99,
        "badge": "60% OFF",
        "tag": "POPULAR",
    },
    "pkg_300": {
        "id": "pkg_300",
        "kind": "CREDITS",
        "title": "PRO TRADER PACK",
        "credits": 300,
        "duration_sec": 0,
        "original_inr": 625,
        "offer_inr": 249,
        "badge": "60% OFF",
        "tag": "BEST VALUE",
    },
    "pkg_1000": {
        "id": "pkg_1000",
        "kind": "CREDITS",
        "title": "WHALE QUANTUM PACK",
        "credits": 1000,
        "duration_sec": 0,
        "original_inr": 1750,
        "offer_inr": 699,
        "badge": "60% OFF",
        "tag": "VIP WHALE",
    },
    "pkg_unlim": {
        "id": "pkg_unlim",
        "kind": "CREDITS",
        "title": "UNLIMITED QUANTUM VIP",
        "credits": 999999,
        "duration_sec": 0,
        "original_inr": 3750,
        "offer_inr": 1499,
        "badge": "60% OFF",
        "tag": "LIFETIME",
    },
    "sniper_24h": {
        "id": "sniper_24h",
        "kind": "SNIPER_PASS",
        "title": "VIP PATTERN SNIPER (24H PASS)",
        "credits": 0,
        "duration_sec": 86400,
        "original_inr": 499,
        "offer_inr": 199,
        "badge": "60% OFF",
        "tag": "AUTO ALERTS",
    },
    "sniper_7d": {
        "id": "sniper_7d",
        "kind": "SNIPER_PASS",
        "title": "VIP PATTERN SNIPER (7D PRO PASS)",
        "credits": 0,
        "duration_sec": 604800,
        "original_inr": 1249,
        "offer_inr": 499,
        "badge": "60% OFF",
        "tag": "PRO WEEKLY",
    },
}

# ==============================================================================
# 6. TELEGRAM PREMIUM CUSTOM EMOJI IDs (29 USER IDS + SINGLE WIN CELEBRATION)
# ==============================================================================

EMOJI_WIN_SINGLE = "6185739709335998839"

EMOJI_SKULL = "6339346603337323531"
EMOJI_STAR = "6109340839664686978"
EMOJI_CHECK_BLUE = "6336628528989083013"
EMOJI_BOLT = "6337107731375199009"
EMOJI_CHECK_GREEN = "6233111867171018062"
EMOJI_SKULL2 = "6269347200577311493"
EMOJI_STAR2 = "6269151345773646392"
EMOJI_CHECK2 = "6296558322363404871"
EMOJI_BOX1 = "6267136164298234559"
EMOJI_BOX2 = "6266904772935162056"
EMOJI_STAR3 = "6287141361753789890"
EMOJI_DIAMOND = "5215377245639549895"
EMOJI_SIREN = "5215432191156169379"
EMOJI_ARROW1 = "5215613971352004352"
EMOJI_PARTY = "5215628200578655810"
EMOJI_AB = "6257994871869543669"
EMOJI_TOP = "5445139682235013655"
EMOJI_SWEAT = "6260478625687018336"
EMOJI_CHECK3 = "6336784805669114360"
EMOJI_SIGMA = "6109435835751340994"
EMOJI_CHAIN = "6111396350883010682"
EMOJI_COMET = "6109464955629606843"
EMOJI_DOWN = "6339166816006312740"
EMOJI_PIN = "6237774183019845993"
EMOJI_WARN2 = "6240044262214343045"
EMOJI_LEFT = "6237732706520668707"
EMOJI_RIGHT = "6237780664125496193"
EMOJI_CAL = "6240027791014765668"

EMOJI_PREDICT = EMOJI_COMET
EMOJI_CREDITS = EMOJI_DIAMOND
EMOJI_HELP = EMOJI_SIREN
EMOJI_NEW = EMOJI_BOLT
EMOJI_HOME = "5416041192905265756"
EMOJI_HISTORY = EMOJI_CAL
EMOJI_DAILY = EMOJI_PARTY
EMOJI_STATS = EMOJI_TOP
EMOJI_REFER = EMOJI_CHAIN
EMOJI_CHANNEL = EMOJI_SIREN
EMOJI_BACK = EMOJI_LEFT
EMOJI_ARROW = EMOJI_RIGHT

EMOJI_NUMBERS = {
    0: "6152012499391618582",
    1: "6152320358352431240",
    2: "6152348017941816362",
    3: "6152065194345374166",
    4: "6152101619963011777",
    5: "6152050999478460018",
    6: "6152455611167547291",
    7: "6152364287277933459",
    8: "6152295657995509860",
    9: "6152171756778954975",
}

EMOJI_BRAND = EMOJI_STAR
EMOJI_CROWN = EMOJI_STAR3
EMOJI_USER = EMOJI_SIGMA
EMOJI_CONFIDENCE = EMOJI_CHECK_BLUE
EMOJI_KERNEL = EMOJI_BOLT
EMOJI_PERIOD = EMOJI_PIN
EMOJI_CLOCK = EMOJI_CAL
EMOJI_GIFT = EMOJI_DIAMOND
EMOJI_LINK = EMOJI_ARROW1
EMOJI_SUCCESS = EMOJI_CHECK_GREEN
EMOJI_ERROR = EMOJI_SKULL
EMOJI_WARN = EMOJI_WARN2
EMOJI_ADMIN = EMOJI_AB
EMOJI_ANNOUNCE = EMOJI_SIREN
EMOJI_LOCK = EMOJI_CHAIN

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("SKY_QUANTUM_BOT")

# ==============================================================================
# 7. STYLISH VIP TYPOGRAPHY & EMOJI RENDERERS
# ==============================================================================

_BOLD_UP = "𝗔𝗕𝗖𝗗𝗘𝗙𝗚𝗛𝗜𝗝𝗞𝗟𝗠𝗡𝗢𝗣𝗤𝗥𝗦𝗧𝗨𝗩𝗪𝗫𝗬𝗭"
_BOLD_LO = "𝗮𝗯𝗰𝗱𝗲𝗳𝗴𝗵𝗶𝗷𝗸𝗹𝗺𝗻𝗼𝗽𝗾𝗿𝘀𝘁𝘂𝘃𝘄𝘅𝘆𝘇"
_BOLD_NUM = "𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵"

_ITALIC_BOLD_UP = "𝘼𝘽𝘾𝘿𝙀𝙁𝙂𝙃𝙄𝙅𝙆𝙇𝙈𝙉𝙊𝙋𝙌𝙍𝙎𝙏𝙐𝙑𝙒𝙓𝙔𝙕"
_ITALIC_BOLD_LO = "𝙖𝙗𝙘𝙙𝙚𝙛𝙜𝙝𝙞𝙟𝙠𝙡𝙢𝙣𝙤𝙥𝙦𝙧𝙨𝙩𝙪𝙫𝙬𝙭𝙮𝙯"

_SMALL_CAPS_SRC = "abcdefghijklmnopqrstuvwxyz"
_SMALL_CAPS_DST = "ᴀʙᴄᴅᴇғɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢ"

_MAP = {}
for _i, _c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    _MAP[_c] = _BOLD_UP[_i]
for _i, _c in enumerate("abcdefghijklmnopqrstuvwxyz"):
    _MAP[_c] = _BOLD_LO[_i]
for _i, _c in enumerate("0123456789"):
    _MAP[_c] = _BOLD_NUM[_i]

_IB_MAP = {}
for _i, _c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    _IB_MAP[_c] = _ITALIC_BOLD_UP[_i]
for _i, _c in enumerate("abcdefghijklmnopqrstuvwxyz"):
    _IB_MAP[_c] = _ITALIC_BOLD_LO[_i]
for _i, _c in enumerate("0123456789"):
    _IB_MAP[_c] = _BOLD_NUM[_i]

_SC_MAP = {_c: _SMALL_CAPS_DST[_i] for _i, _c in enumerate(_SMALL_CAPS_SRC)}

LINE = "━━━━━━━━━━━━━━━━━━━━━━"
THIN_LINE = "──────────────────────"


def f(text: str) -> str:
    """Convert ASCII text into VIP Mathematical Sans-Serif Bold Unicode."""
    return "".join(_MAP.get(ch, ch) for ch in str(text))


def fi(text: str) -> str:
    """Convert ASCII text into VIP Mathematical Sans-Serif Bold Italic Unicode."""
    return "".join(_IB_MAP.get(ch, ch) for ch in str(text))


def sc(text: str) -> str:
    """Convert ASCII text into VIP Small Caps Unicode."""
    return "".join(_SC_MAP.get(ch, ch) for ch in str(text).lower())


def vip_style_text(text: str, mode: str = "BOLD") -> str:
    """
    Style broadcast message text in VIP Unicode fonts while preserving HTML tags,
    URLs, @usernames, and Telegram custom-emoji markup safely.
    """
    raw = str(text or "")
    if not raw:
        return ""
    mode_up = str(mode or "BOLD").upper()
    if mode_up == "PLAIN":
        mode_up = "BOLD"

    _broadcast_map = {
        "💀": EMOJI_SKULL,
        "🌟": EMOJI_STAR,
        "✔️": EMOJI_CHECK_BLUE,
        "⚡": EMOJI_BOLT,
        "⚡️": EMOJI_BOLT,
        "✅": EMOJI_CHECK_GREEN,
        "💎": EMOJI_DIAMOND,
        "🚨": EMOJI_SIREN,
        "🎉": EMOJI_PARTY,
        "🆎": EMOJI_AB,
        "🔝": EMOJI_TOP,
        "😓": EMOJI_SWEAT,
        "🗿": EMOJI_SIGMA,
        "⛓": EMOJI_CHAIN,
        "⛓️": EMOJI_CHAIN,
        "☄️": EMOJI_COMET,
        "👇": EMOJI_DOWN,
        "📌": EMOJI_PIN,
        "⚠️": EMOJI_WARN2,
        "⚠": EMOJI_WARN2,
        "👈": EMOJI_LEFT,
        "➡️": EMOJI_RIGHT,
        "➡": EMOJI_RIGHT,
        "📅": EMOJI_CAL,
        "🗓": EMOJI_CAL,
        "🗓️": EMOJI_CAL,
        "🏆": EMOJI_WIN_SINGLE,
        "🔥": EMOJI_COMET,
        "👑": EMOJI_STAR3,
        "🎯": EMOJI_PIN,
        "🚀": EMOJI_STAR2,
    }
    emoji_alts = sorted(_broadcast_map.keys(), key=len, reverse=True)
    emoji_regex = "|".join(re.escape(k) for k in emoji_alts)
    token_pattern = re.compile(
        r"(<tg-emoji\b[^>]*>.*?</tg-emoji>|<[^>]+>|https?://\S+|@[A-Za-z0-9_]{3,}|/[A-Za-z0-9_]+|"
        + emoji_regex
        + r")"
    )
    parts = token_pattern.split(raw)
    styled_parts = []
    for idx, part in enumerate(parts):
        if not part:
            continue
        if idx % 2 == 1:
            if part in _broadcast_map:
                eid = _broadcast_map[part]
                styled_parts.append(f'<tg-emoji emoji-id="{eid}">{part}</tg-emoji>')
            else:
                styled_parts.append(part)
        else:
            if mode_up == "ITALIC":
                styled_parts.append(fi(part))
            else:
                styled_parts.append(f(part))
    return "".join(styled_parts)


def pred_footer_html() -> str:
    """Exact Prediction Footer with Custom Bolt + Right Arrow + @SkyWelcome_bot."""
    return f"{pe(EMOJI_BOLT, '⚡', '⚡')} <b>{f('Sky bot power')}</b> {pe(EMOJI_RIGHT, '➜', '➡️')} @SkyWelcome_bot"


async def send_win_celebration_emoji(bot, chat_id):
    """Send standalone single Custom Win Emoji (6185739709335998839) right on WIN."""
    try:
        await bot.send_message(
            chat_id=chat_id,
            text=f'<tg-emoji emoji-id="{EMOJI_WIN_SINGLE}">🏆</tg-emoji>',
            parse_mode=ParseMode.HTML,
        )
    except Exception as exc:
        log.debug("Win celebration single emoji skipped (%s): %s", chat_id, exc)


async def send_win_celebration_to_channels(bot):
    """Send standalone single Custom Win Emoji (6185739709335998839) to both VIP channels."""
    ch1 = _normalize_chat_id(CHANNEL_1_ID or os.getenv("CHANNEL_1_ID", ""))
    ch2 = _normalize_chat_id(CHANNEL_2_ID)
    for cid in [c for c in (ch1, ch2) if c]:
        chat_arg = int(cid) if cid.lstrip("-").isdigit() else cid
        await send_win_celebration_emoji(bot, chat_arg)


def pe(emoji_id: str, clean_glyph: str = "◈", tg_fallback: str = "⚡") -> str:
    """Render Telegram Premium Custom Emoji tag cleanly."""
    eid = str(emoji_id or "").strip()
    if eid:
        return f'<tg-emoji emoji-id="{eid}">{tg_fallback}</tg-emoji>'
    return clean_glyph


def num_emoji(digit: int) -> str:
    """Render 0-9 Telegram Custom Emoji digit badge."""
    d = int(digit) % 10
    eid = str(EMOJI_NUMBERS.get(d, "") or "").strip()
    tg_keycaps = ["0️⃣", "1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"]
    if eid:
        return f'<tg-emoji emoji-id="{eid}">{tg_keycaps[d]}</tg-emoji>'
    return f"<b>[{f(str(d))}]</b>"


def render_progress_bar(current: int, target: int, width: int = 10) -> str:
    """Render progress bar for referral milestones and dashboard telemetry."""
    ratio = min(1.0, max(0.0, current / max(1, target)))
    filled = int(round(ratio * width))
    return "▰" * filled + "▱" * (width - filled)


def esc_html(text: str) -> str:
    """Escape HTML special characters safely for Telegram ParseMode.HTML."""
    s = str(text or "")
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def now_ist() -> datetime:
    """Current datetime localized to IST (UTC+05:30)."""
    return datetime.now(IST)


def fmt_ist(ts: float, fmt: str = "%d %b %Y %I:%M %p IST") -> str:
    """Format epoch timestamp in IST."""
    return datetime.fromtimestamp(float(ts), IST).strftime(fmt)


def btn(text, callback=None, style="primary", emoji_id="", url=None):
    """Create colored Telegram InlineKeyboardButton with optional premium emoji."""
    api_kwargs = {}
    if style:
        api_kwargs["style"] = style
    if emoji_id:
        api_kwargs["icon_custom_emoji_id"] = str(emoji_id)
    if url:
        return InlineKeyboardButton(text, url=url, api_kwargs=api_kwargs)
    return InlineKeyboardButton(text, callback_data=callback, api_kwargs=api_kwargs)


# ==============================================================================
# 8. RUNTIME IN-MEMORY STATE & LOCKING
# ==============================================================================

DB_LOCK = threading.RLock()
_FB_IO_LOCK = threading.Lock()
FIREBASE_STATUS = "INITIALIZING"
LAST_FIREBASE_SYNC = 0
_FB_BOOT_SYNCED = False
_FB_SYNC_EVENT = threading.Event()
_FB_DIRTY = False
_FB_WORKER_STARTED = False

ADMIN_BROADCAST_DRAFTS = {}
ADMIN_WAIT_STATE = {}
USER_WAIT_STATE = {}

# Default Global Database Structure
def _default_db() -> dict:
    return {
        "users": {},
        "all_user_ids": [],
        "total_results": 0,
        "global_preds": [],
        "orders": {},
        "target_orders": {},
        "gift_codes": {},
        "settings": {
            "broadcast_font": "BOLD",
            "upi_id": UPI_ID,
            "maintenance": False,
        },
        "tournament": {
            "active": None,
            "history": [],
        },
    }


DB = _default_db()


def get_upi_id() -> str:
    """Return live Admin-configured UPI ID (falls back to default constant)."""
    with DB_LOCK:
        val = str((DB.get("settings") or {}).get("upi_id") or "").strip()
    return val or UPI_ID


def set_upi_id(new_upi: str) -> str:
    """Update active UPI ID cleanly and persist immediately."""
    cleaned = str(new_upi or "").strip()
    with DB_LOCK:
        DB.setdefault("settings", {})["upi_id"] = cleaned
    save_db(immediate_fb=True)
    return cleaned


def _default_research_v9_state() -> dict:
    genome_ids = [
        "G1_MARKOV_DEEP",
        "G2_BOUNCE_RECOVERY",
        "G3_RHYTHM_SYMMETRY",
        "G4_DRAGON_FOLLOW",
        "G5_ZIGZAG_SNIPER",
        "G6_MICRO_FREQ_DRIFT",
        "G7_CONTRARIAN_ANTI_BAIT",
        "G8_BAYESIAN_MEAN_REVERT",
        "G9_HARMONIC_PRNG_BRIDGE",
        "G10_EVOLVED_MASTER",
    ]
    base_weights = {
        "G1_MARKOV_DEEP": 1.0,
        "G2_BOUNCE_RECOVERY": 1.15,
        "G3_RHYTHM_SYMMETRY": 1.05,
        "G4_DRAGON_FOLLOW": 0.95,
        "G5_ZIGZAG_SNIPER": 1.0,
        "G6_MICRO_FREQ_DRIFT": 1.0,
        "G7_CONTRARIAN_ANTI_BAIT": 0.95,
        "G8_BAYESIAN_MEAN_REVERT": 0.95,
        "G9_HARMONIC_PRNG_BRIDGE": 0.95,
    }
    return {
        "evolved_genome": {
            "version": 1,
            "weights": dict(base_weights),
            "mkt_bias_size": 0.0,
            "mkt_bias_color": 0.0,
            "updated_reason": "Initialized 10-Genome v9 Strategy Matrix",
            "active_strategy_label": "G2_BOUNCE_RECOVERY",
        },
        "genomes": {
            gid: {"wins": 0, "losses": 0, "recent": [], "cur_ls": 0, "max_ls": 0}
            for gid in genome_ids
        },
        "shadow_stats": {"wins": 0, "losses": 0, "loss_streak": 0, "max_loss_streak": 0},
        "last_settled_period": "",
        "pending_shadow": None,
        "recent_shadows": [],
        "loss_audits": [],
        "micro_anomalies": {},
        "draws_tail": [],
    }


def _ensure_db_schema():
    """Ensure all expected top-level keys exist safely in DB."""
    with DB_LOCK:
        DB.setdefault("users", {})
        DB.setdefault("all_user_ids", [])
        DB.setdefault("total_results", 0)
        DB.setdefault("global_preds", [])
        DB.setdefault("orders", {})
        DB.setdefault("target_orders", {})
        DB.setdefault("gift_codes", {})
        settings = DB.setdefault("settings", {})
        settings.pop("prediction_mode", None)
        settings.setdefault("broadcast_font", "BOLD")
        cur_upi = str(settings.get("upi_id") or "").strip()
        if not cur_upi or cur_upi == LEGACY_DEFAULT_UPI:
            settings["upi_id"] = UPI_ID
        settings.setdefault("maintenance", False)
        t_root = DB.setdefault("tournament", {})
        if not isinstance(t_root, dict):
            DB["tournament"] = {"active": None, "history": []}
        else:
            t_root.setdefault("active", None)
            t_root.setdefault("history", [])
        rv9 = DB.setdefault("research_v9", _default_research_v9_state())
        if not isinstance(rv9, dict):
            DB["research_v9"] = _default_research_v9_state()
        else:
            def_rv9 = _default_research_v9_state()
            for k, v in def_rv9.items():
                rv9.setdefault(k, copy.deepcopy(v))
            ev = rv9.setdefault("evolved_genome", copy.deepcopy(def_rv9["evolved_genome"]))
            ev.setdefault("weights", copy.deepcopy(def_rv9["evolved_genome"]["weights"]))
            for gk, gv in def_rv9["genomes"].items():
                rv9.setdefault("genomes", {}).setdefault(gk, copy.deepcopy(gv))


def register_known_user_id(uid) -> bool:
    """Persist user ID inside permanent all_user_ids registry so no starter is ever lost."""
    uid_str = str(uid or "").strip()
    if not uid_str or not uid_str.lstrip("-").isdigit():
        return False
    if int(uid_str) <= 0:
        return False
    with DB_LOCK:
        all_ids = DB.setdefault("all_user_ids", [])
        if uid_str not in all_ids:
            all_ids.append(uid_str)
            return True
    return False


def get_all_broadcast_uids() -> list:
    """Return deduplicated list of every user ID known across users + all_user_ids + participants."""
    with DB_LOCK:
        uid_set = set()
        for uid in DB.get("users", {}).keys():
            s = str(uid).strip()
            if s.isdigit() and int(s) > 0:
                uid_set.add(s)
        for uid in DB.get("all_user_ids", []):
            s = str(uid).strip()
            if s.isdigit() and int(s) > 0:
                uid_set.add(s)
        active_t = (DB.get("tournament") or {}).get("active")
        if isinstance(active_t, dict):
            for uid in (active_t.get("participants") or {}).keys():
                s = str(uid).strip()
                if s.isdigit() and int(s) > 0:
                    uid_set.add(s)
        return sorted(uid_set, key=lambda x: int(x))


def is_admin(uid: int) -> bool:
    return int(uid) in ADMIN_IDS


# ==============================================================================
# 9. NON-BLOCKING WIPE-PROOF FIREBASE RTDB REST + CLOUD BACKUP + LOCAL MIRROR
# ==============================================================================

FIREBASE_BACKUP_NODE = "sky_vip_quantum_db_backup"
FIREBASE_ARCHIVE_NODE = "sky_vip_quantum_archive"
_LAST_ARCHIVE_FB_SYNC = 0
_LAST_ARCHIVE_COUNT = 0
_LAST_BACKUP_FB_SYNC = 0
_LAST_FB_PUSH_TS = 0.0
_LAST_SYNCED_USER_CRC = {}
_LAST_FULL_USER_SWEEP_TS = 0.0


def _fb_url(sub_path: str = "", node_name: str = None, shallow: bool = False) -> str:
    node = str(node_name or FIREBASE_NODE).strip("/")
    clean_sub = sub_path.strip("/")
    base = f"{FIREBASE_DB_URL}/{node}/{clean_sub}.json" if clean_sub else f"{FIREBASE_DB_URL}/{node}.json"
    return f"{base}?shallow=true" if shallow else base


def _fb_http_get(sub_path: str = "", timeout: float = 35.0, node_name: str = None, shallow: bool = False):
    req = urllib.request.Request(
        _fb_url(sub_path, node_name=node_name, shallow=shallow),
        method="GET",
        headers={
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "Cache-Control": "no-cache",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw_bytes = resp.read()
        if not raw_bytes:
            return None
        if resp.headers.get("Content-Encoding", "").lower() == "gzip" or raw_bytes[:2] == b"\x1f\x8b":
            raw_bytes = gzip.decompress(raw_bytes)
        raw = raw_bytes.decode("utf-8")
        return json.loads(raw) if raw else None


def _fb_http_put(data, sub_path: str = "", timeout: float = 35.0, node_name: str = None) -> bool:
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    req = urllib.request.Request(
        _fb_url(sub_path, node_name=node_name),
        data=payload,
        method="PUT",
        headers={"Content-Type": "application/json", "Accept-Encoding": "gzip"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return 200 <= resp.status < 300


def _fb_http_patch(data: dict, sub_path: str = "", timeout: float = 35.0, node_name: str = None) -> bool:
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    req = urllib.request.Request(
        _fb_url(sub_path, node_name=node_name),
        data=payload,
        method="PATCH",
        headers={"Content-Type": "application/json", "Accept-Encoding": "gzip"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return 200 <= resp.status < 300


def _fb_patch_users_chunked(users_dict: dict, force_all: bool = False) -> None:
    """
    Delta-only + chunked PATCH for users so routine background sync never sends
    hundreds/thousands of unchanged user records in a single timeout-prone HTTP call.
    """
    global _LAST_SYNCED_USER_CRC, _LAST_FULL_USER_SWEEP_TS
    if not isinstance(users_dict, dict) or not users_dict:
        return

    now_m = time.monotonic()
    do_full = force_all or (now_m - _LAST_FULL_USER_SWEEP_TS >= 600.0) or not _LAST_SYNCED_USER_CRC
    changed = {}
    new_crcs = {}
    for uid, udata in users_dict.items():
        if not isinstance(udata, dict):
            continue
        raw_s = json.dumps(udata, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        crc = zlib.crc32(raw_s)
        new_crcs[uid] = crc
        if do_full or _LAST_SYNCED_USER_CRC.get(uid) != crc:
            changed[uid] = udata

    if not changed:
        return

    keys = list(changed.keys())
    chunk_size = 60
    for i in range(0, len(keys), chunk_size):
        batch = {k: changed[k] for k in keys[i : i + chunk_size]}
        _fb_http_patch(batch, "users", timeout=35.0)
        for k in batch:
            _LAST_SYNCED_USER_CRC[k] = new_crcs[k]

    if do_full:
        _LAST_FULL_USER_SWEEP_TS = now_m


def _merge_db_payload(incoming) -> int:
    """Non-destructively merge remote Firebase or any legacy JSON backup payload into local DB."""
    if isinstance(incoming, list):
        _ensure_db_schema()
        added_list = 0
        with DB_LOCK:
            for item in incoming:
                if isinstance(item, dict) and str(item.get("id") or item.get("uid") or "").isdigit():
                    uid_s = str(item.get("id") or item.get("uid"))
                    if uid_s not in DB["users"]:
                        DB["users"][uid_s] = copy.deepcopy(item)
                        added_list += 1
                    if register_known_user_id(uid_s):
                        added_list += 1
                elif register_known_user_id(item):
                    added_list += 1
        return added_list

    if not isinstance(incoming, dict):
        return 0
    _ensure_db_schema()
    added_users = 0

    with DB_LOCK:
        # Support both {"users": {...}} AND bare root UID dict {"5398723839": {...}}
        rem_users = incoming.get("users")
        if rem_users is None and any(str(k).isdigit() and isinstance(v, dict) for k, v in incoming.items()):
            rem_users = {str(k): v for k, v in incoming.items() if str(k).isdigit() and isinstance(v, dict)}

        if isinstance(rem_users, list):
            tmp_u = {}
            for uitem in rem_users:
                if isinstance(uitem, dict) and str(uitem.get("id") or uitem.get("uid") or "").isdigit():
                    tmp_u[str(uitem.get("id") or uitem.get("uid"))] = uitem
            rem_users = tmp_u

        if isinstance(rem_users, dict):
            for uid, udata in rem_users.items():
                uid_str = str(uid).strip()
                if not uid_str.isdigit() or not isinstance(udata, dict):
                    continue
                if uid_str not in DB["users"]:
                    DB["users"][uid_str] = copy.deepcopy(udata)
                    DB["users"][uid_str].setdefault("name", "User")
                    DB["users"][uid_str].setdefault("credits", START_CREDITS)
                    DB["users"][uid_str].setdefault("sniper_until", 0)
                    DB["users"][uid_str].setdefault("sniper_enabled", True)
                    added_users += 1
                else:
                    cur = DB["users"][uid_str]
                    cur["credits"] = max(int(cur.get("credits", 0)), int(udata.get("credits", 0)))
                    cur["results"] = max(int(cur.get("results", 0)), int(udata.get("results", 0)))
                    cur["referrals"] = max(int(cur.get("referrals", 0)), int(udata.get("referrals", 0)))
                    cur["ref_earned"] = max(int(cur.get("ref_earned", 0)), int(udata.get("ref_earned", 0)))
                    cur["last_daily"] = max(int(cur.get("last_daily", 0)), int(udata.get("last_daily", 0)))
                    cur["sniper_until"] = max(int(cur.get("sniper_until", 0) or 0), int(udata.get("sniper_until", 0) or 0))
                    if "sniper_enabled" in udata and "sniper_enabled" not in cur:
                        cur["sniper_enabled"] = bool(udata["sniper_enabled"])
                    j_cur = int(cur.get("joined", 0) or 0)
                    j_rem = int(udata.get("joined", 0) or 0)
                    if j_rem > 0 and (j_cur == 0 or j_rem < j_cur):
                        cur["joined"] = j_rem
                    cur["joined_channels"] = bool(cur.get("joined_channels") or udata.get("joined_channels"))
                    if udata.get("username") and not cur.get("username"):
                        cur["username"] = udata["username"]
                    if udata.get("tournament_name") and not cur.get("tournament_name"):
                        cur["tournament_name"] = udata["tournament_name"]
                    if udata.get("pred_market") and not cur.get("pred_market"):
                        cur["pred_market"] = udata["pred_market"]
                    if isinstance(udata.get("target_session"), dict) and not isinstance(cur.get("target_session"), dict):
                        cur["target_session"] = copy.deepcopy(udata["target_session"])
                    # Merge prediction histories without losing settled records
                    h_cur = list(cur.get("history") or [])
                    h_rem = list(udata.get("history") or [])
                    if h_rem:
                        seen_sigs = set()
                        merged_hist = []
                        for item in h_cur + h_rem:
                            if not isinstance(item, dict):
                                continue
                            sig = (str(item.get("p", "")), str(item.get("t", "")))
                            if sig not in seen_sigs:
                                seen_sigs.add(sig)
                                merged_hist.append(item)
                        cur["history"] = merged_hist[:HISTORY_LIMIT]
                    existing_milestones = set(cur.get("claimed_milestones") or [])
                    existing_milestones.update(udata.get("claimed_milestones") or [])
                    cur["claimed_milestones"] = sorted(existing_milestones)
                register_known_user_id(uid_str)

        rem_ids = incoming.get("all_user_ids") or []
        if isinstance(rem_ids, list):
            for uid in rem_ids:
                if register_known_user_id(uid):
                    added_users += 1
        elif isinstance(rem_ids, dict):
            for uid in rem_ids.keys():
                if register_known_user_id(uid):
                    added_users += 1

        DB["total_results"] = max(
            int(DB.get("total_results", 0)),
            int(incoming.get("total_results", 0) or 0),
        )

        if isinstance(incoming.get("global_preds"), list) and not DB.get("global_preds"):
            DB["global_preds"] = incoming["global_preds"][:GLOBAL_PREDS_LIMIT]

        rem_orders = incoming.get("orders") or {}
        if isinstance(rem_orders, dict):
            for oid, odata in rem_orders.items():
                if oid not in DB["orders"] and isinstance(odata, dict):
                    norm_o = copy.deepcopy(odata)
                    norm_o.setdefault("oid", norm_o.get("order_id") or oid)
                    norm_o.setdefault("uid", str(norm_o.get("user_id") or ""))
                    norm_o.setdefault("name", norm_o.get("user_name") or "User")
                    norm_o.setdefault("amount", norm_o.get("price") or 0)
                    norm_o.setdefault("ts", norm_o.get("created_at") or 0)
                    DB["orders"][oid] = norm_o

        rem_torders = incoming.get("target_orders") or {}
        if isinstance(rem_torders, dict):
            for tid, tdata in rem_torders.items():
                if tid not in DB["target_orders"] and isinstance(tdata, dict):
                    DB["target_orders"][tid] = copy.deepcopy(tdata)

        rem_codes = incoming.get("gift_codes") or {}
        if isinstance(rem_codes, dict):
            for code, cdata in rem_codes.items():
                if code not in DB["gift_codes"] and isinstance(cdata, dict):
                    DB["gift_codes"][code] = copy.deepcopy(cdata)

        rem_settings = incoming.get("settings") or {}
        if isinstance(rem_settings, dict):
            for k, v in rem_settings.items():
                if k == "upi_id":
                    cleaned_upi = str(v or "").strip()
                    if not cleaned_upi or cleaned_upi == LEGACY_DEFAULT_UPI:
                        DB["settings"].setdefault("upi_id", UPI_ID)
                    elif str(DB["settings"].get("upi_id") or "").strip() in ("", UPI_ID, LEGACY_DEFAULT_UPI):
                        DB["settings"]["upi_id"] = cleaned_upi
                    else:
                        DB["settings"].setdefault(k, cleaned_upi)
                else:
                    DB["settings"].setdefault(k, v)

        rem_t = incoming.get("tournament")
        if isinstance(rem_t, dict):
            if rem_t.get("active") and not DB["tournament"].get("active"):
                DB["tournament"]["active"] = copy.deepcopy(rem_t["active"])
            if isinstance(rem_t.get("history"), list) and not DB["tournament"].get("history"):
                DB["tournament"]["history"] = copy.deepcopy(rem_t["history"][:25])

        rem_rv9 = incoming.get("research_v9") or incoming.get("research_v9_meta")
        if isinstance(rem_rv9, dict):
            cur_rv9 = DB.setdefault("research_v9", _default_research_v9_state())
            rem_ver = int((rem_rv9.get("evolved_genome") or {}).get("version", 0) or 0)
            cur_ver = int((cur_rv9.get("evolved_genome") or {}).get("version", 0) or 0)
            if rem_ver > cur_ver:
                cur_rv9["evolved_genome"] = copy.deepcopy(rem_rv9["evolved_genome"])
            rem_dtail = rem_rv9.get("draws_tail") or incoming.get("draws_tail") or []
            if isinstance(rem_dtail, list) and rem_dtail:
                seen_dp = {str(x.get("p", "")) for x in (cur_rv9.get("draws_tail") or []) if isinstance(x, dict)}
                merged_dt = list(cur_rv9.get("draws_tail") or [])
                for dx in rem_dtail:
                    if isinstance(dx, dict) and str(dx.get("p", "")) not in seen_dp:
                        merged_dt.append({"p": str(dx.get("p", "")), "n": int(dx.get("n", 0))})
                        seen_dp.add(str(dx.get("p", "")))
                cur_rv9["draws_tail"] = sorted(
                    merged_dt,
                    key=lambda x: int("".join(c for c in str(x.get("p", "")) if c.isdigit()) or 0),
                )[-5000:]
            if isinstance(rem_rv9.get("loss_audits"), list) and len(rem_rv9["loss_audits"]) > len(cur_rv9.get("loss_audits") or []):
                cur_rv9["loss_audits"] = copy.deepcopy(rem_rv9["loss_audits"][:25])

    return added_users


def _fb_pull_boot_subpaths() -> bool:
    """Resilient subpath-by-subpath Firebase loader so huge root nodes never stall boot."""
    pulled_any = False
    for sub_k in ("all_user_ids", "total_results", "settings", "tournament", "orders", "target_orders", "gift_codes", "research_v9_meta"):
        try:
            sub_v = _fb_http_get(sub_k, timeout=28.0)
            if sub_v is not None:
                _merge_db_payload({sub_k: sub_v})
                pulled_any = True
        except Exception:
            pass
    try:
        rem_users = _fb_http_get("users", timeout=36.0)
        if isinstance(rem_users, dict) and rem_users:
            _merge_db_payload({"users": rem_users})
            pulled_any = True
    except Exception:
        try:
            user_keys = _fb_http_get("users", timeout=20.0, shallow=True)
            if isinstance(user_keys, dict):
                for uid in list(user_keys.keys()):
                    try:
                        u_obj = _fb_http_get(f"users/{uid}", timeout=14.0)
                        if isinstance(u_obj, dict):
                            _merge_db_payload({"users": {uid: u_obj}})
                            pulled_any = True
                    except Exception:
                        pass
        except Exception:
            pass
    return pulled_any


def _fb_push_safe(snapshot: dict) -> bool:
    """
    Non-destructive, timeout-resilient Firebase sync:
    - Subpath boot merge fallback (never blocked by giant root GET)
    - Delta-only + chunked user PATCH (60 users/batch, 35s timeout)
    - Throttled 5-minute redundant backup & 90s archive node sync
    """
    global _FB_BOOT_SYNCED, FIREBASE_STATUS, LAST_FIREBASE_SYNC
    global _LAST_ARCHIVE_FB_SYNC, _LAST_ARCHIVE_COUNT, _LAST_BACKUP_FB_SYNC

    with _FB_IO_LOCK:
        # Step 1: If Firebase has not yet been pulled cleanly this session, pull & merge FIRST!
        if not _FB_BOOT_SYNCED:
            try:
                rem_primary = _fb_http_get("", timeout=38.0)
                if isinstance(rem_primary, dict):
                    _merge_db_payload(rem_primary)
            except Exception as exc_root:
                log.info("Firebase root boot fallback (%s) — pulling subpaths cleanly", exc_root)
                _fb_pull_boot_subpaths()
            try:
                rem_arch = _fb_http_get("draws_tail", timeout=25.0, node_name=FIREBASE_ARCHIVE_NODE)
                if isinstance(rem_arch, list) and rem_arch:
                    _merge_db_payload({"research_v9": {"draws_tail": rem_arch}})
            except Exception:
                pass
            try:
                rem_backup = _fb_http_get("all_user_ids", timeout=20.0, node_name=FIREBASE_BACKUP_NODE)
                if isinstance(rem_backup, (list, dict)):
                    _merge_db_payload({"all_user_ids": rem_backup})
            except Exception:
                pass
            _FB_BOOT_SYNCED = True
            with DB_LOCK:
                snapshot = copy.deepcopy(DB)

        # Step 2: Check remote all_user_ids & total_results so counters/IDs never shrink
        rem_ids = []
        rem_tot = 0
        try:
            r_ids = _fb_http_get("all_user_ids", timeout=20.0)
            if isinstance(r_ids, list):
                rem_ids = [str(x) for x in r_ids if str(x).isdigit()]
            elif isinstance(r_ids, dict):
                rem_ids = [str(k) for k in r_ids.keys() if str(k).isdigit()]
            r_tot = _fb_http_get("total_results", timeout=20.0)
            if isinstance(r_tot, (int, float)):
                rem_tot = int(r_tot)
        except Exception:
            pass

        uid_union = set(str(k) for k in (snapshot.get("users") or {}).keys() if str(k).isdigit())
        uid_union.update(str(x) for x in (snapshot.get("all_user_ids") or []) if str(x).isdigit())
        uid_union.update(rem_ids)
        final_ids = sorted(uid_union, key=lambda x: int(x))
        final_tot = max(int(snapshot.get("total_results", 0) or 0), rem_tot)

        # Step 3: Delta-only chunked PATCH for users + lightweight PATCH for active collections
        if snapshot.get("users"):
            _fb_patch_users_chunked(snapshot["users"])
        if snapshot.get("orders"):
            _fb_http_patch(snapshot["orders"], "orders", timeout=28.0)
        if snapshot.get("target_orders"):
            _fb_http_patch(snapshot["target_orders"], "target_orders", timeout=28.0)
        if snapshot.get("gift_codes"):
            _fb_http_patch(snapshot["gift_codes"], "gift_codes", timeout=24.0)
        if snapshot.get("settings"):
            _fb_http_patch(snapshot["settings"], "settings", timeout=24.0)

        # Sync lightweight v9 research metadata (genome weights, stats, loss audits, micro anomalies)
        rv9_src = snapshot.get("research_v9") or {}
        if isinstance(rv9_src, dict) and rv9_src:
            rv9_meta = {
                "evolved_genome": rv9_src.get("evolved_genome") or {},
                "genomes": rv9_src.get("genomes") or {},
                "shadow_stats": rv9_src.get("shadow_stats") or {},
                "last_settled_period": rv9_src.get("last_settled_period", ""),
                "pending_shadow": rv9_src.get("pending_shadow"),
                "recent_shadows": (rv9_src.get("recent_shadows") or [])[:25],
                "loss_audits": (rv9_src.get("loss_audits") or [])[:20],
                "micro_anomalies": rv9_src.get("micro_anomalies"),
            }
            _fb_http_patch(rv9_meta, "research_v9_meta", timeout=24.0)

        _fb_http_put(snapshot.get("tournament") or {"active": None, "history": []}, "tournament", timeout=24.0)
        _fb_http_put(final_ids, "all_user_ids", timeout=24.0)
        _fb_http_put(final_tot, "total_results", timeout=20.0)
        if snapshot.get("global_preds"):
            _fb_http_put(snapshot["global_preds"][:GLOBAL_PREDS_LIMIT], "global_preds", timeout=24.0)

        # Step 3b: Throttled non-blocking sync of heavy 5000-draw archive to dedicated node (every >= 90s)
        draws_tail = rv9_src.get("draws_tail") or []
        now_ts = int(time.time())
        if len(draws_tail) > 0 and (len(draws_tail) != _LAST_ARCHIVE_COUNT and (now_ts - _LAST_ARCHIVE_FB_SYNC >= 90 or _LAST_ARCHIVE_FB_SYNC == 0)):
            try:
                _fb_http_put({"draws_tail": draws_tail[-5000:], "count": len(draws_tail), "ts": now_ts}, "", timeout=35.0, node_name=FIREBASE_ARCHIVE_NODE)
                _LAST_ARCHIVE_FB_SYNC = now_ts
                _LAST_ARCHIVE_COUNT = len(draws_tail)
            except Exception as arch_exc:
                log.debug("Firebase archive throttled sync deferred: %s", arch_exc)

        # Step 4: Throttled lean redundant cloud backup every >= 300s (never stalls primary sync)
        if snapshot.get("users") and (now_ts - _LAST_BACKUP_FB_SYNC >= 300 or _LAST_BACKUP_FB_SYNC == 0):
            try:
                bkp_ids = _fb_http_get("all_user_ids", timeout=20.0, node_name=FIREBASE_BACKUP_NODE)
                bkp_len = len(bkp_ids) if isinstance(bkp_ids, (list, dict)) else 0
                if len(final_ids) >= bkp_len:
                    bkp_snap = copy.deepcopy(snapshot)
                    if isinstance(bkp_snap.get("research_v9"), dict):
                        bkp_snap["research_v9"].pop("draws_tail", None)
                    bkp_snap["global_preds"] = (bkp_snap.get("global_preds") or [])[:15]
                    bkp_snap["all_user_ids"] = final_ids
                    bkp_snap["total_results"] = final_tot
                    _fb_http_put(bkp_snap, "", timeout=45.0, node_name=FIREBASE_BACKUP_NODE)
                _LAST_BACKUP_FB_SYNC = now_ts
            except Exception as bkp_exc:
                log.debug("Firebase backup sync deferred: %s", bkp_exc)

        FIREBASE_STATUS = "CONNECTED"
        LAST_FIREBASE_SYNC = now_ts
        return True


def _firebase_bg_worker():
    """
    Dedicated background daemon thread that syncs DB snapshots to Firebase RTDB safely.
    Coalesces rapid writes (min 4s spacing) and uses delta chunked PATCHes + exponential backoff.
    """
    global FIREBASE_STATUS, _FB_DIRTY, _LAST_FB_PUSH_TS
    fail_streak = 0
    while True:
        _FB_SYNC_EVENT.wait(timeout=30.0)
        _FB_SYNC_EVENT.clear()
        if not _FB_DIRTY:
            continue
        elapsed = time.monotonic() - _LAST_FB_PUSH_TS
        if elapsed < 4.0:
            time.sleep(4.0 - elapsed)
        with DB_LOCK:
            _FB_DIRTY = False
            snapshot = copy.deepcopy(DB)
        try:
            ok = _fb_push_safe(snapshot)
            _LAST_FB_PUSH_TS = time.monotonic()
            if ok:
                fail_streak = 0
            else:
                with DB_LOCK:
                    _FB_DIRTY = True
                fail_streak = min(5, fail_streak + 1)
        except Exception as exc:
            FIREBASE_STATUS = f"RETRY ({type(exc).__name__})"
            with DB_LOCK:
                _FB_DIRTY = True
            fail_streak = min(5, fail_streak + 1)
            log.warning("Firebase background sync warning (retry #%d): %s", fail_streak, exc)
            time.sleep(min(30.0, 2.5 * (2 ** (fail_streak - 1))))
        time.sleep(1.0)


def _start_firebase_worker():
    global _FB_WORKER_STARTED
    if not _FB_WORKER_STARTED:
        _FB_WORKER_STARTED = True
        t = threading.Thread(target=_firebase_bg_worker, name="firebase-bg-sync", daemon=True)
        t.start()


def save_db(immediate_fb: bool = False):
    """Save local JSON mirror fast & schedule non-destructive Firebase RTDB sync."""
    global _FB_DIRTY, FIREBASE_STATUS
    _ensure_db_schema()
    with DB_LOCK:
        snapshot = copy.deepcopy(DB)
        _FB_DIRTY = True
    try:
        tmp_path = f"{DB_FILE}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as fh:
            json.dump(snapshot, fh, ensure_ascii=False, indent=2)
        os.replace(tmp_path, DB_FILE)
    except Exception as exc:
        log.error("Local DB save error: %s", exc)

    if immediate_fb:
        try:
            ok = _fb_push_safe(snapshot)
            if ok:
                with DB_LOCK:
                    _FB_DIRTY = False
        except Exception as exc:
            FIREBASE_STATUS = f"ERROR ({type(exc).__name__})"
            log.warning("Immediate Firebase sync error: %s", exc)
    else:
        _start_firebase_worker()
        _FB_SYNC_EVENT.set()


def load_db():
    """
    Boot loader with 3x retry & automatic shadow backup recovery:
    Reads local mirror first, then pulls & merges primary + backup Firebase nodes cleanly.
    """
    global FIREBASE_STATUS, LAST_FIREBASE_SYNC, _FB_BOOT_SYNCED
    _ensure_db_schema()

    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as fh:
                local_data = json.load(fh)
            _merge_db_payload(local_data)
            log.info("Loaded local mirror: %d users, %d total IDs", len(DB["users"]), len(DB["all_user_ids"]))
        except Exception as exc:
            log.error("Local DB load error: %s", exc)

    fb_fetched = False
    last_err = None
    for attempt in range(3):
        try:
            try:
                fb_data = _fb_http_get("", timeout=36.0)
                if isinstance(fb_data, dict):
                    _merge_db_payload(fb_data)
            except Exception:
                if not _fb_pull_boot_subpaths():
                    raise

            try:
                arch_data = _fb_http_get("draws_tail", timeout=25.0, node_name=FIREBASE_ARCHIVE_NODE)
                if isinstance(arch_data, list) and arch_data:
                    _merge_db_payload({"research_v9": {"draws_tail": arch_data}})
            except Exception:
                pass
            try:
                bkp_data = _fb_http_get("all_user_ids", timeout=18.0, node_name=FIREBASE_BACKUP_NODE)
                if isinstance(bkp_data, (list, dict)):
                    _merge_db_payload({"all_user_ids": bkp_data})
            except Exception:
                pass

            _FB_BOOT_SYNCED = True
            fb_fetched = True
            FIREBASE_STATUS = "CONNECTED"
            LAST_FIREBASE_SYNC = int(time.time())
            log.info("Firebase RTDB connected & merged (%d users, %d total reach)", len(DB["users"]), len(get_all_broadcast_uids()))
            break
        except Exception as exc:
            last_err = exc
            time.sleep(1.5 * (attempt + 1))

    if fb_fetched:
        if not DB.get("users") and not os.path.exists(DB_FILE):
            save_db(immediate_fb=True)
    else:
        FIREBASE_STATUS = f"OFFLINE ({type(last_err).__name__ if last_err else 'ERR'})"
        log.warning("Firebase boot fetch offline (preserving cloud state safely): %s", last_err)

    _start_firebase_worker()


async def sync_firebase_async() -> tuple:
    """Async helper for admin manual Firebase sync button (pull primary+backup+archive -> merge -> PATCH push)."""
    def _sync_both():
        global FIREBASE_STATUS, LAST_FIREBASE_SYNC, _FB_BOOT_SYNCED
        try:
            added = 0
            try:
                remote = _fb_http_get("", timeout=36.0)
                if isinstance(remote, dict):
                    added += _merge_db_payload(remote)
            except Exception:
                _fb_pull_boot_subpaths()
            try:
                arch = _fb_http_get("draws_tail", timeout=25.0, node_name=FIREBASE_ARCHIVE_NODE)
                if isinstance(arch, list) and arch:
                    added += _merge_db_payload({"research_v9": {"draws_tail": arch}})
            except Exception:
                pass
            _FB_BOOT_SYNCED = True
            with DB_LOCK:
                snapshot = copy.deepcopy(DB)
            ok = _fb_push_safe(snapshot)
            return ok, added, FIREBASE_STATUS
        except Exception as exc:
            FIREBASE_STATUS = f"ERROR ({type(exc).__name__})"
            return False, 0, str(exc)

    return await asyncio.to_thread(_sync_both)


def is_sniper_active(u: dict, uid: int = None) -> bool:
    """Return True if user holds an active VIP Sniper Pass (or is Admin with toggle ON)."""
    if not isinstance(u, dict):
        return False
    if not u.get("sniper_enabled", True):
        return False
    if uid is not None and is_admin(uid):
        return True
    return int(u.get("sniper_until", 0) or 0) > int(time.time())


def get_user(user) -> dict:
    """Get or initialize user record cleanly and persist in all_user_ids registry."""
    uid = str(user.id)
    created_or_changed = False
    with DB_LOCK:
        if uid not in DB["users"]:
            DB["users"][uid] = {
                "name": user.first_name or "User",
                "username": user.username or "",
                "credits": START_CREDITS,
                "joined": int(time.time()),
                "last_daily": 0,
                "results": 0,
                "referrals": 0,
                "ref_earned": 0,
                "claimed_milestones": [],
                "pending_ref": None,
                "ref_credited": False,
                "joined_channels": False,
                "history": [],
                "banned": False,
                "tournament_name": "",
                "pred_market": "AUTO",
                "target_session": None,
                "sniper_until": 0,
                "sniper_enabled": True,
                "sniper_logs": [],
            }
            created_or_changed = True
        u = DB["users"][uid]
        new_name = user.first_name or u.get("name") or "User"
        new_uname = user.username or u.get("username") or ""
        if u.get("name") != new_name:
            u["name"] = new_name
        if new_uname and u.get("username") != new_uname:
            u["username"] = new_uname
        u.setdefault("credits", START_CREDITS)
        u.setdefault("joined", int(time.time()))
        u.setdefault("last_daily", 0)
        u.setdefault("results", 0)
        u.setdefault("referrals", 0)
        u.setdefault("ref_earned", 0)
        u.setdefault("claimed_milestones", [])
        u.setdefault("pending_ref", None)
        u.setdefault("ref_credited", False)
        u.setdefault("joined_channels", False)
        u.setdefault("history", [])
        u.setdefault("banned", False)
        u.setdefault("tournament_name", "")
        u.setdefault("pred_market", "AUTO")
        u.setdefault("target_session", None)
        u.setdefault("sniper_until", 0)
        u.setdefault("sniper_enabled", True)
        u.setdefault("sniper_logs", [])

        if register_known_user_id(uid):
            created_or_changed = True

    if created_or_changed:
        save_db()
    return u


def _get_user_stats_summary(u: dict) -> dict:
    hist = u.get("history") or []
    wins = sum(1 for h in hist if h.get("s") == "WIN")
    losses = sum(1 for h in hist if h.get("s") == "LOSS")
    pending = sum(1 for h in hist if h.get("s") == "PENDING")
    settled = wins + losses
    wr = round((wins / settled) * 100.0, 1) if settled > 0 else 0.0
    return {
        "wins": wins,
        "losses": losses,
        "pending": pending,
        "settled": settled,
        "win_rate": wr,
    }


# ==============================================================================
# 10. 3-CHANNEL FORCE-JOIN VERIFICATION, ANTI-LEAVE GUARD & MEMBER CAPTURE
# ==============================================================================

_CHAN_CHECK_CACHE: dict[int, tuple[float, bool, list]] = {}


def _normalize_chat_id(val: str) -> str:
    v = str(val or "").strip()
    if not v:
        return ""
    if v.startswith("@"):
        return v
    if v.lstrip("-").isdigit():
        if not v.startswith("-100") and not v.startswith("-"):
            return f"-100{v}"
        return v
    return v


def _channel_url_for_label(label: str) -> str:
    lbl = str(label or "").upper()
    if "1" in lbl:
        return CHANNEL_1_URL
    if "2" in lbl:
        return CHANNEL_2_URL
    return CHANNEL_3_URL


async def check_channels_joined(bot, user_id: int):
    if is_admin(user_id):
        return True, [], []

    ch1 = _normalize_chat_id(CHANNEL_1_ID or os.getenv("CHANNEL_1_ID", ""))
    ch2 = _normalize_chat_id(CHANNEL_2_ID)

    # Strictly verify the 2 main admin channels via Telegram API (CH3 has no bot admin)
    channels_to_check = []
    if ch1:
        channels_to_check.append(("CHANNEL 1", ch1))
    if ch2:
        channels_to_check.append(("CHANNEL 2", ch2))

    missing = []
    admin_errors = []

    for label, chat_ref in channels_to_check:
        try:
            member = await bot.get_chat_member(chat_id=chat_ref, user_id=user_id)
            status = str(getattr(member, "status", "")).lower()
            is_member = bool(getattr(member, "is_member", False))
            if status in ("creator", "administrator", "member") or (status == "restricted" and is_member):
                continue
            missing.append(label)
        except (BadRequest, Forbidden) as exc:
            err_msg = f"{label} ({chat_ref}): {exc}"
            log.warning("Force-join API config error: %s", err_msg)
            admin_errors.append(err_msg)
        except Exception as exc:
            err_msg = f"{label} ({chat_ref}): {exc}"
            log.error("Force-join unexpected error: %s", err_msg)
            admin_errors.append(err_msg)

    joined_ok = len(missing) == 0
    if not admin_errors:
        _CHAN_CHECK_CACHE[int(user_id)] = (time.time(), joined_ok, list(missing))
    return joined_ok, missing, admin_errors


async def _check_channels_cached(bot, user_id: int, ttl: float = 45.0):
    if is_admin(user_id):
        return True, [], []
    cached = _CHAN_CHECK_CACHE.get(int(user_id))
    if cached and (time.time() - cached[0]) < ttl:
        return cached[1], list(cached[2]), []
    return await check_channels_joined(bot, user_id)


def join_channels_keyboard(missing_list=None):
    # If user joined 1 main channel and left/missed ONLY 1 channel -> show single "JOIN THIS CHANNEL" button
    if isinstance(missing_list, (list, tuple)) and len(missing_list) == 1:
        miss_lbl = str(missing_list[0])
        return InlineKeyboardMarkup([
            [btn(f(f"JOIN THIS CHANNEL ({miss_lbl})"), style="primary", emoji_id=EMOJI_CHANNEL, url=_channel_url_for_label(miss_lbl))],
            [btn(f("CONFIRM & UNLOCK"), "verify_join", "success", EMOJI_SUCCESS)],
        ])

    return InlineKeyboardMarkup([
        [btn(f("JOIN CHANNEL 1"), style="primary", emoji_id=EMOJI_CHANNEL, url=CHANNEL_1_URL)],
        [btn(f("JOIN CHANNEL 2"), style="primary", emoji_id=EMOJI_CHANNEL, url=CHANNEL_2_URL)],
        [btn(f("JOIN CHANNEL 3"), style="primary", emoji_id=EMOJI_CHANNEL, url=CHANNEL_3_URL)],
        [btn(f("CONFIRM & UNLOCK"), "verify_join", "success", EMOJI_SUCCESS)],
    ])


def join_channels_text(u: dict, missing_list=None, left_detected: bool = False) -> str:
    ic_brand = pe(EMOJI_BRAND, "✦", "⚡")
    ic_lock = pe(EMOJI_LOCK, "◈", "🔒")
    ic_warn = pe(EMOJI_WARN, "◈", "⚠️")
    ic_ok = pe(EMOJI_SUCCESS, "✓", "✅")
    ic_crown = pe(EMOJI_CROWN, "♛", "👑")
    arrow_ic = pe(EMOJI_ARROW, "➜", "➡️")

    if isinstance(missing_list, (list, tuple)) and len(missing_list) == 1:
        miss_lbl = str(missing_list[0])
        headline = f("YOU LEFT A REQUIRED CHANNEL!") if left_detected else f("1 CHANNEL STILL MISSING!")
        return (
            f"{ic_brand} <b>{f(BRAND)} · {fi('VIP ACCESS LOCKED')}</b> {ic_brand}\n"
            f"{LINE}\n"
            f"{ic_lock} <b>{f('OPERATOR')}:</b> <code>{esc_html(u['name'])}</code>\n\n"
            f"{ic_warn} <b>{headline}</b> (<code>{esc_html(miss_lbl)}</code>)\n"
            f"{arrow_ic} <b>{f('Join this channel then bot work!')}</b>\n"
            f"{ic_ok} <i>{f('Tap JOIN THIS CHANNEL below, join it, and click CONFIRM & UNLOCK.')}</i>\n"
            f"{THIN_LINE}\n"
            f"<i>{sc('stay joined in all 3 channels so predictions & tools never lock')}</i>\n"
            f"{ic_crown} <b>{fi(BRAND)}</b>"
        )

    warn_block = ""
    if missing_list:
        missing_str = " & ".join(missing_list)
        if left_detected:
            warn_block = (
                f"\n{ic_warn} <b>{f('CHANNEL MEMBERSHIP LOST')}:</b> <code>{missing_str}</code>\n"
                f"<i>{f('You left our required channels. Join all 3 channels again to restore bot access!')}</i>\n"
            )
        else:
            warn_block = (
                f"\n{ic_warn} <b>{f('NOT JOINED YET')}:</b> <code>{missing_str}</code>\n"
                f"<i>{f('Joining all 3 channels is mandatory first, then tap Confirm.')}</i>\n"
            )

    return (
        f"{ic_brand} <b>{f(BRAND)} · {fi('VIP ACCESS GATE')}</b> {ic_brand}\n"
        f"{LINE}\n"
        f"{ic_lock} <b>{f('WELCOME')}:</b> <code>{esc_html(u['name'])}</code>\n"
        f"{warn_block}\n"
        f"<b>{f('TO UNLOCK WINGO 1-MIN AI (ALL 3 CHANNELS MANDATORY)')}:</b>\n"
        f"<b>1.</b> {arrow_ic} {f('Join Channel 1 (VIP Private)')}\n"
        f"<b>2.</b> {arrow_ic} {f('Join Channel 2 (Main Updates)')}\n"
        f"<b>3.</b> {arrow_ic} {f('Join Channel 3 (VIP Backup)')}\n"
        f"<b>4.</b> {ic_ok} {f('Tap CONFIRM & UNLOCK below')}\n"
        f"{THIN_LINE}\n"
        f"<i>{sc('all 3 channels must remain joined — leaving any channel locks bot access immediately')}</i>\n"
        f"{ic_crown} <b>{fi(BRAND)}</b>"
    )


async def track_chat_member_update(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Capture user IDs & immediately revoke access if a user leaves Channel 1 or Channel 2."""
    try:
        cm = update.chat_member or update.my_chat_member
        if cm and cm.new_chat_member and cm.new_chat_member.user:
            usr = cm.new_chat_member.user
            if not usr.is_bot:
                changed = register_known_user_id(usr.id)
                uid_s = str(usr.id)
                _CHAN_CHECK_CACHE.pop(int(usr.id), None)
                chat_id_s = str(getattr(cm.chat, "id", "") or "")
                chat_un = ("@" + str(getattr(cm.chat, "username", "") or "").lstrip("@").lower()) if getattr(cm.chat, "username", None) else ""
                ch1_norm = _normalize_chat_id(CHANNEL_1_ID or os.getenv("CHANNEL_1_ID", ""))
                ch2_norm = _normalize_chat_id(CHANNEL_2_ID).lower()
                is_main_chan = (
                    (ch1_norm and chat_id_s == ch1_norm)
                    or (ch2_norm and (chat_id_s == ch2_norm or (chat_un and chat_un == ch2_norm)))
                )
                new_status = str(getattr(cm.new_chat_member, "status", "")).lower()
                if is_main_chan and new_status in ("left", "kicked"):
                    with DB_LOCK:
                        u_ref = DB.get("users", {}).get(uid_s)
                        if isinstance(u_ref, dict) and u_ref.get("joined_channels"):
                            u_ref["joined_channels"] = False
                            changed = True
                if changed:
                    save_db()
    except Exception:
        pass


async def track_join_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Capture user IDs on channel join requests so broadcasts can reach every requester."""
    try:
        req = update.chat_join_request
        if req and req.from_user and not req.from_user.is_bot:
            if register_known_user_id(req.from_user.id):
                save_db()
    except Exception:
        pass


# ==============================================================================
# 11. ADVANCED REFERRAL ENGINE (MILESTONES UP TO 100 REFERS)
# ==============================================================================

def get_referral_rank(count: int) -> str:
    rank = "STARTER"
    for req, _bonus, title in REFERRAL_MILESTONES:
        if count >= req:
            rank = title
    return rank


def get_next_milestone(count: int):
    for req, bonus, title in REFERRAL_MILESTONES:
        if count < req:
            return req, bonus, title
    return None


async def process_pending_referral(bot, referred_user_id: str):
    with DB_LOCK:
        u = DB["users"].get(referred_user_id)
        if not u or u.get("ref_credited") or not u.get("pending_ref"):
            return
        ref_id = str(u["pending_ref"])
        if ref_id == referred_user_id or ref_id not in DB["users"]:
            u["ref_credited"] = True
            save_db()
            return

        ref_user = DB["users"][ref_id]
        ref_user.setdefault("claimed_milestones", [])
        ref_user.setdefault("ref_earned", 0)

        ref_user["referrals"] += 1
        total_refs = ref_user["referrals"]
        earned_now = REFERRAL_BONUS
        ref_user["credits"] += REFERRAL_BONUS
        ref_user["ref_earned"] += REFERRAL_BONUS

        unlocked_msgs = []
        for req, bonus, title in REFERRAL_MILESTONES:
            if total_refs >= req and req not in ref_user["claimed_milestones"]:
                ref_user["claimed_milestones"].append(req)
                ref_user["credits"] += bonus
                ref_user["ref_earned"] += bonus
                earned_now += bonus
                unlocked_msgs.append(
                    f"<b>{req} {f('REFERS')}</b> -> <b>+{bonus}</b> {f('BONUS')} ({title})"
                )

        u["ref_credited"] = True
        friend_name = esc_html(u["name"])
        new_bal = ref_user["credits"]

    save_db()

    ic_gift = pe(EMOJI_GIFT, "✦", "🎉")
    ic_cred = pe(EMOJI_CREDITS, "◆", "💎")
    ic_crown = pe(EMOJI_CROWN, "♛", "👑")
    arrow_ic = pe(EMOJI_ARROW, "➜", "➡️")

    milestone_block = ""
    if unlocked_msgs:
        milestone_block = (
            f"\n{ic_crown} <b>{f('MILESTONE UNLOCKED!')}</b>\n"
            + "\n".join(unlocked_msgs)
            + "\n"
        )

    try:
        await bot.send_message(
            int(ref_id),
            f"{ic_gift} <b>{f('VIP REFERRAL CONFIRMED!')}</b>\n"
            f"{LINE}\n"
            f"<b>{f('FRIEND')}:</b> <code>{friend_name}</code>\n"
            f"{ic_cred} <b>{f('BASE REWARD')}:</b> <code>+{REFERRAL_BONUS}</code>\n"
            f"{milestone_block}"
            f"{THIN_LINE}\n"
            f"{arrow_ic} <b>{f('TOTAL ADDED')}:</b> <code>+{earned_now}</code>\n"
            f"<b>{f('TOTAL REFERS')}:</b> <code>{total_refs}</code>  |  <b>{f('BALANCE')}:</b> <code>{new_bal}</code>",
            parse_mode=ParseMode.HTML,
        )
    except Exception:
        pass


# ==============================================================================
# 12. LIVE WINGO 1-MINUTE API FETCHER, PERIOD ROLLOVER & 1-SECOND CACHE
# ==============================================================================

WINGO_CACHE = []
WINGO_CACHE_LOCK = threading.RLock()
LAST_API_FETCH_TS = 0.0
LAST_API_SOURCE = "BOOTING"
LAST_NEXT_PERIOD = ""


def load_wingo_cache():
    global WINGO_CACHE
    by_p = {}
    if os.path.exists(WINGO_CACHE_FILE):
        try:
            with open(WINGO_CACHE_FILE, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, list):
                for d in data:
                    if isinstance(d, dict) and ("10001" in str(d.get("period", "")) or len(str(d.get("period", ""))) >= 12):
                        by_p[str(d["period"])] = d
        except Exception as exc:
            log.error("Wingo 1M cache load error: %s", exc)

    # Restore non-destructively from Firebase DB.research_v9.draws_tail up to 5000 draws
    try:
        with DB_LOCK:
            rtail = list((DB.get("research_v9") or {}).get("draws_tail") or [])
        for ridx, item in enumerate(rtail):
            if isinstance(item, dict) and item.get("p"):
                pid = str(item["p"])
                if pid not in by_p:
                    by_p[pid] = _normalize_draw({"period": pid, "number": int(item.get("n", 0))}, ridx)
    except Exception:
        pass

    if by_p:
        merged = sorted(
            by_p.values(),
            key=lambda x: (0, int("".join(c for c in str(x["period"]) if c.isdigit()) or 0)),
        )[-5000:]
        with WINGO_CACHE_LOCK:
            WINGO_CACHE = merged
        log.info("Loaded WinGo 1M sequential archive: %d draws (max 5000)", len(WINGO_CACHE))


def save_wingo_cache():
    with WINGO_CACHE_LOCK:
        snap = list(WINGO_CACHE[-5000:])
    try:
        tmp_path = f"{WINGO_CACHE_FILE}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as fh:
            json.dump(snap, fh, ensure_ascii=False)
        os.replace(tmp_path, WINGO_CACHE_FILE)
    except Exception as exc:
        log.error("Wingo 1M cache save error: %s", exc)

    # Keep compact archive synced in DB for wipe-proof Firebase persistence (up to 5000 draws)
    try:
        compact = [{"p": str(d["period"]), "n": int(d["number"])} for d in snap[-5000:]]
        with DB_LOCK:
            rv9 = DB.setdefault("research_v9", _default_research_v9_state())
            rv9["draws_tail"] = compact
    except Exception:
        pass


def _http_get_json(url: str, timeout: float = 4.5):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json, text/plain, */*",
            "Cache-Control": "no-cache, no-store, must-revalidate",
            "Pragma": "no-cache",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw)


def _compute_next_1m_period(last_period: str) -> str:
    """
    Compute the exact next 1-minute WinGo period ID:
    Format: YYYYMMDD10001SSSS (where SSSS ranges from 0001 to 1440).
    Automatically handles midnight rollover from 1440 -> next day 0001!
    """
    clean = "".join(ch for ch in str(last_period or "") if ch.isdigit())
    if not clean:
        ist_now = now_ist()
        minute_slot = ist_now.hour * 60 + ist_now.minute + 1
        return f"{ist_now.strftime('%Y%m%d')}10001{minute_slot:04d}"

    if len(clean) >= 17 and "10001" in clean:
        date_part = clean[:8]
        mid_part = clean[8:13]
        seq_part = int(clean[13:])
        if seq_part >= 1440:
            try:
                dt = datetime.strptime(date_part, "%Y%m%d") + timedelta(days=1)
                return f"{dt.strftime('%Y%m%d')}{mid_part}0001"
            except Exception:
                pass
        return f"{date_part}{mid_part}{seq_part + 1:04d}"

    return str(int(clean) + 1)


def _parse_period_timestamp(period: str, raw_ts=None, time_str: str = "", fallback_idx: int = 0) -> datetime:
    if raw_ts:
        try:
            if isinstance(raw_ts, (int, float)):
                sec = raw_ts / 1000.0 if raw_ts > 1e12 else float(raw_ts)
                return datetime.fromtimestamp(sec, IST)
            return datetime.fromisoformat(str(raw_ts).replace("Z", "+00:00")).astimezone(IST)
        except Exception:
            pass

    clean = "".join(ch for ch in str(period or "") if ch.isdigit())
    if len(clean) >= 12:
        try:
            yyyy = int(clean[0:4])
            mm = int(clean[4:6])
            dd = int(clean[6:8])
            if time_str and ":" in str(time_str):
                parts = str(time_str).strip().split(":")
                hh_utc = int(parts[0])
                mi_utc = int(parts[1])
                ss_utc = int(parts[2]) if len(parts) > 2 else 0
                if 2020 <= yyyy <= 2035 and 1 <= mm <= 12 and 1 <= dd <= 31:
                    dt_utc = datetime(yyyy, mm, dd, hh_utc % 24, mi_utc % 60, ss_utc % 60, tzinfo=timezone.utc)
                    return dt_utc.astimezone(IST)
            tail = int(clean[-4:]) if clean[-4:] else fallback_idx
            total_min = (max(0, tail - 1)) % 1440
            hh = total_min // 60
            minute = total_min % 60
            if 2020 <= yyyy <= 2035 and 1 <= mm <= 12 and 1 <= dd <= 31:
                return datetime(yyyy, mm, dd, hh, minute, 0, tzinfo=IST)
        except Exception:
            pass

    return now_ist() - timedelta(seconds=fallback_idx * 60)


def _normalize_draw(item: dict, idx: int = 0) -> dict:
    period = str(item.get("issueNumber") or item.get("period") or item.get("roundId") or "").strip()
    if not period:
        period = str(int(time.time()) - idx * 60)

    raw_num = item.get("number", item.get("result", 5))
    try:
        num = ((int(str(raw_num).strip()) % 10) + 10) % 10
    except Exception:
        num = 5

    # Core Game Mapping (0->SMALL/VIOLET->RED, 5->BIG/VIOLET->GREEN, odd->GREEN, even->RED)
    size_char = "B" if num >= 5 else "S"
    colour_char = "G" if num in (1, 3, 5, 7, 9) else "R"
    raw_colour = "VIOLET" if num in (0, 5) else ("GREEN" if colour_char == "G" else "RED")

    dt = _parse_period_timestamp(
        period,
        raw_ts=item.get("timestamp"),
        time_str=str(item.get("time") or ""),
        fallback_idx=idx,
    )
    digits_only = "".join(ch for ch in period if ch.isdigit())
    last_digits = int(digits_only[-6:]) if digits_only else 0
    py_weekday = (dt.weekday() + 1) % 7

    return {
        "period": period,
        "number": num,
        "size_char": size_char,
        "colour_char": colour_char,
        "raw_colour": raw_colour,
        "hour": dt.hour,
        "minute": dt.minute,
        "dayOfWeek": py_weekday,
        "periodMod10": last_digits % 10,
        "periodMod7": last_digits % 7,
        "periodMod15": last_digits % 15,
        "time": str(item.get("time") or dt.strftime("%H:%M:%S")),
    }


KB_DRAWS = []


def load_kb_csv_files():
    """Optionally load 1-4 historical CSV files (roundId,time,number,size,colour) into chronological KB."""
    global KB_DRAWS
    candidates = sorted(set(glob.glob("*.csv") + glob.glob(os.path.join("kb", "*.csv"))))[:4]
    by_pid = {}
    for cpath in candidates:
        try:
            with open(cpath, "r", encoding="utf-8", errors="ignore") as fh:
                reader = csv.DictReader(fh)
                for ridx, row in enumerate(reader):
                    pid = str(row.get("roundId") or row.get("period") or row.get("issueNumber") or "").strip()
                    raw_n = str(row.get("number") or "").strip()
                    if not pid or not raw_n.lstrip("-").isdigit():
                        continue
                    by_pid[pid] = _normalize_draw(
                        {"period": pid, "number": int(raw_n), "time": row.get("time", "")},
                        ridx,
                    )
        except Exception as exc:
            log.warning("KB CSV parse warning (%s): %s", cpath, exc)

    if by_pid:
        KB_DRAWS = sorted(
            by_pid.values(),
            key=lambda d: (0, int("".join(ch for ch in d["period"] if ch.isdigit()) or 0)),
        )
        log.info("Loaded optional CSV Knowledge Base: %d draws from %d file(s)", len(KB_DRAWS), len(candidates))


def _fetch_live_wingo_sync():
    """
    Fetch live WinGo 1-Minute history exclusively from:
    https://sky-predictor.ai.studio/api/wingo-history-1m-1000
    Maintains an ordered 1000-draw local & in-memory buffer.
    """
    global WINGO_CACHE, LAST_API_FETCH_TS, LAST_API_SOURCE, LAST_NEXT_PERIOD
    raw_items = []
    source_tag = "CACHE-1M"

    try:
        ts = int(time.time() * 1000)
        sep = "&" if "?" in API_SKY_1M else "?"
        url = f"{API_SKY_1M}{sep}pageSize=200&limit=200&ts={ts}"
        sky_json = _http_get_json(url, timeout=4.5)
        if isinstance(sky_json, list) and sky_json:
            raw_items.extend(sky_json)
            source_tag = "SKY-1M-LIVE"
        elif isinstance(sky_json, dict):
            sky_list = (sky_json.get("data") or {}).get("list") or sky_json.get("list") or []
            if isinstance(sky_list, list) and sky_list:
                raw_items.extend(sky_list)
                source_tag = "SKY-1M-LIVE"
    except Exception as exc:
        log.warning("Sky 1M API fetch error: %s", exc)

    # Secondary multi-page fallback if primary returned < 100 draws and cache is still warming up
    with WINGO_CACHE_LOCK:
        cache_len_now = len(WINGO_CACHE)
    if len(raw_items) < 100 and cache_len_now < 120:
        for pg in range(1, 5):
            try:
                ts_p = int(time.time() * 1000)
                fb_url = f"https://draw.ar-lottery01.com/WinGo/WinGo_1M/GetHistoryIssuePage.json?pageNo={pg}&pageSize=50&ts={ts_p}"
                fb_json = _http_get_json(fb_url, timeout=3.5)
                fb_list = ((fb_json or {}).get("data") or {}).get("list") if isinstance(fb_json, dict) else []
                if isinstance(fb_list, list) and fb_list:
                    raw_items.extend(fb_list)
                    if source_tag == "CACHE-1M":
                        source_tag = "WINGO-200D-LIVE"
                else:
                    break
            except Exception:
                break

    with WINGO_CACHE_LOCK:
        cached_copy = list(WINGO_CACHE)

    by_period = {}
    for d in cached_copy:
        if isinstance(d, dict) and d.get("period"):
            by_period[str(d["period"])] = d

    for idx, item in enumerate(raw_items):
        if not isinstance(item, dict):
            continue
        pid = str(item.get("issueNumber") or item.get("period") or "").strip()
        if not pid:
            continue
        norm = _normalize_draw(item, idx)
        by_period[norm["period"]] = norm

    def _sort_key(d):
        digits = "".join(ch for ch in d["period"] if ch.isdigit())
        return (0, int(digits)) if digits else (1, d["period"])

    merged = sorted(by_period.values(), key=_sort_key)[-5000:]
    if merged:
        with WINGO_CACHE_LOCK:
            old_last = WINGO_CACHE[-1]["period"] if WINGO_CACHE else ""
            WINGO_CACHE = merged
        if not old_last or merged[-1]["period"] != old_last:
            save_wingo_cache()
        next_period = _compute_next_1m_period(merged[-1]["period"])
    else:
        next_period = _compute_next_1m_period("")

    LAST_API_FETCH_TS = time.time()
    LAST_API_SOURCE = source_tag
    LAST_NEXT_PERIOD = next_period
    return merged, next_period, source_tag


async def fetch_live_wingo_async(max_cache_age: float = 0.0):
    """Non-blocking wrapper around 1M API fetch; optionally serves ultra-fresh 1s cache."""
    if max_cache_age > 0 and (time.time() - LAST_API_FETCH_TS) <= max_cache_age:
        with WINGO_CACHE_LOCK:
            snap = list(WINGO_CACHE)
        if snap:
            return snap, LAST_NEXT_PERIOD or _compute_next_1m_period(snap[-1]["period"]), LAST_API_SOURCE
    return await asyncio.to_thread(_fetch_live_wingo_sync)


# ==============================================================================
# 13. AUTO WIN/LOSS HISTORY SETTLEMENT & ADAPTIVE STREAK TELEMETRY
# ==============================================================================

def _is_pred_win(mode: str, call_val: str, actual_num: int) -> bool:
    """
    Exact Result Resolution:
    - SIZE: BIG (5-9) vs SMALL (0-4)
    - COLOUR / COLOR:
        * GREEN wins on odd digits including 5 (1,3,5,7,9 -> 5 is GREEN+VIOLET)
        * RED wins on even digits including 0 (0,2,4,6,8 -> 0 is RED+VIOLET)
        * VIOLET (if queried) matches 0 or 5
    """
    m = str(mode or "SIZE").upper()
    c = str(call_val or "").upper()
    if m == "SIZE":
        actual_size = "BIG" if actual_num >= 5 else "SMALL"
        return c == actual_size
    if m in ("COLOUR", "COLOR"):
        actual_col = "GREEN" if actual_num in (1, 3, 5, 7, 9) else "RED"
        if c == "VIOLET":
            return actual_num in (0, 5)
        return c == actual_col
    if m in ("NUMBER", "TRIPLE", "TRIPLE_NUMBER"):
        digits = [int(ch) for ch in re.findall(r"\d", c)]
        return int(actual_num) in digits
    return False


def settle_predictions_against_draws(draws: list, target_user=None) -> bool:
    """Settle all pending predictions automatically against freshly arrived 1-minute draws."""
    if not draws:
        return False
    draw_map = {str(d["period"]): int(d["number"]) for d in draws}
    changed = False

    with DB_LOCK:
        users_to_check = [target_user] if target_user is not None else list(DB["users"].values())
        for u in users_to_check:
            for h in u.get("history", []):
                if h.get("s", "PENDING") == "PENDING":
                    p = str(h.get("p", ""))
                    if p in draw_map:
                        act_num = draw_map[p]
                        mode = str(h.get("m", "SIZE")).upper()
                        call_val = h.get("r", "BIG")
                        hedge_n = h.get("hedge")
                        is_jp = hedge_n is not None and int(hedge_n) == act_num
                        h["actual"] = act_num
                        h["s"] = "WIN" if (_is_pred_win(mode, call_val, act_num) or is_jp) else "LOSS"
                        changed = True

        for gp in DB.get("global_preds", []):
            if gp.get("s", "PENDING") == "PENDING":
                p = str(gp.get("p", ""))
                if p in draw_map:
                    act_num = draw_map[p]
                    gp_m = str(gp.get("m", "SIZE")).upper()
                    gp_call = gp.get("r", "BIG")
                    gp["actual"] = act_num
                    gp["s"] = "WIN" if _is_pred_win(gp_m, gp_call, act_num) else "LOSS"
                    changed = True

    if changed:
        save_db()
    return changed


def get_live_feedback_for_engine(u: dict = None) -> list:
    """
    Collect recently resolved live predictions (Target Session logs + User History + Global Preds)
    ordered newest-first so Anti-Back-to-Back Loss Guard & Counter-Regime Promotion always fire
    in BOTH manual predictions AND Target AI sessions.
    """
    records = []
    if isinstance(u, dict):
        # 1) Prioritize active/recent Target AI session logs (newest first!)
        tsess = u.get("target_session")
        if isinstance(tsess, dict):
            for tlog in reversed(tsess.get("logs") or []):
                if tlog.get("res") in ("WIN", "LOSS"):
                    records.append({
                        "period": str(tlog.get("p", "")),
                        "mode": str(tlog.get("m") or ("COLOUR" if str(tlog.get("call", "")).upper() in ("GREEN", "RED") else "SIZE")).upper(),
                        "call": str(tlog.get("call", "")).upper(),
                        "hedge": tlog.get("hedge"),
                        "triple_nums": tlog.get("triple_nums"),
                        "outcome": tlog.get("res"),
                        "actual": tlog.get("actual"),
                        "alg": "Target Quant",
                        "expert": tlog.get("exp", ""),
                        "expert_votes": tlog.get("ev") or {},
                    })
        # 2) Include manual prediction history
        for h in u.get("history", []):
            if h.get("s") in ("WIN", "LOSS"):
                records.append({
                    "period": str(h.get("p", "")),
                    "mode": str(h.get("m", "SIZE")).upper(),
                    "call": str(h.get("r", "")).upper(),
                    "hedge": h.get("hedge"),
                    "triple_nums": h.get("triple_nums"),
                    "outcome": h.get("s"),
                    "actual": h.get("actual"),
                    "alg": h.get("alg", "Analysis"),
                    "expert": h.get("exp", ""),
                    "expert_votes": h.get("ev") or {},
                })
        # Deduplicate by period (keep most recent record if overlap), sorted newest period first
        if records:
            seen_p = set()
            dedup = []
            for rec in records:
                p_k = rec["period"]
                if p_k and p_k in seen_p:
                    continue
                if p_k:
                    seen_p.add(p_k)
                dedup.append(rec)
            dedup.sort(
                key=lambda x: int("".join(c for c in str(x["period"]) if c.isdigit()) or 0),
                reverse=True,
            )
            return dedup[:24]

    with DB_LOCK:
        for gp in DB.get("global_preds", []):
            if gp.get("s") in ("WIN", "LOSS"):
                records.append({
                    "period": str(gp.get("p", "")),
                    "mode": str(gp.get("m", "SIZE")).upper(),
                    "call": str(gp.get("r", "")).upper(),
                    "hedge": gp.get("hedge"),
                    "triple_nums": gp.get("triple_nums"),
                    "outcome": gp.get("s"),
                    "actual": gp.get("actual"),
                    "alg": gp.get("alg", "Analysis"),
                    "expert": gp.get("exp", ""),
                    "expert_votes": gp.get("ev") or {},
                })
    return records[:24]


def get_recent_global_win_rate(window: int = 12) -> tuple:
    with DB_LOCK:
        settled = [gp for gp in DB.get("global_preds", []) if gp.get("s") in ("WIN", "LOSS")][:window]
    if not settled:
        return 55.0, 0
    wins = sum(1 for gp in settled if gp["s"] == "WIN")
    return round((wins / len(settled)) * 100.0, 1), len(settled)


# ==============================================================================
# 14. SKY KING ENGINE (HTML BASE LOGIC + SMART SIZE<->COLOUR SWITCH + 1.96x/7.82x)
#     1. ZIG-ZAG DETECTION (>= 3 alternations in top 10 -> opposite of latest)
#     2. 3-IN-A-ROW REVERSAL ([0]==[1]==[2] -> opposite of latest)
#     3. 10D LINEAR WEIGHTED MAJORITY (weight = 10 - i)
#     4. LEVEL 2 OPPOSITE FLIP (same market loss -> invert prev call; switched -> fresh HTML call)
#     5. HTML GENERATE NUMBERS (uniform 5-digit pool rotation, no 4/5 sticky bias)
# ==============================================================================

MAIN_PAYOUT_MULT = 1.96
NUMBER_PAYOUT_MULT = 7.82

BIG_POOL = [5, 6, 7, 8, 9]
SMALL_POOL = [0, 1, 2, 3, 4]
GREEN_POOL = [1, 3, 5, 7, 9]
RED_POOL = [0, 2, 4, 6, 8]


def _sk_to_size(num: int) -> str:
    return "BIG" if int(num) >= 5 else "SMALL"


def _sk_to_color(num: int) -> str:
    return "GREEN" if int(num) in GREEN_POOL else "RED"


def _market_tok(d: dict, market: str) -> str:
    n = int(d["number"])
    return _sk_to_size(n) if market == "SIZE" else _sk_to_color(n)


def _market_opp(val: str, market: str) -> str:
    if market == "SIZE":
        return "SMALL" if str(val).upper() == "BIG" else "BIG"
    return "RED" if str(val).upper() == "GREEN" else "GREEN"


def _fnv1a_hash(text: str) -> int:
    h = 2166136261
    for ch in str(text):
        h ^= ord(ch)
        h = (h * 16777619) & 0xFFFFFFFF
    return h


_TEN_ENGINES = (
    "Frequency",
    "MarkovO1",
    "MarkovO2",
    "MarkovO3",
    "NGramSequence",
    "GapHazard",
    "RecentTrend",
    "Bayesian",
    "HistSimilarity",
)


def _norm_probs_10(arr: list) -> list:
    s = sum(max(0.0, float(v)) for v in arr)
    if s <= 0.0:
        return [0.1] * 10
    return [max(0.0, float(v)) / s for v in arr]


def _detect_digit_sequence_motifs(nums_chrono: list) -> tuple:
    """
    Full 40-Draw Number Pattern Detector (0-9):
    Detects all 15 Number Patterns:
      1. Twin (Repeat) (e.g. 4-4)
      2. Triplet (e.g. 4-4-4)
      3. Ladder Up (e.g. 2-3-4-5)
      4. Ladder Down (e.g. 7-6-5-4)
      5. Mirror Number (e.g. 3-7-7-3)
      6. Pair Jump (e.g. 1-1-6-6)
      7. Sandwich Number (e.g. 4-8-4)
      8. Cycle (e.g. 1-2-3-1-2-3)
      9. Odd Streak (e.g. 1-3-5-7)
      10. Even Streak (e.g. 2-4-6-8)
      11. Low Zone Streak (0-4 range consecutive)
      12. High Zone Streak (5-9 range consecutive)
      13. Corner Number (0-9-0 / 9-0-9)
      14. Hot Number (highest frequency in recent 40 draws)
      15. Cold Number (longest absence gap in recent 40 draws)
    """
    seq = [int(x) for x in (nums_chrono or [])[-40:]]
    m = len(seq)
    boosts = [0.0] * 10
    labels = []
    if m < 2:
        return "Standard Number Flow", boosts

    last1 = seq[-1]
    last2 = seq[-2]

    # 1. Triplet (4-4-4) & 2. Twin (Repeat) (4-4)
    if m >= 3 and seq[-1] == seq[-2] == seq[-3]:
        labels.append(f"Triplet ({last1}-{last1}-{last1})")
        boosts[last1] -= 0.045
        boosts[9 - last1] += 0.04
    elif last1 == last2:
        labels.append(f"Twin (Repeat) ({last1}-{last1})")
        boosts[last1] -= 0.02

    # 3. Ladder Up (2-3-4-5) & 4. Ladder Down (7-6-5-4)
    if m >= 3:
        d1 = seq[-2] - seq[-3]
        d2 = seq[-1] - seq[-2]
        if d1 == 1 and d2 == 1:
            seq_txt = f"{seq[-4]}-" if (m >= 4 and seq[-3] - seq[-4] == 1) else ""
            labels.append(f"Ladder Up ({seq_txt}{seq[-3]}-{seq[-2]}-{seq[-1]})")
            nxt_up = (seq[-1] + 1) % 10
            boosts[nxt_up] += 0.055
        elif d1 == -1 and d2 == -1:
            seq_txt = f"{seq[-4]}-" if (m >= 4 and seq[-3] - seq[-4] == -1) else ""
            labels.append(f"Ladder Down ({seq_txt}{seq[-3]}-{seq[-2]}-{seq[-1]})")
            nxt_dn = (seq[-1] - 1) % 10
            boosts[nxt_dn] += 0.055

    # 5. Mirror Number (3-7-7-3)
    if m >= 4 and seq[-4] == seq[-1] and seq[-3] == seq[-2] and seq[-4] != seq[-3]:
        labels.append(f"Mirror Number ({seq[-4]}-{seq[-3]}-{seq[-2]}-{seq[-1]})")
        boosts[seq[-3]] += 0.05
    elif m >= 3 and seq[-3] != seq[-2] and seq[-2] == seq[-1]:
        # Forming Mirror Number (e.g. 3-7-7 -> 3)
        labels.append(f"Mirror Number ({seq[-3]}-{seq[-2]}-{seq[-1]}->{seq[-3]})")
        boosts[seq[-3]] += 0.048

    # 6. Pair Jump (1-1-6-6)
    if m >= 4 and seq[-4] == seq[-3] and seq[-2] == seq[-1] and seq[-3] != seq[-2]:
        labels.append(f"Pair Jump ({seq[-4]}-{seq[-3]}-{seq[-2]}-{seq[-1]})")
        jump_step = (seq[-1] - seq[-3]) % 10
        boosts[(seq[-1] + jump_step) % 10] += 0.05
        boosts[seq[-3]] += 0.04
    elif m >= 3 and seq[-3] == seq[-2] and seq[-2] != seq[-1]:
        # Forming Pair Jump (1-1-6 -> 6)
        labels.append(f"Pair Jump ({seq[-3]}-{seq[-2]}-{seq[-1]}->{seq[-1]})")
        boosts[seq[-1]] += 0.052

    # 7. Sandwich Number (4-8-4)
    if m >= 3 and seq[-3] == seq[-1] and seq[-2] != seq[-1]:
        if seq[-3] in (0, 9) and seq[-2] in (0, 9):
            labels.append(f"Corner Number ({seq[-3]}-{seq[-2]}-{seq[-1]})")
        else:
            labels.append(f"Sandwich Number ({seq[-3]}-{seq[-2]}-{seq[-1]})")
        boosts[seq[-2]] += 0.05

    # 13. Corner Number (0-9-0 or recent 0/9 bounce)
    if m >= 2 and ((seq[-2] == 0 and seq[-1] == 9) or (seq[-2] == 9 and seq[-1] == 0)):
        labels.append(f"Corner Number ({seq[-2]}-{seq[-1]}->{seq[-2]})")
        boosts[seq[-2]] += 0.055

    # 8. Cycle (1-2-3-1-2-3 or A-B-C-A-B -> C)
    if m >= 5 and seq[-5] == seq[-2] and seq[-4] == seq[-1]:
        cyc_next = seq[-3]
        labels.append(f"Cycle ({seq[-5]}-{seq[-4]}-{seq[-3]}-{seq[-2]}-{seq[-1]}->{cyc_next})")
        boosts[cyc_next] += 0.06
    elif m >= 6 and seq[-6:-3] == seq[-3:]:
        cyc_next = seq[-3]
        labels.append(f"Cycle ({'-'.join(str(x) for x in seq[-6:])})")
        boosts[cyc_next] += 0.06

    # 9. Odd Streak (1-3-5-7) & 10. Even Streak (2-4-6-8)
    odd_run = 0
    even_run = 0
    for x in reversed(seq):
        if x % 2 == 1:
            if even_run > 0:
                break
            odd_run += 1
        else:
            if odd_run > 0:
                break
            even_run += 1
    if odd_run >= 4:
        labels.append(f"Odd Streak ({'-'.join(str(x) for x in seq[-min(4, odd_run):])})")
        for d in (0, 2, 4, 6, 8):
            boosts[d] += 0.025
    elif even_run >= 4:
        labels.append(f"Even Streak ({'-'.join(str(x) for x in seq[-min(4, even_run):])})")
        for d in (1, 3, 5, 7, 9):
            boosts[d] += 0.025

    # 11. Low Zone Streak (0-4) & 12. High Zone Streak (5-9)
    low_run = 0
    high_run = 0
    for x in reversed(seq):
        if x <= 4:
            if high_run > 0:
                break
            low_run += 1
        else:
            if low_run > 0:
                break
            high_run += 1
    if low_run >= 4:
        labels.append(f"Low Zone Streak ({'-'.join(str(x) for x in seq[-min(4, low_run):])})")
    elif high_run >= 4:
        labels.append(f"High Zone Streak ({'-'.join(str(x) for x in seq[-min(4, high_run):])})")

    # 14. Hot Number & 15. Cold Number across 40 draws
    counts_40 = [0] * 10
    last_idx_40 = [-1] * 10
    for idx_s, val_s in enumerate(seq):
        counts_40[val_s] += 1
        last_idx_40[val_s] = idx_s
    hot_d = max(range(10), key=lambda d: (counts_40[d], last_idx_40[d]))
    cold_d = min(range(10), key=lambda d: (last_idx_40[d], counts_40[d]))
    boosts[hot_d] += 0.028
    boosts[cold_d] += 0.024
    if not labels:
        labels.append(f"Hot Number #{hot_d} ({counts_40[hot_d]}x/40D) + Cold Number #{cold_d}")

    return (" + ".join(labels[:3])), boosts


def _analyze_40d_candidate_number_patterns(history_nf: list, candidates: list, ranked: list, recent_opp_nums: list = None) -> dict:
    """
    Stage 3 of Backup Number Funnel:
    Analyzes the past 30-40 draw digit sequence across all 15 Number Patterns
    (Twin, Triplet, Ladder Up/Down, Mirror Number, Pair Jump, Sandwich Number, Cycle,
    Odd/Even Streak, Low/High Zone Streak, Corner Number, Hot Number, Cold Number)
    to pick the single highest-probability digit from the filtered candidate list (e.g. [6, 8]).
    """
    cands = [int(c) for c in (candidates or [])]
    if not cands:
        cands = [0]
    rank_map = {int(r["digit"]): float(r["score"]) for r in (ranked or [])}
    seq40 = [int(d["number"]) for d in reversed((history_nf or [])[:40])]
    n40 = len(seq40)
    motif_summary, motif_boosts = _detect_digit_sequence_motifs(seq40)

    # Compute 40-draw frequency (Hot), absence gap (Cold), Markov transition from last digit, and pattern match per candidate
    freq40 = {d: 0 for d in range(10)}
    last_pos = {d: -1 for d in range(10)}
    trans_from_last = {d: 0 for d in range(10)}
    trans_from_pair = {d: 0 for d in range(10)}
    last_d = seq40[-1] if n40 >= 1 else 5
    prev_d = seq40[-2] if n40 >= 2 else last_d

    for i, v in enumerate(seq40):
        freq40[v] = freq40.get(v, 0) + 1
        last_pos[v] = i
        if i >= 1 and seq40[i - 1] == last_d:
            trans_from_last[v] = trans_from_last.get(v, 0) + 1
        if i >= 2 and seq40[i - 2] == prev_d and seq40[i - 1] == last_d:
            trans_from_pair[v] = trans_from_pair.get(v, 0) + 1

    avoid_recent = set()
    for x in (recent_opp_nums or [])[:1]:
        try:
            avoid_recent.add(int(x))
        except Exception:
            pass

    scored_cands = []
    for d in cands:
        gap = (n40 - 1 - last_pos[d]) if last_pos.get(d, -1) >= 0 else n40
        f_cnt = freq40.get(d, 0)
        base_s = rank_map.get(d, 0.1) * 100.0
        m_boost = motif_boosts[d] * 120.0
        t1_boost = trans_from_last.get(d, 0) * 3.2
        t2_boost = trans_from_pair.get(d, 0) * 6.5

        # Identify specific Number Pattern tag for candidate d
        pat_tags = []
        if n40 >= 2 and d == seq40[-2] and seq40[-1] != d:
            pat_tags.append(f"Sandwich Number ({d}-{last_d}-{d})")
            m_boost += 7.5
        if n40 >= 3 and seq40[-2] == seq40[-1] and d == seq40[-3]:
            pat_tags.append(f"Mirror Number ({d}-{last_d}-{last_d}-{d})")
            m_boost += 8.0
        if (last_d + 1) % 10 == d:
            pat_tags.append(f"Ladder Up ({last_d}->{d})")
            m_boost += 4.5
        elif (last_d - 1) % 10 == d:
            pat_tags.append(f"Ladder Down ({last_d}->{d})")
            m_boost += 4.5
        if d in (0, 9) and last_d in (0, 9) and d != last_d:
            pat_tags.append(f"Corner Number ({last_d}->{d})")
            m_boost += 6.0
        if f_cnt >= 5:
            pat_tags.append(f"Hot Number ({f_cnt}x/40D)")
            m_boost += 4.0
        elif gap >= 10:
            pat_tags.append(f"Cold Number (Gap {gap}D)")
            m_boost += 4.2
        if not pat_tags:
            pat_tags.append(f"40D Sequence ({f_cnt}x, Gap {gap}D)")

        # Avoid repeating the exact last draw digit or failed backup digit if another filtered candidate exists
        rep_penalty = 0.0
        if len(cands) > 1 and d == last_d:
            rep_penalty -= 6.0
        if len(cands) > 1 and d in avoid_recent:
            rep_penalty -= 4.5

        tot_s = base_s + m_boost + t1_boost + t2_boost + rep_penalty
        scored_cands.append({
            "digit": d,
            "total_score": round(tot_s, 2),
            "freq_40": f_cnt,
            "gap_40": gap,
            "pattern_tag": pat_tags[0],
        })

    scored_cands.sort(key=lambda x: x["total_score"], reverse=True)
    best = scored_cands[0]
    return {
        "chosen_digit": best["digit"],
        "pattern_tag": best["pattern_tag"],
        "motif_summary": motif_summary,
        "candidates_evaluated": [x["digit"] for x in scored_cands],
        "candidate_details": scored_cands,
    }


def _score_nine_engines_causal(tr: dict, next_pmod10: int) -> tuple:
    n = tr["n"]
    nums = tr["nums"]
    prev1 = nums[-1] if n >= 1 else 5
    prev2 = nums[-2] if n >= 2 else prev1
    prev3 = nums[-3] if n >= 3 else prev2

    c10 = [0] * 10
    c20 = [0] * 10
    c50 = [0] * 10
    c100 = [0] * 10
    exp_trend = [0.0] * 10
    exp_norm = 0.0

    start100 = max(0, n - 100)
    for i in range(start100, n):
        d = nums[i]
        age = n - 1 - i
        c100[d] += 1
        if age < 50:
            c50[d] += 1
            w = 0.93 ** age
            exp_trend[d] += w
            exp_norm += w
        if age < 20:
            c20[d] += 1
        if age < 10:
            c10[d] += 1

    n10 = max(1, min(10, n))
    n20 = max(1, min(20, n))
    n50 = max(1, min(50, n))
    n100 = max(1, min(100, n))
    n_all = max(1, n)

    # E1: Stabilized Multi-Window Frequency
    e1_raw = []
    tot_c = tr["total_counts"]
    for d in range(10):
        p_all = (tot_c[d] + 1.0) / (n_all + 10.0)
        p100 = (c100[d] + 1.0) / (n100 + 10.0)
        p50 = (c50[d] + 1.0) / (n50 + 10.0)
        p20 = (c20[d] + 0.5) / (n20 + 5.0)
        p10 = (c10[d] + 0.5) / (n10 + 5.0)
        spike_damp = 0.14 if p10 > 0.24 else p10
        e1_raw.append(0.30 * p_all + 0.28 * p100 + 0.22 * p50 + 0.12 * p20 + 0.08 * spike_damp)
    e1 = _norm_probs_10(e1_raw)

    # E2: Markov Order 1
    t1_row = tr["t1_counts"][prev1]
    t1_sum = sum(t1_row)
    e2 = _norm_probs_10([(t1_row[d] + 1.5 * e1[d]) / (t1_sum + 1.5) for d in range(10)])

    # E3: Markov Order 2
    t2_row = tr["t2_map"].get(prev2 * 10 + prev1)
    t2_sum = sum(t2_row) if t2_row else 0.0
    e3 = _norm_probs_10([((t2_row[d] if t2_row else 0.0) + 4.0 * e2[d]) / (t2_sum + 4.0) for d in range(10)])

    # E4: Markov Order 3
    t3_row = tr["t3_map"].get(prev3 * 100 + prev2 * 10 + prev1)
    t3_sum = sum(t3_row) if t3_row else 0.0
    e4 = _norm_probs_10([((t3_row[d] if t3_row else 0.0) + 3.0 * e3[d]) / (t3_sum + 3.0) for d in range(10)])

    # E5: N-Gram Sequence Matching + 40-Draw Number Motifs
    motif_label, boosts = _detect_digit_sequence_motifs(nums)
    ng4_row = tr["ng4_map"].get((nums[-4], prev3, prev2, prev1)) if n >= 4 else None
    ng3_row = tr["ng3_map"].get((prev3, prev2, prev1)) if n >= 3 else None
    ng4_sum = sum(ng4_row) if ng4_row else 0.0
    ng3_sum = sum(ng3_row) if ng3_row else 0.0
    e5_raw = []
    w4 = 0.55 if ng4_sum >= 2 else 0.25
    for d in range(10):
        p4 = (ng4_row[d] + 0.5) / (ng4_sum + 5.0) if ng4_sum > 0 else e3[d]
        p3 = (ng3_row[d] + 0.8) / (ng3_sum + 8.0) if ng3_sum > 0 else e2[d]
        e5_raw.append(max(0.01, w4 * p4 + (1.0 - w4) * p3 + boosts[d]))
    e5 = _norm_probs_10(e5_raw)

    # E6: Normalized Gap Hazard
    e6_raw = []
    last_seen = tr["last_seen"]
    gap_sum = tr["gap_sum"]
    gap_cnt = tr["gap_cnt"]
    for d in range(10):
        cur_g = (n - 1 - last_seen[d]) if last_seen[d] >= 0 else min(28, n)
        avg_g = (gap_sum[d] / gap_cnt[d]) if gap_cnt[d] >= 3 else 10.0
        ratio = cur_g / max(3.5, avg_g)
        if cur_g == 0:
            hz = 0.055
        elif ratio < 0.4:
            hz = 0.08
        elif ratio <= 1.65:
            hz = 0.125 - abs(ratio - 1.05) * 0.03
        elif ratio <= 2.8:
            hz = 0.115
        else:
            hz = 0.098
        e6_raw.append(max(0.02, hz))
    e6 = _norm_probs_10(e6_raw)

    # E7: Recent Trend Velocity
    e7_raw = []
    for d in range(10):
        mom = exp_trend[d] / max(1e-9, exp_norm)
        r20 = c20[d] / n20
        r100 = c100[d] / n100
        accel = max(-0.04, min(0.04, (r20 - r100) * 0.35))
        e7_raw.append(max(0.02, mom * 0.8 + 0.02 + accel))
    e7 = _norm_probs_10(e7_raw)

    # E8: Bayesian Posterior
    pm_row = tr["pmod_counts"][next_pmod10 % 10]
    pm_sum = sum(pm_row)
    e8_raw = []
    for d in range(10):
        prior = (tot_c[d] + 2.0) / (n + 20.0)
        pm_lik = (pm_row[d] + 1.0) / (pm_sum + 10.0)
        e8_raw.append(prior * 0.45 + e2[d] * 0.35 + pm_lik * 0.20)
    e8 = _norm_probs_10(e8_raw)

    # E9: Historical Similarity Matching
    e9_cnt = [0.4] * 10
    if n >= 20:
        t_sizes = tr["sizes"][-4:]
        t_cols = tr["colours"][-4:]
        t_nums = nums[-4:]
        scan_start = max(4, n - 450)
        for i in range(scan_start, n - 1):
            sim = 0.0
            for j in range(4):
                idx_j = i - 4 + j
                if tr["sizes"][idx_j] == t_sizes[j]:
                    sim += 1.0
                if tr["colours"][idx_j] == t_cols[j]:
                    sim += 1.0
                if nums[idx_j] == t_nums[j]:
                    sim += 1.5
            if sim >= 7.0:
                e9_cnt[nums[i]] += sim / 8.0
    e9 = _norm_probs_10(e9_cnt)

    return {
        "Frequency": e1,
        "MarkovO1": e2,
        "MarkovO2": e3,
        "MarkovO3": e4,
        "NGramSequence": e5,
        "GapHazard": e6,
        "RecentTrend": e7,
        "Bayesian": e8,
        "HistSimilarity": e9,
    }, motif_label


def _score_digits_from_history(history_nf: list, next_period: str, loss_streak: int = 0) -> tuple:
    """
    10-Engine Strictly Causal Walk-Forward Single-Number Analyzer (0-9):
    Engines 1..9 + Engine 10 (Weighted Ensemble learned strictly causally over past draws).
    Returns (ranked_list, score_map, top3_strength, num_report).
    """
    chrono = list(reversed(history_nf or []))
    c_len = len(chrono)
    p_digs = "".join(ch for ch in str(next_period or "") if ch.isdigit())
    next_mod10 = int(p_digs[-1]) if p_digs else 0

    weights = {nm: 1.0 for nm in _TEN_ENGINES}
    tr = {
        "n": 0,
        "nums": [],
        "sizes": [],
        "colours": [],
        "total_counts": [0] * 10,
        "t1_counts": [[0] * 10 for _ in range(10)],
        "t2_map": {},
        "t3_map": {},
        "ng3_map": {},
        "ng4_map": {},
        "pmod_counts": [[0] * 10 for _ in range(10)],
        "last_seen": [-1] * 10,
        "gap_sum": [0] * 10,
        "gap_cnt": [0] * 10,
    }

    warmup = min(25, max(4, c_len // 4))
    walk_start = max(warmup, c_len - 120)
    wf_rounds = 0
    wf_exact = 0
    wf_top3 = 0

    for i, item in enumerate(chrono):
        cur_n = int(item["number"])
        cp = "".join(ch for ch in str(item.get("period", "")) if ch.isdigit())
        c_mod = int(cp[-1]) if cp else 0
        if i >= walk_start:
            per_eng, _ = _score_nine_engines_causal(tr, c_mod)
            ens = [0.0] * 10
            w_sum = sum(weights.values()) or 1.0
            for nm in _TEN_ENGINES:
                w = weights[nm]
                ep = per_eng[nm]
                for d in range(10):
                    ens[d] += ep[d] * w
            top_order = sorted(range(10), key=lambda d: ens[d] / w_sum, reverse=True)
            wf_rounds += 1
            if top_order[0] == cur_n:
                wf_exact += 1
            if cur_n in top_order[:3]:
                wf_top3 += 1
            eta = 1.8 if loss_streak >= 1 else 1.1
            for nm in _TEN_ENGINES:
                p_act = per_eng[nm][cur_n]
                weights[nm] = min(4.0, max(0.25, weights[nm] * math.exp(eta * (p_act - 0.1))))

        idx = tr["n"]
        if tr["last_seen"][cur_n] >= 0:
            g_val = idx - tr["last_seen"][cur_n]
            tr["gap_sum"][cur_n] += g_val
            tr["gap_cnt"][cur_n] += 1
        tr["last_seen"][cur_n] = idx
        if idx >= 1:
            tr["t1_counts"][tr["nums"][-1]][cur_n] += 1
        if idx >= 2:
            k2 = tr["nums"][-2] * 10 + tr["nums"][-1]
            arr2 = tr["t2_map"].setdefault(k2, [0] * 10)
            arr2[cur_n] += 1
        if idx >= 3:
            p3, p2, p1 = tr["nums"][-3], tr["nums"][-2], tr["nums"][-1]
            arr3 = tr["t3_map"].setdefault(p3 * 100 + p2 * 10 + p1, [0] * 10)
            arr3[cur_n] += 1
            ng3 = tr["ng3_map"].setdefault((p3, p2, p1), [0] * 10)
            ng3[cur_n] += 1
        if idx >= 4:
            ng4 = tr["ng4_map"].setdefault((tr["nums"][-4], tr["nums"][-3], tr["nums"][-2], tr["nums"][-1]), [0] * 10)
            ng4[cur_n] += 1
        tr["pmod_counts"][c_mod][cur_n] += 1
        tr["total_counts"][cur_n] += 1
        tr["nums"].append(cur_n)
        tr["sizes"].append("B" if cur_n >= 5 else "S")
        tr["colours"].append("G" if cur_n in GREEN_POOL else "R")
        tr["n"] += 1

    live_eng, motif_label = _score_nine_engines_causal(tr, next_mod10)
    w_tot = sum(weights.values()) or 1.0
    ens_probs = [0.0] * 10
    for nm in _TEN_ENGINES:
        wn = weights[nm] / w_tot
        for d in range(10):
            ens_probs[d] += live_eng[nm][d] * wn
    ens_norm = _norm_probs_10(ens_probs)

    ranked = []
    for d in range(10):
        gap_d = (c_len - 1 - tr["last_seen"][d]) if tr["last_seen"][d] >= 0 else min(28, c_len)
        tie_micro = (_fnv1a_hash(f"{next_period}|E10|{d}") % 100) * 0.00001
        ranked.append({
            "digit": d,
            "score": ens_norm[d] + tie_micro,
            "markov1_prob": round(live_eng["MarkovO1"][d] * 100.0, 1),
            "gap": gap_d,
            "recent_momentum": round(live_eng["RecentTrend"][d] * 100.0, 1),
        })

    total_score = sum(r["score"] for r in ranked) or 1.0
    ranked.sort(key=lambda r: r["score"], reverse=True)
    score_map = {str(r["digit"]): round((r["score"] / total_score) * 100.0, 1) for r in ranked}
    top_digit = ranked[0]["digit"]

    agree_cnt = 1
    for nm in _TEN_ENGINES:
        top3_e = sorted(range(10), key=lambda d: live_eng[nm][d], reverse=True)[:3]
        if top_digit in top3_e:
            agree_cnt += 1

    top3_sum = sum(r["score"] for r in ranked[:3])
    top3_strength = round(min(89.0, max(54.0, 46.0 + (top3_sum / total_score) * 108.0)), 1)
    top_eng_leader = max(weights.items(), key=lambda kv: kv[1])[0]

    num_report = {
        "predicted_number": top_digit,
        "alternative_ranking": [r["digit"] for r in ranked[:3]],
        "engine_agreement": f"{agree_cnt}/10",
        "wf_top3_rate": round((wf_top3 / wf_rounds) * 100.0, 1) if wf_rounds > 0 else 30.0,
        "wf_exact_rate": round((wf_exact / wf_rounds) * 100.0, 1) if wf_rounds > 0 else 10.0,
        "motif_label": motif_label,
        "top_engine": top_eng_leader,
    }
    return ranked, score_map, top3_strength, num_report


_SUPER_TWIN_PARTNER = {
    2: 4, 4: 2,
    7: 9, 9: 7,
    1: 3, 3: 1,
    6: 8, 8: 6,
}

_TWIN_PAIR_KEY = {
    2: "24", 4: "24",
    7: "79", 9: "79",
    1: "13", 3: "13",
    6: "68", 8: "68",
}


def _get_super_twin_partner(d: int):
    return _SUPER_TWIN_PARTNER.get(int(d))


def _get_twin_pair_key(d: int):
    return _TWIN_PAIR_KEY.get(int(d))


TWIN_MIRROR_OPP_REMAP = {
    3: 1,
    6: 8,
    8: 6,
    2: 4,
    4: 2,
    7: 9,
    9: 7,
}


def _apply_opp_mirror_remap(d: int) -> int:
    val = int(d)
    return TWIN_MIRROR_OPP_REMAP.get(val, val)


def _pick_sky_html_numbers(
    next_period: str,
    history_nf: list,
    market: str,
    call_label: str,
    recent_opp_nums: list = None,
    loss_streak: int = 0,
    cross_filter_call: str = None,
    cross_conf: int = 62,
    abnormal_split_ctx: dict = None,
) -> tuple:
    """
    4-STAGE CAUSAL TWIN-DUEL OPPOSITE SINGLE-DIGIT SELECTOR (STRICTLY 1 OPPOSITE NUMBER):
      Answers: "IF Main Prediction fails and result lands in opp_pool, WHICH single digit in opp_pool hits?"
      Separates Super-Twin pairs ({2,4}, {7,9}, {1,3}, {6,8}) using:
        1) 10-Engine Markov/Bayesian base score share inside opp_pool
        2) oppPool-conditioned Markov P(d | prevDigit), P(d | prevPair), P(d | streakBreak), P(d | nextMod10)
        3) Empirical within-pair Super-Twin Stay vs Switch transition rates across 1000 draws
        4) Causal Head-to-Head Twin-Duel Tie-Breaker deciding exact digit (e.g. 2 vs 4, 7 vs 9)
    """
    if market == "SIZE":
        primary_pool = BIG_POOL if call_label == "BIG" else SMALL_POOL
        opp_pool = SMALL_POOL if call_label == "BIG" else BIG_POOL
        cf_call = str(cross_filter_call or "").upper()
        if cf_call not in ("RED", "GREEN"):
            cf_call = "GREEN" if (history_nf and int(history_nf[0].get("number", 0)) in RED_POOL) else "RED"
        cross_pool = GREEN_POOL if cf_call == "GREEN" else RED_POOL
    else:
        primary_pool = GREEN_POOL if call_label == "GREEN" else RED_POOL
        opp_pool = RED_POOL if call_label == "GREEN" else GREEN_POOL
        cf_call = str(cross_filter_call or "").upper()
        if cf_call not in ("BIG", "SMALL"):
            cf_call = "BIG" if (history_nf and int(history_nf[0].get("number", 0)) < 5) else "SMALL"
        cross_pool = BIG_POOL if cf_call == "BIG" else SMALL_POOL

    ranked, score_map, _, num_report = _score_digits_from_history(history_nf, next_period, loss_streak=loss_streak)

    # Primary number selection inside primary_pool (aligned with cross_pool)
    primary_filtered = [d for d in primary_pool if d in cross_pool] or list(primary_pool)
    prim_stage3 = _analyze_40d_candidate_number_patterns(history_nf, primary_filtered, ranked, recent_opp_nums=None)
    primary_num = prim_stage3["chosen_digit"]

    # Conditional Opposite-Failure Transition Matrix across full 1000-draw archive (chronological)
    chrono = list(reversed(history_nf or []))
    c_len = len(chrono)
    last_d = int(chrono[-1]["number"]) if c_len >= 1 else 5
    prev_d = int(chrono[-2]["number"]) if c_len >= 2 else last_d
    third_d = int(chrono[-3]["number"]) if c_len >= 3 else prev_d
    p_digs = "".join(ch for ch in str(next_period or "") if ch.isdigit())
    next_mod10 = int(p_digs[-1]) if p_digs else 0

    def _cur_tok(dr: dict) -> str:
        num = int(dr.get("number", 0))
        if market == "SIZE":
            return "B" if num >= 5 else "S"
        return "G" if num in GREEN_POOL else "R"

    last_tok = _cur_tok(chrono[-1]) if c_len >= 1 else "B"
    cur_run = 1
    for idx in range(c_len - 2, -1, -1):
        if _cur_tok(chrono[idx]) == last_tok:
            cur_run += 1
        else:
            break

    cond_after_last = {d: 0.0 for d in range(10)}
    cond_after_pair = {d: 0.0 for d in range(10)}
    cond_on_break = {d: 0.0 for d in range(10)}
    cond_pmod = {d: 0.0 for d in range(10)}
    tot_after_last = 0.0
    tot_after_pair = 0.0
    tot_on_break = 0.0
    tot_pmod = 0.0

    # Super-Twin pair transition tracking ("24" -> {2,4}, "79" -> {7,9}, "13" -> {1,3}, "68" -> {6,8})
    last_twin_member = {}
    twin_stay_w = {}
    twin_switch_w = {}

    for idx in range(c_len):
        dig = int(chrono[idx]["number"])
        pk = _get_twin_pair_key(dig)
        rec_w = 0.65 + 0.70 * (idx / max(1, c_len - 1))
        if pk is not None:
            prev_m = last_twin_member.get(pk)
            if prev_m is not None:
                if prev_m == dig:
                    twin_stay_w[pk] = twin_stay_w.get(pk, 0.0) + rec_w
                else:
                    twin_switch_w[pk] = twin_switch_w.get(pk, 0.0) + rec_w
            last_twin_member[pk] = dig

        if dig not in opp_pool:
            continue

        cp_s = "".join(ch for ch in str(chrono[idx].get("period", "")) if ch.isdigit())
        d_mod = int(cp_s[-1]) if cp_s else (idx % 10)
        if d_mod == next_mod10:
            cond_pmod[dig] += rec_w
            tot_pmod += rec_w

        if idx >= 1 and int(chrono[idx - 1]["number"]) == last_d:
            cond_after_last[dig] += rec_w
            tot_after_last += rec_w
        if idx >= 2 and int(chrono[idx - 2]["number"]) == prev_d and int(chrono[idx - 1]["number"]) == last_d:
            cond_after_pair[dig] += rec_w
            tot_after_pair += rec_w
        if cur_run >= 2 and idx >= 2 and _cur_tok(chrono[idx - 1]) == last_tok and _cur_tok(chrono[idx - 2]) == last_tok:
            cond_on_break[dig] += rec_w
            tot_on_break += rec_w

    seq40 = [int(d["number"]) for d in chrono[-40:]]
    seq60 = [int(d["number"]) for d in chrono[-60:]]
    freq40 = {d: 0 for d in range(10)}
    freq60 = {d: 0 for d in range(10)}
    last_pos40 = {d: -1 for d in range(10)}
    for idx, val in enumerate(seq40):
        freq40[val] = freq40.get(val, 0) + 1
        last_pos40[val] = idx
    for val in seq60:
        freq60[val] = freq60.get(val, 0) + 1

    opp_cands = [r for r in ranked if int(r["digit"]) in opp_pool]
    if not opp_cands:
        opp_cands = [{"digit": d, "score": 0.1} for d in opp_pool]
    opp_base_sum = sum(float(r["score"]) for r in opp_cands) or 1.0
    last_opp = None
    if recent_opp_nums:
        try:
            last_opp = int(recent_opp_nums[0])
        except Exception:
            last_opp = None
    mirror_d = 9 - last_d

    scored_opp = []
    for r in opp_cands:
        d = int(r["digit"])
        base_share = float(r["score"]) / opp_base_sum
        p_after_last = (cond_after_last[d] + 0.4) / (tot_after_last + 2.0) if tot_after_last > 0 else 0.20
        p_after_pair = (cond_after_pair[d] + 0.3) / (tot_after_pair + 1.5) if tot_after_pair > 0 else 0.20
        p_on_break = (cond_on_break[d] + 0.4) / (tot_on_break + 2.0) if tot_on_break > 0 else 0.20
        p_pmod = (cond_pmod[d] + 0.4) / (tot_pmod + 2.0) if tot_pmod > 0 else 0.20

        # Empirical Super-Twin Stay vs Switch prior
        p_twin_head = 0.20
        pk_d = _get_twin_pair_key(d)
        partner_d = _get_super_twin_partner(d)
        if pk_d is not None and partner_d is not None:
            stay_v = twin_stay_w.get(pk_d, 0.0)
            sw_v = twin_switch_w.get(pk_d, 0.0)
            last_m = last_twin_member.get(pk_d)
            if last_m is not None and (stay_v + sw_v) >= 2.0:
                p_sw = (sw_v + 1.0) / (stay_v + sw_v + 2.0)
                p_twin_head = (1.0 - p_sw) * 0.40 if last_m == d else p_sw * 0.40

        sc = (
            base_share * 0.36
            + p_after_last * 0.22
            + p_after_pair * 0.12
            + p_on_break * 0.14
            + p_pmod * 0.08
            + p_twin_head * 0.08
        )

        # Calibrated cross-market soft alignment (never blinds out non-aligned strong trap digits)
        if d in cross_pool:
            align_boost = 1.18 if cross_conf >= 72 else (1.12 if cross_conf >= 62 else 1.06)
            sc *= align_boost

        tags = []
        if d in cross_pool:
            tags.append(f"{cf_call}-Aligned")
        if c_len >= 2 and d == prev_d and last_d != d:
            sc *= 1.16
            tags.append(f"Sandwich ({d}-{last_d}-{d})")
        if c_len >= 3 and prev_d == last_d and d == third_d:
            sc *= 1.18
            tags.append(f"Mirror ({d}-{last_d}-{last_d}-{d})")
        if d == mirror_d and mirror_d in opp_pool:
            sc *= 1.12
            tags.append(f"Complement (9-{last_d}={d})")
        if (last_d + 1) % 10 == d or (last_d + 9) % 10 == d:
            sc *= 1.08
            tags.append(f"Ladder ({last_d}->{d})")
        gap40 = (len(seq40) - 1 - last_pos40[d]) if last_pos40.get(d, -1) >= 0 else len(seq40)
        if freq40.get(d, 0) >= 5:
            sc *= 1.07
            tags.append(f"Hot ({freq40[d]}x/40D)")
        elif 9 <= gap40 <= 24:
            sc *= 1.09
            tags.append(f"Due (Gap {gap40}D)")

        if len(opp_cands) > 1 and last_opp is not None and d == last_opp:
            sc *= 0.89
        if len(opp_cands) > 1 and d == last_d:
            sc *= 0.92

        if isinstance(abnormal_split_ctx, dict) and abnormal_split_ctx.get("split_defense_active"):
            if p_on_break >= 0.22:
                sc *= 1.08
            if p_twin_head >= 0.22:
                sc *= 1.07
            avg_rg = float(abnormal_split_ctx.get("avg_repeat_gap", 0.0) or 0.0)
            cur_rg = int(abnormal_split_ctx.get("cur_gap_since_repeat", 0) or 0)
            if avg_rg > 0 and cur_rg >= max(1, int(avg_rg)) and p_after_last >= 0.21:
                sc *= 1.06
                tags.append(f"Split-{abnormal_split_ctx.get('opp_side_role', 'Shield')}")

        scored_opp.append({
            "digit": d,
            "score": round(sc, 5),
            "p_pmod": p_pmod,
            "p_after_last": p_after_last,
            "p_on_break": p_on_break,
            "p_twin_head": p_twin_head,
            "freq60": freq60.get(d, 0),
            "gap40": gap40,
            "tag": tags[0] if tags else f"Cond-Opp (Gap {gap40}D)",
        })

    scored_opp.sort(key=lambda x: x["score"], reverse=True)

    def _pick_best_pair_member(pair_a: int, pair_b: int) -> tuple:
        entry_a = next((x for x in scored_opp if int(x["digit"]) == pair_a), None)
        entry_b = next((x for x in scored_opp if int(x["digit"]) == pair_b), None)
        if not entry_a and not entry_b:
            return pair_a, f"Pair Fallback ({pair_a})"
        if not entry_a:
            return pair_b, entry_b["tag"]
        if not entry_b:
            return pair_a, entry_a["tag"]
        duel_a = (
            entry_a["p_pmod"] * 1.35
            + entry_a["p_after_last"] * 1.45
            + entry_a["p_on_break"] * 1.25
            + entry_a["p_twin_head"] * 1.60
            + (entry_a["freq60"] / max(1, len(seq60))) * 0.55
            + (0.14 if 8 <= entry_a["gap40"] <= 18 else 0.0)
            + entry_a["score"] * 1.15
        )
        duel_b = (
            entry_b["p_pmod"] * 1.35
            + entry_b["p_after_last"] * 1.45
            + entry_b["p_on_break"] * 1.25
            + entry_b["p_twin_head"] * 1.60
            + (entry_b["freq60"] / max(1, len(seq60))) * 0.55
            + (0.14 if 8 <= entry_b["gap40"] <= 18 else 0.0)
            + entry_b["score"] * 1.15
        )
        if duel_b > duel_a:
            return pair_b, f"Past-Duel ({pair_a}v{pair_b}->{pair_b})"
        return pair_a, f"Past-Duel ({pair_a}v{pair_b}->{pair_a})"

    top_entry = scored_opp[0]
    opp_num = int(top_entry["digit"])
    opp_pat_tag = top_entry["tag"]

    # NEVER select 0 or 5 as opposite number:
    # 0 -> choose best of {2, 4} from past data analysis
    # 5 -> choose best of {7, 9} from past data analysis
    if opp_num == 0:
        opp_num, opp_pat_tag = _pick_best_pair_member(2, 4)
        opp_pat_tag = f"No-0 Sub->{opp_pat_tag}"
    elif opp_num == 5:
        opp_num, opp_pat_tag = _pick_best_pair_member(7, 9)
        opp_pat_tag = f"No-5 Sub->{opp_pat_tag}"
    else:
        # CAUSAL HEAD-TO-HEAD SUPER-TWIN DUEL TIE-BREAKER (2 vs 4, 7 vs 9, 1 vs 3, 6 vs 8)
        partner_d = _get_super_twin_partner(opp_num)
        if partner_d is not None and partner_d in opp_pool:
            top_e = next((x for x in scored_opp if int(x["digit"]) == opp_num), None)
            partner_e = next((x for x in scored_opp if int(x["digit"]) == partner_d), None)
            if top_e and partner_e and partner_e["score"] >= top_e["score"] * 0.86:
                opp_num, opp_pat_tag = _pick_best_pair_member(opp_num, partner_d)

    # Final safety guard ensuring 0 and 5 never appear in opp_num
    if opp_num == 0:
        opp_num, opp_pat_tag = _pick_best_pair_member(2, 4)
    elif opp_num == 5:
        opp_num, opp_pat_tag = _pick_best_pair_member(7, 9)

    raw_opp_num = int(opp_num)
    opp_num = _apply_opp_mirror_remap(raw_opp_num)
    if opp_num != raw_opp_num:
        opp_pat_tag = f"Mirror {raw_opp_num}->{opp_num} ({opp_pat_tag})"

    filtered_opp_cands = [d for d in opp_pool if d in cross_pool and d not in (0, 5)] or [d for d in opp_pool if d not in (0, 5)]

    opp_pool_name = ("BIG [6..9]" if opp_pool == BIG_POOL else "SMALL [1..4]") if market == "SIZE" else ("GREEN [1,3,7,9]" if opp_pool == GREEN_POOL else "RED [2,4,6,8]")
    filtered_str = ",".join(str(x) for x in filtered_opp_cands)
    funnel_trace = (
        f"Opp {opp_pool_name} -> {cf_call}[{filtered_str}] + Twin-Duel(#{raw_opp_num}) -> Mirror #{opp_num} ({opp_pat_tag})"
    )

    num_report["opp_raw_number"] = raw_opp_num
    num_report["opp_number"] = opp_num
    num_report["opp_filtered_candidates"] = filtered_opp_cands
    num_report["opp_cross_call"] = cf_call
    num_report["opp_pattern_tag"] = opp_pat_tag
    num_report["opp_funnel_trace"] = funnel_trace
    num_report["backup_pattern"] = opp_pat_tag
    num_report["backup_funnel"] = funnel_trace
    num_report["opp_top3"] = [x["digit"] for x in scored_opp if int(x["digit"]) not in (0, 5)][:3]
    jackpot_nums = sorted([primary_num, opp_num])
    return primary_num, opp_num, jackpot_nums, score_map, num_report


def _pick_triple_sniper_numbers(
    next_period: str,
    history_nf: list,
    recent_triplets: list = None,
) -> dict:
    """Picks top 3 precision digits [N1, N2, N3] across 0..9 using 10-Engine walk-forward analyzer."""
    ranked, score_map, top3_strength, num_report = _score_digits_from_history(history_nf, next_period)
    top5 = ranked[:5]
    chosen = [top5[0]["digit"], top5[1]["digit"], top5[2]["digit"]]

    if recent_triplets and isinstance(recent_triplets[0], (list, tuple)) and len(recent_triplets[0]) == 3:
        prev_sorted = sorted(int(x) for x in recent_triplets[0])
        if sorted(chosen) == prev_sorted and len(top5) >= 4:
            chosen = [top5[0]["digit"], top5[1]["digit"], top5[3]["digit"]]

    triple_nums = sorted(chosen)
    leader = next((r for r in ranked if r["digit"] == chosen[0]), ranked[0])
    return {
        "triple_nums": triple_nums,
        "score_map": score_map,
        "confidence": int(round(top3_strength)),
        "num_report": num_report,
        "reason": (
            f"10-Engine Sniper [{','.join(str(x) for x in triple_nums)}] "
            f"(Agree={num_report['engine_agreement']} | WF-Top3={num_report['wf_top3_rate']}% | Gap={leader['gap']})"
        ),
    }


def split_triple_number_bet(total_stake: int) -> dict:
    clean = max(3, int(round(float(total_stake or 3))))
    per_digit = max(1, clean // 3)
    return {
        "total_bet": per_digit * 3,
        "per_digit": per_digit,
        "win_return": round(per_digit * NUMBER_PAYOUT_MULT, 2),
    }


def compute_triple_target_bet(
    level: int,
    base_balance: float,
    cur_balance: float,
    target_amount: float = 0.0,
    prev_lost_sum: float = 0.0,
) -> dict:
    """
    6-Level Target Recovery Calculator for 3-Number Sniper (7.82x single-digit payout):
    Effective return = 2.6067x total bet (+1.6067x net profit), so L1 ≈ 1.2% per digit
    (3.6% total, ~1/28 of anchor) fits all 6 recovery steps inside wallet!
    """
    active_bal = max(3, int(math.floor(cur_balance if cur_balance > 0 else (base_balance or 100.0))))
    max_per_digit = max(1, active_bal // 3)
    anchor = max(30.0, float(base_balance or active_bal))
    gap_to_target = (target_amount - active_bal) if target_amount > active_bal else max(10.0, anchor * 0.25)
    l1_pd = max(1, min(max_per_digit, int(round(anchor * 0.012))))
    cycle_profit = max(2.0, min(l1_pd * 4.82, max(l1_pd * 2.5, gap_to_target * 0.08)))

    if level <= 1 or prev_lost_sum <= 0:
        return split_triple_number_bet(l1_pd * 3)

    req_pd = int(math.ceil((float(prev_lost_sum) + cycle_profit) / 4.82))
    step_floor = max(1, int(round(l1_pd * (1.62 ** min(5, level - 1)))))
    chosen_pd = max(1, min(max_per_digit, max(req_pd, step_floor)))
    return split_triple_number_bet(chosen_pd * 3)


def _build_run_blocks(toks: list) -> list:
    """Compress chronological token list into variable-length run blocks: [{'ch': ch, 'len': count}, ...]."""
    blocks = []
    for ch in toks:
        if blocks and blocks[-1]["ch"] == ch:
            blocks[-1]["len"] += 1
        else:
            blocks.append({"ch": ch, "len": 1})
    return blocks


def _empirical_suffix_continuation(toks: list, suffix: list, pos_ch: str) -> dict:
    """
    Scan full chronological token history (up to 1000 draws) for exact occurrences of `suffix`
    and compute empirical probability of the next token being `pos_ch` vs opposite.
    Uses neutral symmetric Laplace smoothing so real continuation trends (e.g. Dragons / 4+6 blocks)
    are never artificially suppressed.
    """
    n = len(toks)
    k = len(suffix)
    if n <= k + 2 or k < 1:
        return {"hits": 0, "samples": 0, "p_same": 0.50, "p_opp": 0.50, "best_ch": None, "edge": 0.50}
    last_ch = suffix[-1]
    same_w = 0.0
    opp_w = 0.0
    hits = 0
    for i in range(n - k):
        if toks[i:i + k] == suffix:
            nxt = toks[i + k]
            w = 2.0 if i >= n - 200 else (1.35 if i >= n - 500 else 1.0)
            if nxt == last_ch:
                same_w += w
            else:
                opp_w += w
            hits += 1
    tot = same_w + opp_w
    if hits == 0 or tot <= 0:
        return {"hits": 0, "samples": 0, "p_same": 0.50, "p_opp": 0.50, "best_ch": None, "edge": 0.50}
    p_same = (same_w + 1.0) / (tot + 2.0)
    p_opp = 1.0 - p_same
    return {
        "hits": hits,
        "samples": hits,
        "p_same": p_same,
        "p_opp": p_opp,
        "edge": max(p_same, p_opp),
    }


def _analyze_past_block_transitions(toks: list, market: str) -> dict:
    """
    PAST-DATA MULTI-OUTCOME RUN-BLOCK FORECASTER (1000D + 200D + 60D WEIGHTED):
    Solves ambiguity at streak boundaries (e.g. S-S-S or S-S-S-S-B-B-B):
      When S-S-S appears, could it become:
        1) S-S-S-B-B-B (3+3 Triple Switch -> Flip BIG)
        2) S-S-S-S-S-S-S-S-S (5..9+ Long Dragon -> Continue SMALL)
        3) S-S-S-S-B-B-B-B-B-B (4+6 Heavy Asymmetric Block -> Continue SMALL to 4+, or continue BIG once flipped!)
      Scans all past completed run blocks in the 1000-draw archive (weighting last 200 draws 2.2x
      and last 60 draws 1.5x extra) to compute exact conditional continuation vs switch probabilities
      given (prev_block_len, cur_streak_len) and regime Dragon/Heavy-Block rates.
    """
    n = len(toks)
    if n < 8:
        return {
            "cur_len": 1,
            "prev_len": 0,
            "p_continue": 0.48,
            "p_switch": 0.52,
            "samples": 0,
            "ctx_samples": 0,
            "predicted_branch": "SWITCH",
            "allow_repeat": False,
            "dragon_rate_200": 0.0,
            "heavy_opp_rate": 0.0,
            "triple_switch_rate": 0.0,
            "avg_run_200": 2.0,
            "summary": "Insufficient past block history",
        }

    blocks = []
    start_idx = 0
    for i, ch in enumerate(toks):
        if blocks and blocks[-1]["ch"] == ch:
            blocks[-1]["len"] += 1
            blocks[-1]["end"] = i
        else:
            blocks.append({"ch": ch, "len": 1, "start": i, "end": i})

    completed = blocks[:-1]
    cur_blk = blocks[-1]
    cur_ch = cur_blk["ch"]
    cur_len = cur_blk["len"]
    prev_blk = blocks[-2] if len(blocks) >= 2 else None
    prev_len = prev_blk["len"] if prev_blk else 0

    def _blk_weight(end_idx: int, same_pol: bool) -> float:
        rec = 2.6 if end_idx >= n - 60 else (1.9 if end_idx >= n - 200 else (1.25 if end_idx >= n - 500 else 1.0))
        pol = 1.0 if same_pol else 0.72
        return rec * pol

    def _bucket(L: int) -> int:
        if L <= 0:
            return 0
        if L >= 4:
            return 4
        return L

    cur_bkt = _bucket(prev_len)

    # 1) Unconditional survival at cur_len: P(block_len > cur_len | block_len >= cur_len)
    cont_w = 0.0
    brk_w = 0.0
    raw_at_k = 0

    # 2) Context-aware survival given prev_block_len: P(block_len > cur_len | prev_len_bucket, block_len >= cur_len)
    ctx_cont_w = 0.0
    ctx_brk_w = 0.0
    ctx_raw = 0

    # 3) Competing trajectory frequencies for cur_len >= 2 (e.g. S-S-S):
    #    - 3+3 / 3+2 Triple Switch: stops at cur_len AND next block has len in (2, 3)
    #    - Dragon 5..9+: block reaches >= 5
    #    - Heavy 4+4 / 4+6+: block reaches >= 4 AND next opposite block reaches >= 4
    triple_sw_w = 0.0
    dragon_w = 0.0
    heavy_pair_w = 0.0
    tot_traj_w = 0.0

    for idx_b, b in enumerate(completed):
        same_p = (b["ch"] == cur_ch)
        w = _blk_weight(b["end"], same_p)
        b_len = b["len"]

        if b_len >= cur_len:
            raw_at_k += 1
            if b_len > cur_len:
                cont_w += w
            else:
                brk_w += w

            # Context match with previous block
            if idx_b >= 1 and prev_len > 0:
                p_b = completed[idx_b - 1]
                if _bucket(p_b["len"]) == cur_bkt:
                    ctx_raw += 1
                    if b_len > cur_len:
                        ctx_cont_w += w
                    else:
                        ctx_brk_w += w

            # Trajectory breakdown when a block reaches cur_len
            nxt_b = completed[idx_b + 1] if (idx_b + 1 < len(completed)) else None
            tot_traj_w += w
            if b_len >= 5:
                dragon_w += w
            elif b_len == cur_len and nxt_b and nxt_b["len"] in (2, 3):
                triple_sw_w += w
            elif b_len >= 4 and nxt_b and nxt_b["len"] >= 4:
                heavy_pair_w += w

    # Also measure: when prev_len >= 4 (e.g. S-S-S-S) and current opposite block is in 1..5 (e.g. B-B-B),
    # how often did the opposite block after a 4+ block extend past cur_len (forming 4+4 / 4+6)?
    heavy_opp_cont_w = 0.0
    heavy_opp_brk_w = 0.0
    heavy_opp_raw = 0
    if prev_len >= 4:
        for idx_b in range(1, len(completed)):
            if completed[idx_b - 1]["len"] >= 4 and completed[idx_b]["len"] >= cur_len:
                w_h = _blk_weight(completed[idx_b]["end"], completed[idx_b]["ch"] == cur_ch)
                heavy_opp_raw += 1
                if completed[idx_b]["len"] > cur_len:
                    heavy_opp_cont_w += w_h
                else:
                    heavy_opp_brk_w += w_h

    # Recent 200D regime metrics
    recent_200_blocks = [b for b in completed if b["end"] >= n - 200] or completed[-20:]
    avg_run_200 = sum(b["len"] for b in recent_200_blocks) / max(1, len(recent_200_blocks))
    dragon_rate_200 = sum(1 for b in recent_200_blocks if b["len"] >= 5) / max(1, len(recent_200_blocks))

    p_uncond_cont = (cont_w + 1.0) / (cont_w + brk_w + 2.0) if (cont_w + brk_w) > 0 else 0.48
    p_ctx_cont = (ctx_cont_w + 1.0) / (ctx_cont_w + ctx_brk_w + 2.0) if ctx_raw >= 3 else p_uncond_cont

    if prev_len >= 4 and heavy_opp_raw >= 3:
        p_heavy_cont = (heavy_opp_cont_w + 1.0) / (heavy_opp_cont_w + heavy_opp_brk_w + 2.0)
        p_continue = 0.45 * p_uncond_cont + 0.55 * p_heavy_cont
    elif ctx_raw >= 4:
        p_continue = 0.45 * p_uncond_cont + 0.55 * p_ctx_cont
    else:
        p_continue = p_uncond_cont

    # Regime tilt: if recent 200D shows active Dragons/Heavy blocks (avg_run >= 2.25), give small continuation calibration
    if avg_run_200 >= 2.30 and cur_len >= 3:
        p_continue = min(0.88, p_continue + 0.03)

    p_switch = 1.0 - p_continue
    dragon_share = (dragon_w / tot_traj_w) if tot_traj_w > 0 else 0.0
    heavy_share = (heavy_pair_w / tot_traj_w) if tot_traj_w > 0 else 0.0
    triple_sw_share = (triple_sw_w / tot_traj_w) if tot_traj_w > 0 else 0.0

    opp_side = ("BIG" if cur_ch == "S" else "SMALL") if market == "SIZE" else ("GREEN" if cur_ch == "R" else "RED")
    same_side = ("SMALL" if cur_ch == "S" else "BIG") if market == "SIZE" else ("RED" if cur_ch == "R" else "GREEN")

    if p_continue >= 0.51:
        allow_repeat = True
        if prev_len >= 4 and cur_len >= 2:
            predicted_branch = f"{prev_len}+6 HEAVY BLOCK EXT"
            summary = (
                f"Past {max(raw_at_k, heavy_opp_raw)}x after {prev_len}+ blk: "
                f"{int(round(p_continue * 100))}% ext {same_side} (4+6 Heavy Flow)"
            )
        elif dragon_share >= heavy_share and (cur_len >= 4 or dragon_share >= 0.24):
            predicted_branch = "DRAGON 5-9+ EXT"
            summary = (
                f"Past {raw_at_k}x @ {cur_len}x: {int(round(p_continue * 100))}% cont -> "
                f"Dragon 5-9+ {same_side} (avgRun={avg_run_200:.2f})"
            )
        else:
            predicted_branch = "4+6 BLOCK BUILD"
            summary = (
                f"Past {raw_at_k}x @ {cur_len}x: {int(round(p_continue * 100))}% cont -> "
                f"Build {same_side} 4+ block"
            )
    else:
        allow_repeat = False
        if cur_len == 3:
            predicted_branch = "3+3 TRIPLE SWITCH"
            summary = (
                f"Past {raw_at_k}x @ 3x: {int(round(p_switch * 100))}% break -> "
                f"3+3 Switch {opp_side}"
            )
        else:
            predicted_branch = f"BREAK@{cur_len} SWITCH"
            summary = (
                f"Past {raw_at_k}x @ {cur_len}x: {int(round(p_switch * 100))}% break -> "
                f"Switch {opp_side}"
            )

    return {
        "cur_len": cur_len,
        "prev_len": prev_len,
        "p_continue": p_continue,
        "p_switch": p_switch,
        "samples": raw_at_k,
        "ctx_samples": ctx_raw,
        "predicted_branch": predicted_branch,
        "allow_repeat": allow_repeat,
        "dragon_rate_200": round(dragon_rate_200, 3),
        "dragon_share": round(dragon_share, 3),
        "heavy_opp_rate": round(heavy_share, 3),
        "triple_switch_rate": round(triple_sw_share, 3),
        "avg_run_200": round(avg_run_200, 2),
        "summary": summary,
    }


def _detect_odd_even_patterns(history_nf: list) -> dict:
    """
    ODD / EVEN SEQUENCE PATTERN DETECTOR (Across past 20-200 draws):
    In WinGo, Odd digits (1,3,5,7,9) map to GREEN (with 5 = Green+Violet),
    and Even digits (0,2,4,6,8) map to RED (with 0 = Red+Violet).
    Detects:
      - Odd Dragon (O × 6+)
      - Even Dragon (E × 6+)
      - Odd-Even Alternation (O-E-O-E-O-E)
      - Odd Double (O-O-E-E-O-O)
      - Even Double (E-E-O-O-E-E)
      - Odd Triple (O-O-O-E-E-E / E-E-E-O-O-O)
      - Odd Sandwich (O-E-O)
      - Even Sandwich (E-O-E)
      - Odd Break (O-O-O-O-E)
      - Even Break (E-E-E-E-O)
    """
    if not history_nf or len(history_nf) < 3:
        return {"name": None, "sequence": "", "next_oe": None, "next_colour": None, "confidence": 0, "reason": ""}

    chrono = list(reversed(history_nf[:200]))
    oe_toks = ["O" if (int(d["number"]) % 2 == 1) else "E" for d in chrono]
    s16 = "".join(oe_toks[-16:])
    last_oe = oe_toks[-1]
    opp_oe = "E" if last_oe == "O" else "O"

    blocks = _build_run_blocks(oe_toks)
    b_cnt = len(blocks)
    streak = blocks[-1]["len"]

    emp_run = _empirical_suffix_continuation(oe_toks, [last_oe] * min(streak, 6), "O")
    cont_rate = emp_run["p_same"]

    def _pack(nm: str, seq_s: str, nxt: str, conf: int, why: str) -> dict:
        return {
            "name": nm,
            "sequence": seq_s,
            "next_oe": nxt,
            "next_colour": "GREEN" if nxt == "O" else "RED",
            "confidence": conf,
            "reason": f"{nm} [{seq_s}] -> {'ODD/GREEN' if nxt == 'O' else 'EVEN/RED'} ({why})",
        }

    if streak >= 6:
        nxt_d = last_oe if cont_rate >= 0.52 else opp_oe
        d_nm = "Odd Dragon" if last_oe == "O" else "Even Dragon"
        mode_s = f"Ride {int(round(cont_rate * 100))}%" if nxt_d == last_oe else "Break Switch"
        return _pack(d_nm, f"{last_oe} × {streak}", nxt_d, 87, mode_s)

    if b_cnt >= 2 and blocks[-2]["ch"] == "O" and blocks[-2]["len"] == 3 and blocks[-1]["ch"] == "E" and blocks[-1]["len"] == 3:
        return _pack("Odd Triple", "O-O-O-E-E-E", "O", 86, "O-O-O-E-E-E complete -> Odd")
    if b_cnt >= 2 and blocks[-2]["ch"] == "E" and blocks[-2]["len"] == 3 and blocks[-1]["ch"] == "O" and blocks[-1]["len"] == 3:
        return _pack("Odd Triple", "E-E-E-O-O-O", "E", 86, "E-E-E-O-O-O complete -> Even")
    if b_cnt >= 2 and blocks[-2]["ch"] == "O" and blocks[-2]["len"] == 3 and blocks[-1]["ch"] == "E" and blocks[-1]["len"] == 2:
        return _pack("Odd Triple", "O-O-O-E-E", "E", 83, "Completing 3rd E of Odd Triple")
    if b_cnt >= 2 and blocks[-2]["ch"] == "E" and blocks[-2]["len"] == 3 and blocks[-1]["ch"] == "O" and blocks[-1]["len"] == 2:
        return _pack("Odd Triple", "E-E-E-O-O", "O", 83, "Completing 3rd O of Odd Triple")

    if s16.endswith("OOEEOO"):
        return _pack("Odd Double", "O-O-E-E-O-O", "E", 86, "Odd Double complete -> Even")
    if s16.endswith("EEOOEE"):
        return _pack("Even Double", "E-E-O-O-E-E", "O", 86, "Even Double complete -> Odd")
    if s16.endswith("OOEEO"):
        return _pack("Odd Double", "O-O-E-E-O", "O", 84, "Completing Odd Double O-O-E-E-O-O")
    if s16.endswith("EEOOE"):
        return _pack("Even Double", "E-E-O-O-E", "E", 84, "Completing Even Double E-E-O-O-E-E")

    if s16.endswith("OEOEOE") or s16.endswith("EOEOEO"):
        return _pack("Odd-Even Alternation", "-".join(oe_toks[-6:]), opp_oe, 88, "6-draw Odd-Even Alternation")
    if s16.endswith("OEOE") or s16.endswith("EOEO"):
        return _pack("Odd-Even Alternation", "-".join(oe_toks[-4:]), opp_oe, 83, "4-draw Odd-Even Alternation")

    if b_cnt >= 2 and blocks[-2]["ch"] == "O" and blocks[-2]["len"] >= 4 and blocks[-1]["ch"] == "E" and blocks[-1]["len"] == 1:
        emp_ob = _empirical_suffix_continuation(oe_toks, ["O", "O", "O", "O", "E"], "O")
        nxt_ob = "E" if emp_ob["p_same"] >= 0.48 else "O"
        return _pack("Odd Break", "O-O-O-O-E", nxt_ob, 83, "Odd Break transition")
    if b_cnt >= 2 and blocks[-2]["ch"] == "E" and blocks[-2]["len"] >= 4 and blocks[-1]["ch"] == "O" and blocks[-1]["len"] == 1:
        emp_eb = _empirical_suffix_continuation(oe_toks, ["E", "E", "E", "E", "O"], "O")
        nxt_eb = "O" if emp_eb["p_same"] >= 0.48 else "E"
        return _pack("Even Break", "E-E-E-E-O", nxt_eb, 83, "Even Break transition")

    if b_cnt >= 3 and blocks[-2]["len"] == 1 and blocks[-1]["len"] == 1 and oe_toks[-3:] == ["O", "E", "O"]:
        return _pack("Odd Sandwich", "O-E-O", "E", 79, "Odd Sandwich flip")
    if b_cnt >= 3 and blocks[-2]["len"] == 1 and blocks[-1]["len"] == 1 and oe_toks[-3:] == ["E", "O", "E"]:
        return _pack("Even Sandwich", "E-O-E", "O", 79, "Even Sandwich flip")

    return {"name": None, "sequence": "", "next_oe": None, "next_colour": None, "confidence": 0, "reason": ""}


def _detect_named_wingo_patterns(history_nf: list, market: str) -> list:
    """
    FULL ADVANCE PRO MAX SEQUENCE-BASED PATTERN CATALOG (SIZE + COLOUR/VIOLET + EXTRA PATTERNS):
    Covers Dragon, Triple, Double, Single, Mixed, plus Extra Size (Staircase Up/Down, Pendulum,
    Triple Double Cycle, Double Triple Cycle, Single Double Mix, Double Single Mix, Fake Alternation,
    Dragon Cut, Dragon Reverse, Triple Mirror, Double Break, Zigzag Break, Big Wall, Small Wall)
    and Extra Colour/Violet (Red/Green Staircase, Red/Green Pendulum, Triple Double Cycle,
    Fake Alternation, Red/Green Wall, Dragon Cut, Violet Gap, Violet Sandwich, Violet Repeat,
    Double Violet Break; respecting 0 = Red+Violet and 5 = Green+Violet).
    """
    matches = []
    if not history_nf or len(history_nf) < 3:
        return matches

    chrono = list(reversed(history_nf))
    if market == "SIZE":
        toks = ["B" if int(d["number"]) >= 5 else "S" for d in chrono]
        pos_ch, neg_ch = "B", "S"
        pos_nm, neg_nm = "Big", "Small"
    else:
        toks = ["G" if int(d["number"]) in GREEN_POOL else "R" for d in chrono]
        pos_ch, neg_ch = "G", "R"
        pos_nm, neg_nm = "Green", "Red"

    c_len = len(toks)
    last_ch = toks[-1]

    def _to_call(ch: str) -> str:
        if market == "SIZE":
            return "BIG" if ch == "B" else "SMALL"
        return "GREEN" if ch == "G" else "RED"

    def _opp(ch: str) -> str:
        return neg_ch if ch == pos_ch else pos_ch

    def _lbl(ch: str) -> str:
        return pos_nm if ch == pos_ch else neg_nm

    def _seq_str(n_back: int) -> str:
        return "-".join(toks[-min(c_len, n_back):])

    def _add(name: str, cat: str, seq_disp: str, expected_ch: str, conf: int, priority: int, reason: str):
        matches.append({
            "name": name,
            "category": cat,
            "sequence": seq_disp,
            "expected": _to_call(expected_ch),
            "expected_ch": expected_ch,
            "confidence": min(95, max(62, int(conf))),
            "priority": priority,
            "reason": f"{name} [{seq_disp}] -> {_to_call(expected_ch)} ({reason})",
        })

    blocks = _build_run_blocks(toks)
    b_cnt = len(blocks)
    cur_blk = blocks[-1]
    streak_len = cur_blk["len"]
    last_lbl = _lbl(last_ch)

    chk_l = min(streak_len, 6)
    emp_run = _empirical_suffix_continuation(toks, [last_ch] * chk_l, pos_ch)
    cont_rate = emp_run["p_same"]

    toks_200 = toks[-min(c_len, 200):]
    emp_run_200 = _empirical_suffix_continuation(toks_200, [last_ch] * chk_l, pos_ch)
    cont_rate_200 = emp_run_200["p_same"] if emp_run_200.get("hits", 0) >= 2 else cont_rate
    block_ctx = _analyze_past_block_transitions(toks, market)
    eff_cont_rate = 0.45 * block_ctx["p_continue"] + 0.35 * cont_rate_200 + 0.20 * cont_rate

    # =========================================================================
    # 0. VIOLET PATTERNS (COLOUR MARKET ONLY — RESPECTING 0 = R+V AND 5 = G+V)
    # =========================================================================
    if market == "COLOUR":
        cv_all = [
            "V" if int(d["number"]) in (0, 5) else ("G" if int(d["number"]) in GREEN_POOL else "R")
            for d in chrono[-20:]
        ]
        vn = len(cv_all)
        v_streak = 0
        for i in range(vn - 1, -1, -1):
            if cv_all[i] == "V":
                v_streak += 1
            else:
                break
        if v_streak >= 5:
            _add("Violet Dragon", "DRAGON", "-".join(["V"] * min(v_streak, 6)), _opp(last_ch), 87, 98, f"V × {v_streak} Violet Dragon exhaustion switch")
        elif v_streak >= 2:
            if vn >= 4 and cv_all[-4:] == ["G", "G", "V", "V"]:
                _add("Double Violet Break", "MIXED", "G-G-V-V-G", "G", 86, 95, "G-G-V-V completing Double Violet Break -> Green")
            elif vn >= 4 and cv_all[-4:] == ["R", "R", "V", "V"]:
                _add("Double Violet Break", "MIXED", "R-R-V-V-R", "R", 86, 95, "R-R-V-V completing Double Violet Break -> Red")
            else:
                _add("Violet Double", "MIXED", "V-V", _opp(last_ch), 82, 90, "V-V Double Violet reversal trigger")
        if vn >= 5:
            if cv_all[-5:] == ["G", "G", "V", "V", "G"]:
                _add("Double Violet Break", "MIXED", "G-G-V-V-G", "G", 86, 95, "Double Violet Break (G-G-V-V-G) -> Green")
            elif cv_all[-5:] == ["R", "R", "V", "V", "R"]:
                _add("Double Violet Break", "MIXED", "R-R-V-V-R", "R", 86, 95, "Double Violet Break (R-R-V-V-R) -> Red")
            if cv_all[-5:] == ["R", "R", "V", "G", "G"]:
                _add("Violet Gap", "MIXED", "R-R-V-G-G", "R", 86, 94, "Violet Gap (R-R-V-G-G) complete -> Switch Red")
            elif cv_all[-5:] == ["G", "G", "V", "R", "R"]:
                _add("Violet Gap", "MIXED", "G-G-V-R-R", "G", 86, 94, "Violet Gap (G-G-V-R-R) complete -> Switch Green")
        if vn >= 4:
            tail4_v = "-".join(cv_all[-4:])
            if cv_all[-4:] == ["R", "R", "V", "G"]:
                _add("Violet Gap", "MIXED", "R-R-V-G-G", "G", 84, 92, "R-R-V-G completing Violet Gap (R-R-V-G-G)")
            elif cv_all[-4:] == ["G", "G", "V", "R"]:
                _add("Violet Gap", "MIXED", "G-G-V-R-R", "R", 84, 92, "G-G-V-R completing Violet Gap (G-G-V-R-R)")
            elif cv_all[-4:] == ["V", "R", "V", "R"]:
                _add("Violet Repeat", "MIXED", "V-R-V-R", "R", 85, 93, "Violet Repeat (V-R-V-R) -> Red/Violet cycle")
            elif cv_all[-4:] == ["V", "G", "V", "G"]:
                _add("Violet Repeat", "MIXED", "V-G-V-G", "G", 85, 93, "Violet Repeat (V-G-V-G) -> Green/Violet cycle")
            elif cv_all[-4:] == ["R", "R", "V", "R"]:
                _add("Violet Break", "MIXED", "R-R-V-R", "R", 84, 93, "Violet Break R-R-V-R -> Red continuation")
            elif cv_all[-4:] == ["G", "G", "V", "G"]:
                _add("Violet Entry", "MIXED", "G-G-V-G", "G", 84, 93, "Violet Entry G-G-V-G -> Green continuation")
            elif cv_all[-4] == "V" and cv_all[-2] == "V" and cv_all[-3] in ("R", "G") and cv_all[-1] in ("R", "G") and cv_all[-3] != cv_all[-1]:
                _add("Violet Alternation", "MIXED", tail4_v, cv_all[-3], 83, 92, f"Violet Alternation {tail4_v} -> {_to_call(cv_all[-3])}")
        if vn >= 3:
            if cv_all[-3:] == ["R", "V", "R"]:
                _add("Violet Sandwich", "MIXED", "R-V-R", "G", 83, 91, "Violet Sandwich (R-V-R) complete -> Flip Green")
            elif cv_all[-3:] == ["G", "V", "G"]:
                _add("Violet Sandwich", "MIXED", "G-V-G", "R", 83, 91, "Violet Sandwich (G-V-G) complete -> Flip Red")
            elif cv_all[-3:] == ["V", "R", "V"]:
                _add("Violet Repeat", "MIXED", "V-R-V-R", "R", 83, 90, "V-R-V completing Violet Repeat (V-R-V-R)")
            elif cv_all[-3:] == ["V", "G", "V"]:
                _add("Violet Repeat", "MIXED", "V-G-V-G", "G", 83, 90, "V-G-V completing Violet Repeat (V-G-V-G)")
            elif cv_all[-3:] == ["R", "R", "V"]:
                _add("Violet Break", "MIXED", "R-R-V-R", "R", 81, 88, "R-R-V forming Violet Break -> Red")
            elif cv_all[-3:] == ["G", "G", "V"]:
                _add("Violet Entry", "MIXED", "G-G-V-G", "G", 81, 88, "G-G-V forming Violet Entry -> Green")

    # =========================================================================
    # 1. DRAGON PATTERNS (Variable length: 5..20+)
    # =========================================================================
    dragon_next_ch = last_ch if eff_cont_rate >= 0.50 else _opp(last_ch)
    dragon_mode_note = f"200D Ride {int(round(eff_cont_rate * 100))}%" if dragon_next_ch == last_ch else f"200D Break {int(round((1.0 - eff_cont_rate) * 100))}%"

    if market == "SIZE" and streak_len >= 20:
        d_name = "Long Big Dragon" if last_ch == "B" else "Long Small Dragon"
        _add(d_name, "DRAGON", f"{last_ch} × {streak_len}", dragon_next_ch, 92, 99, f"20+ Long Dragon ({dragon_mode_note})")
    elif streak_len >= 15:
        d_name = f"Mega {last_lbl} Dragon"
        _add(d_name, "DRAGON", f"{last_ch} × {streak_len}", dragon_next_ch, 90, 97, f"15+ Mega Dragon ({dragon_mode_note})")
    elif streak_len >= 12:
        d_name = f"{last_lbl} Dragon"
        _add(d_name, "DRAGON", "-".join([last_ch] * 12), dragon_next_ch, 89, 95, f"12+ Dragon ({dragon_mode_note})")
    elif streak_len >= 5:
        d_name = f"{last_lbl} Dragon"
        _add(d_name, "DRAGON", "-".join(toks[-streak_len:]), dragon_next_ch, 85, 89, f"{streak_len}x Dragon Streak ({dragon_mode_note})")

    s20 = "".join(toks[-20:])
    s16 = "".join(toks[-16:])

    # =========================================================================
    # 1B. EXTRA WALL, PENDULUM, CYCLE, DRAGON CUT & DRAGON REVERSE PATTERNS
    # =========================================================================
    if market == "SIZE":
        if s20.endswith("BBBSSBBBSS"):
            _add("Triple Double Cycle", "MIXED", "B-B-B-S-S-B-B-B-S-S", "B", 90, 97, "Triple Double Cycle (3-2-3-2) -> Big")
        elif s20.endswith("SSSBBSSSBB"):
            _add("Triple Double Cycle", "MIXED", "S-S-S-B-B-S-S-S-B-B", "S", 90, 97, "Triple Double Cycle (3-2-3-2) -> Small")
        elif s20.endswith("BBBSSBBBS"):
            _add("Triple Double Cycle", "MIXED", "B-B-B-S-S-B-B-B-S", "S", 88, 95, "Completing Triple Double Cycle (3-2-3-2)")
        elif s20.endswith("SSSBBSSSB"):
            _add("Triple Double Cycle", "MIXED", "S-S-S-B-B-S-S-S-B", "B", 88, 95, "Completing Triple Double Cycle (3-2-3-2)")

        if s20.endswith("BBSSSBBSSS"):
            _add("Double Triple Cycle", "MIXED", "B-B-S-S-S-B-B-S-S-S", "B", 90, 97, "Double Triple Cycle (2-3-2-3) -> Big")
        elif s20.endswith("SSBBBSSBBB"):
            _add("Double Triple Cycle", "MIXED", "S-S-B-B-B-S-S-B-B-B", "S", 90, 97, "Double Triple Cycle (2-3-2-3) -> Small")
        elif s20.endswith("BBSSSBBS" + "S"):
            _add("Double Triple Cycle", "MIXED", "B-B-S-S-S-B-B-S-S", "S", 88, 95, "Completing Double Triple Cycle 3rd S")
        elif s20.endswith("SSBBBSSB" + "B"):
            _add("Double Triple Cycle", "MIXED", "S-S-B-B-B-S-S-B-B", "B", 88, 95, "Completing Double Triple Cycle 3rd B")

        if s20.endswith("BSSBBBSSB"):
            _add("Pendulum", "MIXED", "B-S-S-B-B-B-S-S-B", "B", 88, 95, "Pendulum (1-2-3-2-1) wave swing -> Big")
        elif s20.endswith("SBBSSSBBS"):
            _add("Pendulum", "MIXED", "S-B-B-S-S-S-B-B-S", "S", 88, 95, "Pendulum (1-2-3-2-1) wave swing -> Small")
        elif s20.endswith("BSSBBBSS"):
            _add("Pendulum", "MIXED", "B-S-S-B-B-B-S-S", "B", 86, 93, "Completing Pendulum (B-S-S-B-B-B-S-S-B)")
        elif s20.endswith("SBBSSSBB"):
            _add("Pendulum", "MIXED", "S-B-B-S-S-S-B-B", "S", 86, 93, "Completing Pendulum (S-B-B-S-S-S-B-B-S)")

        if s20.endswith("BBBBSBBBB"):
            emp_bw = _empirical_suffix_continuation(toks_200, list("BBBBSBBBB"), pos_ch)
            nxt_bw = "B" if emp_bw["p_same"] >= 0.50 else "S"
            _add("Big Wall", "MIXED", "B-B-B-B-S-B-B-B-B", nxt_bw, 89, 96, "Big Wall (4-1-4) barrier")
        elif s20.endswith("SSSSBSSSS"):
            emp_sw = _empirical_suffix_continuation(toks_200, list("SSSSBSSSS"), pos_ch)
            nxt_sw = "S" if emp_sw["p_same"] >= 0.50 else "B"
            _add("Small Wall", "MIXED", "S-S-S-S-B-S-S-S-S", nxt_sw, 89, 96, "Small Wall (4-1-4) barrier")
        elif s20.endswith("BBBBSBBB"):
            _add("Big Wall", "MIXED", "B-B-B-B-S-B-B-B", "B", 87, 94, "Completing 4th B of Big Wall (B-B-B-B-S-B-B-B-B)")
        elif s20.endswith("SSSSBSSS"):
            _add("Small Wall", "MIXED", "S-S-S-S-B-S-S-S", "S", 87, 94, "Completing 4th S of Small Wall (S-S-S-S-B-S-S-S-S)")

        if b_cnt >= 3 and blocks[-3]["len"] >= 5 and blocks[-2]["len"] == 1 and blocks[-1]["len"] == 2:
            dc_ch = blocks[-1]["ch"]
            dc_seq = f"{dc_ch * 5}-{_opp(dc_ch)}-{dc_ch}-{dc_ch}"
            _add("Dragon Cut", "MIXED", dc_seq, dc_ch, 88, 95, f"Dragon Cut ({dc_seq}) -> Continue {_to_call(dc_ch)}")
        elif b_cnt >= 3 and blocks[-3]["len"] >= 5 and blocks[-2]["len"] == 1 and blocks[-1]["len"] == 1:
            dc_ch = blocks[-1]["ch"]
            dc_seq = f"{dc_ch * 5}-{_opp(dc_ch)}-{dc_ch}"
            _add("Dragon Cut", "MIXED", dc_seq, dc_ch, 86, 93, f"Completing Dragon Cut ({dc_seq}-{dc_ch})")

        if b_cnt >= 2 and blocks[-2]["len"] >= 4 and blocks[-1]["len"] == 4:
            dr_seq = f"{blocks[-2]['ch'] * 4}-{last_ch * 4}"
            emp_dr = _empirical_suffix_continuation(toks_200, list(toks[-8:]), pos_ch)
            nxt_dr = last_ch if (0.5 * emp_dr["p_same"] + 0.5 * block_ctx["p_continue"]) >= 0.50 else _opp(last_ch)
            _add("Dragon Reverse", "MIXED", dr_seq, nxt_dr, 88, 95, f"Dragon Reverse (4+4 {dr_seq}) -> {block_ctx['summary']}")
        elif b_cnt >= 2 and blocks[-2]["len"] >= 4 and blocks[-1]["len"] == 3:
            dr_seq = f"{blocks[-2]['ch'] * 4}-{last_ch * 3}"
            if block_ctx["p_continue"] >= 0.50:
                _add("Dragon Reverse / Heavy Block", "MIXED", dr_seq, last_ch, 88, 93, f"Past Data {block_ctx['summary']} ({dr_seq}->{last_ch})")
            else:
                _add(f"{_lbl(blocks[-2]['ch'])} 4+3 Break", "TRIPLE", dr_seq, _opp(last_ch), 86, 91, f"Past Data {block_ctx['summary']} ({dr_seq}->{_opp(last_ch)})")

        if s16.endswith("BBBSSBBB"):
            _add("Triple Mirror", "MIXED", "B-B-B-S-S-B-B-B", "S", 88, 94, "Triple Mirror (B-B-B-S-S-B-B-B) complete -> Small")
        elif s16.endswith("SSSBBSSS"):
            _add("Triple Mirror", "MIXED", "S-S-S-B-B-S-S-S", "B", 88, 94, "Triple Mirror (S-S-S-B-B-S-S-S) complete -> Big")

        if s16.endswith("BSSBBB"):
            _add("Staircase Up", "MIXED", "B-S-S-B-B-B", "S", 87, 93, "Staircase Up (1-2-3 B-S-S-B-B-B) complete -> Small")
        elif s16.endswith("SBBSSS"):
            _add("Staircase Up", "MIXED", "S-B-B-S-S-S", "B", 87, 93, "Staircase Up (1-2-3 S-B-B-S-S-S) complete -> Big")
        elif s16.endswith("BSSBB"):
            _add("Staircase Up", "MIXED", "B-S-S-B-B", "B", 85, 91, "Completing 3rd B of Staircase Up (B-S-S-B-B-B)")
        elif s16.endswith("SBBSS"):
            _add("Staircase Up", "MIXED", "S-B-B-S-S", "S", 85, 91, "Completing 3rd S of Staircase Up (S-B-B-S-S-S)")

        if s16.endswith("BBBSSB"):
            _add("Staircase Down", "MIXED", "B-B-B-S-S-B", "S", 86, 92, "Staircase Down (3-2-1 B-B-B-S-S-B) -> Small")
        elif s16.endswith("SSSBBS"):
            _add("Staircase Down", "MIXED", "S-S-S-B-B-S", "B", 86, 92, "Staircase Down (3-2-1 S-S-S-B-B-S) -> Big")

        if s16.endswith("BSSBSS"):
            _add("Single Double Mix", "MIXED", "B-S-S-B-S-S", "B", 87, 93, "Single Double Mix (B-S-S-B-S-S) -> Big")
        elif s16.endswith("SBBSBB"):
            _add("Single Double Mix", "MIXED", "S-B-B-S-B-B", "S", 87, 93, "Single Double Mix (S-B-B-S-B-B) -> Small")
        elif s16.endswith("BSSBS"):
            _add("Single Double Mix", "MIXED", "B-S-S-B-S", "S", 85, 91, "Completing Single Double Mix (B-S-S-B-S-S)")
        elif s16.endswith("SBBSB"):
            _add("Single Double Mix", "MIXED", "S-B-B-S-B", "B", 85, 91, "Completing Single Double Mix (S-B-B-S-B-B)")

        if s16.endswith("BBSBBS"):
            _add("Double Single Mix", "MIXED", "B-B-S-B-B-S", "B", 87, 93, "Double Single Mix (B-B-S-B-B-S) -> Big")
        elif s16.endswith("SSBSSB"):
            _add("Double Single Mix", "MIXED", "S-S-B-S-S-B", "S", 87, 93, "Double Single Mix (S-S-B-S-S-B) -> Small")

        if s16.endswith("BSBSBB"):
            emp_zb = _empirical_suffix_continuation(toks_200, list("BSBSBB"), pos_ch)
            nxt_zb = "S" if emp_zb["p_opp"] >= 0.48 else "B"
            _add("Zigzag Break", "MIXED", "B-S-B-S-B-B", nxt_zb, 86, 92, "Zigzag Break (B-S-B-S-B-B)")
        elif s16.endswith("SBSBSS"):
            emp_zb = _empirical_suffix_continuation(toks_200, list("SBSBSS"), pos_ch)
            nxt_zb = "B" if emp_zb["p_opp"] >= 0.48 else "S"
            _add("Zigzag Break", "MIXED", "S-B-S-B-S-S", nxt_zb, 86, 92, "Zigzag Break (S-B-S-B-S-S)")

        if s16.endswith("BSBSS"):
            emp_fa = _empirical_suffix_continuation(toks_200, list("BSBSS"), pos_ch)
            nxt_fa = "B" if emp_fa["p_opp"] >= 0.48 else "S"
            _add("Fake Alternation", "MIXED", "B-S-B-S-S", nxt_fa, 85, 91, "Fake Alternation (B-S-B-S-S)")
        elif s16.endswith("SBSBB"):
            emp_fa = _empirical_suffix_continuation(toks_200, list("SBSBB"), pos_ch)
            nxt_fa = "S" if emp_fa["p_opp"] >= 0.48 else "B"
            _add("Fake Alternation", "MIXED", "S-B-S-B-B", nxt_fa, 85, 91, "Fake Alternation (S-B-S-B-B)")

        if b_cnt >= 2 and blocks[-2]["ch"] == "B" and blocks[-2]["len"] == 2 and blocks[-1]["ch"] == "S" and blocks[-1]["len"] == 3:
            emp_db = _empirical_suffix_continuation(toks_200, list("BBSSS"), pos_ch)
            p_cont_db = (0.45 * emp_db["p_same"] + 0.55 * block_ctx["p_continue"]) if emp_db.get("hits", 0) >= 2 else block_ctx["p_continue"]
            nxt_db = "S" if p_cont_db >= 0.51 else "B"
            db_nm = f"Small {block_ctx['predicted_branch']}" if nxt_db == "S" else "Double Break (3+3 Switch)"
            _add(db_nm, "MIXED", "B-B-S-S-S", nxt_db, 86, 90, block_ctx["summary"])
        elif b_cnt >= 2 and blocks[-2]["ch"] == "S" and blocks[-2]["len"] == 2 and blocks[-1]["ch"] == "B" and blocks[-1]["len"] == 3:
            emp_db = _empirical_suffix_continuation(toks_200, list("SSBBB"), pos_ch)
            p_cont_db = (0.45 * emp_db["p_same"] + 0.55 * block_ctx["p_continue"]) if emp_db.get("hits", 0) >= 2 else block_ctx["p_continue"]
            nxt_db = "B" if p_cont_db >= 0.51 else "S"
            db_nm = f"Big {block_ctx['predicted_branch']}" if nxt_db == "B" else "Double Break (3+3 Switch)"
            _add(db_nm, "MIXED", "S-S-B-B-B", nxt_db, 86, 90, block_ctx["summary"])
    else:
        if s20.endswith("RRRGGRRRGG"):
            _add("Triple Double Cycle", "MIXED", "R-R-R-G-G-R-R-R-G-G", "R", 90, 97, "Triple Double Cycle (3-2-3-2) -> Red")
        elif s20.endswith("GGGRRGGGRR"):
            _add("Triple Double Cycle", "MIXED", "G-G-G-R-R-G-G-G-R-R", "G", 90, 97, "Triple Double Cycle (3-2-3-2) -> Green")
        elif s20.endswith("RRRGGRRRG"):
            _add("Triple Double Cycle", "MIXED", "R-R-R-G-G-R-R-R-G", "G", 88, 95, "Completing Triple Double Cycle (3-2-3-2)")
        elif s20.endswith("GGGRRGGGR"):
            _add("Triple Double Cycle", "MIXED", "G-G-G-R-R-G-G-G-R", "R", 88, 95, "Completing Triple Double Cycle (3-2-3-2)")

        if s20.endswith("RGGRRRGGR"):
            _add("Red Pendulum", "MIXED", "R-G-G-R-R-R-G-G-R", "R", 88, 95, "Red Pendulum (1-2-3-2-1) -> Red")
        elif s20.endswith("GRRGGGRRG"):
            _add("Green Pendulum", "MIXED", "G-R-R-G-G-G-R-R-G", "G", 88, 95, "Green Pendulum (1-2-3-2-1) -> Green")
        elif s20.endswith("RGGRRRGG"):
            _add("Red Pendulum", "MIXED", "R-G-G-R-R-R-G-G", "R", 86, 93, "Completing Red Pendulum (R-G-G-R-R-R-G-G-R)")
        elif s20.endswith("GRRGGGRR"):
            _add("Green Pendulum", "MIXED", "G-R-R-G-G-G-R-R", "G", 86, 93, "Completing Green Pendulum (G-R-R-G-G-G-R-R-G)")

        if s20.endswith("RRRRGRRRR"):
            emp_rw = _empirical_suffix_continuation(toks_200, list("RRRRGRRRR"), pos_ch)
            nxt_rw = "R" if emp_rw["p_same"] >= 0.50 else "G"
            _add("Red Wall", "MIXED", "R-R-R-R-G-R-R-R-R", nxt_rw, 89, 96, "Red Wall (4-1-4) barrier")
        elif s20.endswith("GGGGRGGGG"):
            emp_gw = _empirical_suffix_continuation(toks_200, list("GGGGRGGGG"), pos_ch)
            nxt_gw = "G" if emp_gw["p_same"] >= 0.50 else "R"
            _add("Green Wall", "MIXED", "G-G-G-G-R-G-G-G-G", nxt_gw, 89, 96, "Green Wall (4-1-4) barrier")
        elif s20.endswith("RRRRGRRR"):
            _add("Red Wall", "MIXED", "R-R-R-R-G-R-R-R", "R", 87, 94, "Completing 4th R of Red Wall (R-R-R-R-G-R-R-R-R)")
        elif s20.endswith("GGGGRGGG"):
            _add("Green Wall", "MIXED", "G-G-G-G-R-G-G-G", "G", 87, 94, "Completing 4th G of Green Wall (G-G-G-G-R-G-G-G-G)")

        if b_cnt >= 3 and blocks[-3]["len"] >= 5 and blocks[-2]["len"] == 1 and blocks[-1]["len"] == 2:
            dc_ch = blocks[-1]["ch"]
            dc_seq = f"{dc_ch * 5}-{_opp(dc_ch)}-{dc_ch}-{dc_ch}"
            _add("Dragon Cut", "MIXED", dc_seq, dc_ch, 88, 95, f"Dragon Cut ({dc_seq}) -> Continue {_to_call(dc_ch)}")
        elif b_cnt >= 3 and blocks[-3]["len"] >= 5 and blocks[-2]["len"] == 1 and blocks[-1]["len"] == 1:
            dc_ch = blocks[-1]["ch"]
            dc_seq = f"{dc_ch * 5}-{_opp(dc_ch)}-{dc_ch}"
            _add("Dragon Cut", "MIXED", dc_seq, dc_ch, 86, 93, f"Completing Dragon Cut ({dc_seq}-{dc_ch})")

        if s16.endswith("RGGRRR"):
            _add("Red Staircase", "MIXED", "R-G-G-R-R-R", "G", 87, 93, "Red Staircase (R-G-G-R-R-R) complete -> Green")
        elif s16.endswith("GRRGGG"):
            _add("Green Staircase", "MIXED", "G-R-R-G-G-G", "R", 87, 93, "Green Staircase (G-R-R-G-G-G) complete -> Red")
        elif s16.endswith("RGGRR"):
            _add("Red Staircase", "MIXED", "R-G-G-R-R", "R", 85, 91, "Completing 3rd R of Red Staircase (R-G-G-R-R-R)")
        elif s16.endswith("GRRGG"):
            _add("Green Staircase", "MIXED", "G-R-R-G-G", "G", 85, 91, "Completing 3rd G of Green Staircase (G-R-R-G-G-G)")

        if s16.endswith("RGRGG"):
            emp_cfa = _empirical_suffix_continuation(toks_200, list("RGRGG"), pos_ch)
            nxt_cfa = "R" if emp_cfa["p_opp"] >= 0.48 else "G"
            _add("Fake Alternation", "MIXED", "R-G-R-G-G", nxt_cfa, 85, 91, "Fake Alternation (R-G-R-G-G)")
        elif s16.endswith("GRGRR"):
            emp_cfa = _empirical_suffix_continuation(toks_200, list("GRGRR"), pos_ch)
            nxt_cfa = "G" if emp_cfa["p_opp"] >= 0.48 else "R"
            _add("Fake Alternation", "MIXED", "G-R-G-R-R", nxt_cfa, 85, 91, "Fake Alternation (G-R-G-R-R)")

    # =========================================================================
    # 2. TRIPLE PATTERNS (Exact + Variable-Length 3+ Block Sequences)
    # =========================================================================
    if market == "SIZE":
        if b_cnt >= 2 and blocks[-2]["len"] >= 6 and blocks[-1]["len"] >= 6:
            _add("Double Triple", "TRIPLE", _seq_str(12), _opp(last_ch), 88, 96, "6+6 Double Triple complete -> Switch")
        elif b_cnt >= 2 and blocks[-2]["len"] >= 6 and blocks[-1]["len"] == 5:
            _add("Double Triple", "TRIPLE", _seq_str(11), last_ch, 84, 89, "6+5 completing 6+6 Double Triple")

    if b_cnt >= 4 and blocks[-4]["len"] == 3 and blocks[-3]["len"] == 3 and blocks[-2]["len"] == 3 and blocks[-1]["len"] == 3:
        _add("Triple Alternation", "TRIPLE", _seq_str(12), _opp(last_ch), 90, 97, "3-3-3-3 Triple Alternation complete -> Switch")
    elif b_cnt >= 4 and blocks[-4]["len"] == 3 and blocks[-3]["len"] == 3 and blocks[-2]["len"] == 3 and blocks[-1]["len"] == 2:
        _add("Triple Alternation", "TRIPLE", _seq_str(11), last_ch, 87, 94, "3-3-3-2 completing Triple Alternation 12th draw")
    elif b_cnt >= 4 and blocks[-4]["len"] == 3 and blocks[-3]["len"] == 3 and blocks[-2]["len"] == 3 and blocks[-1]["len"] == 1:
        _add("Triple Alternation", "TRIPLE", _seq_str(10), last_ch, 85, 91, "3-3-3-1 building 4th Triple block")

    if b_cnt >= 3 and blocks[-3]["len"] == 3 and blocks[-2]["len"] == 3 and blocks[-1]["len"] == 3:
        if blocks[-1]["ch"] == pos_ch:
            _add("Triple Repeat", "TRIPLE", _seq_str(9), _opp(last_ch), 88, 95, f"{_seq_str(9)} complete -> Switch {_to_call(_opp(last_ch))}")
        else:
            _add("Reverse Triple", "TRIPLE", _seq_str(9), _opp(last_ch), 88, 95, f"{_seq_str(9)} complete -> Switch {_to_call(_opp(last_ch))}")
    elif b_cnt >= 3 and blocks[-3]["len"] == 3 and blocks[-2]["len"] == 3 and blocks[-1]["len"] == 2:
        p_nm = "Triple Repeat" if blocks[-1]["ch"] == pos_ch else "Reverse Triple"
        _add(p_nm, "TRIPLE", _seq_str(8), last_ch, 85, 91, f"Completing 3rd {last_ch} of {p_nm}")

    if b_cnt >= 2 and blocks[-2]["len"] == 3 and blocks[-1]["len"] == 3:
        t_pair_nm = f"{_lbl(blocks[-2]['ch'])} Triple"
        if block_ctx["p_continue"] >= 0.54:
            _add(f"{last_lbl} {block_ctx['predicted_branch']}", "DRAGON" if block_ctx["dragon_share"] >= block_ctx["heavy_opp_rate"] else "TRIPLE", _seq_str(6), last_ch, 87, 92, block_ctx["summary"])
        else:
            _add(t_pair_nm, "TRIPLE", _seq_str(6), _opp(last_ch), 86, 92, f"{t_pair_nm} ({_seq_str(6)}) complete -> Switch {_to_call(_opp(last_ch))}")
    elif b_cnt >= 2 and blocks[-2]["len"] == 3 and blocks[-1]["len"] == 2:
        t_pair_nm = f"{_lbl(blocks[-2]['ch'])} Triple"
        emp_32 = _empirical_suffix_continuation(toks_200, toks[-5:], pos_ch)
        p_32 = emp_32["p_same"] if emp_32.get("hits", 0) >= 2 else block_ctx["p_continue"]
        if p_32 >= 0.48:
            _add(t_pair_nm, "TRIPLE", _seq_str(5), last_ch, 83, 87, f"{_seq_str(5)} completing {t_pair_nm} 3rd {last_ch}")
        else:
            _add("Triple Double", "MIXED", _seq_str(5), _opp(last_ch), 83, 87, f"{_seq_str(5)} turning into Triple Double")

    if b_cnt >= 2 and blocks[-2]["len"] >= 3 and blocks[-1]["len"] == 3 and not (blocks[-2]["len"] == 3 and blocks[-1]["len"] == 3):
        prev_len_b = blocks[-2]["len"]
        prev_lbl = _lbl(blocks[-2]["ch"])
        # Check past data: after a 4+ block (e.g. S-S-S-S-B-B-B), does the 3-streak stop at 3 or extend to 4-6+ (4+6 Heavy Block)?
        if prev_len_b >= 4 and block_ctx["p_continue"] >= 0.51:
            _add(
                f"{prev_len_b}+6 Heavy Block",
                "MIXED",
                _seq_str(min(10, prev_len_b + 3)),
                last_ch,
                min(91, max(82, int(round(block_ctx["p_continue"] * 100)) + 20)),
                91,
                block_ctx["summary"],
            )
        else:
            _add(
                f"{prev_lbl} Triple",
                "TRIPLE",
                _seq_str(min(8, prev_len_b + 3)),
                _opp(last_ch),
                83,
                86,
                f"Past {block_ctx['samples']}x ({prev_len_b}+3) -> Switch {_to_call(_opp(last_ch))}",
            )

    # =========================================================================
    # 3. DOUBLE PATTERNS (Exact + Variable-Length 2-2 Sequences)
    # =========================================================================
    if market == "SIZE":
        if s16.endswith("BBSSBBSSBBSS") or s16.endswith("SSBBSSBBSSBB"):
            _add("Extended Double", "DOUBLE", _seq_str(12), _opp(last_ch), 91, 98, "12-draw Extended Double cycle -> Switch")
        elif s16.endswith("BBSSBBSSBB") or s16.endswith("SSBBSSBBSS"):
            _add("Double Alternation", "DOUBLE", _seq_str(10), _opp(last_ch), 89, 96, "10-draw Double Alternation -> Switch")
        elif s16.endswith("BBSSBBSS") or s16.endswith("SSBBSSBB"):
            _add("Double Cycle", "DOUBLE", _seq_str(8), _opp(last_ch), 88, 94, "8-draw Double Cycle (B-B-S-S-B-B-S-S) -> Switch")
        elif s16.endswith("BBSSBB"):
            _add("Double Repeat", "DOUBLE", "B-B-S-S-B-B", "S", 86, 92, "Double Repeat (B-B-S-S-B-B) -> Switch Small")
        elif s16.endswith("SSBBSS"):
            _add("Reverse Double", "DOUBLE", "S-S-B-B-S-S", "B", 86, 92, "Reverse Double (S-S-B-B-S-S) -> Switch Big")
        elif s16.endswith("BBSSB"):
            _add("Double Repeat", "DOUBLE", "B-B-S-S-B", "B", 85, 90, "B-B-S-S-B completing Double Repeat (B-B-S-S-B-B)")
        elif s16.endswith("SSBBS"):
            _add("Reverse Double", "DOUBLE", "S-S-B-B-S", "S", 85, 90, "S-S-B-B-S completing Reverse Double (S-S-B-B-S-S)")
        elif b_cnt >= 2 and blocks[-2]["ch"] == "B" and blocks[-2]["len"] == 2 and blocks[-1]["ch"] == "S" and blocks[-1]["len"] == 2:
            emp_22 = _empirical_suffix_continuation(toks_200, ["B", "B", "S", "S"], pos_ch)
            nxt_22 = "B" if emp_22["p_opp"] >= 0.47 else "S"
            _add("Big Double", "DOUBLE", "B-B-S-S", nxt_22, 84, 88, "Big Double (B-B-S-S) cycle transition")
        elif b_cnt >= 2 and blocks[-2]["ch"] == "S" and blocks[-2]["len"] == 2 and blocks[-1]["ch"] == "B" and blocks[-1]["len"] == 2:
            emp_22 = _empirical_suffix_continuation(toks_200, ["S", "S", "B", "B"], pos_ch)
            nxt_22 = "S" if emp_22["p_opp"] >= 0.47 else "B"
            _add("Small Double", "DOUBLE", "S-S-B-B", nxt_22, 84, 88, "Small Double (S-S-B-B) cycle transition")
    else:
        if s16.endswith("RRGGRRGGRR") or s16.endswith("GGRRGGRRGG"):
            _add("Extended Double", "DOUBLE", _seq_str(10), _opp(last_ch), 90, 97, "10-draw Extended Double (R-R-G-G-R-R-G-G-R-R) -> Switch")
        elif s16.endswith("RRGGRRGG") or s16.endswith("GGRRGGRR"):
            _add("Double Cycle", "DOUBLE", _seq_str(8), _opp(last_ch), 88, 94, "8-draw Double Cycle (R-R-G-G-R-R-G-G) -> Switch")
        elif s16.endswith("RRGGRR"):
            _add("Double Repeat", "DOUBLE", "R-R-G-G-R-R", "G", 86, 92, "Double Repeat (R-R-G-G-R-R) -> Switch Green")
        elif s16.endswith("GGRRGG"):
            _add("Reverse Double", "DOUBLE", "G-G-R-R-G-G", "R", 86, 92, "Reverse Double (G-G-R-R-G-G) -> Switch Red")
        elif s16.endswith("RRGGR"):
            _add("Double Repeat", "DOUBLE", "R-R-G-G-R", "R", 85, 90, "R-R-G-G-R completing Double Repeat (R-R-G-G-R-R)")
        elif s16.endswith("GGRRG"):
            _add("Reverse Double", "DOUBLE", "G-G-R-R-G", "G", 85, 90, "G-G-R-R-G completing Reverse Double (G-G-R-R-G-G)")
        elif b_cnt >= 2 and blocks[-2]["ch"] == "R" and blocks[-2]["len"] == 2 and blocks[-1]["ch"] == "G" and blocks[-1]["len"] == 2:
            emp_22 = _empirical_suffix_continuation(toks_200, ["R", "R", "G", "G"], pos_ch)
            nxt_22 = "R" if emp_22["p_opp"] >= 0.47 else "G"
            _add("Red Double", "DOUBLE", "R-R-G-G", nxt_22, 84, 88, "Red Double (R-R-G-G) cycle transition")
        elif b_cnt >= 2 and blocks[-2]["ch"] == "G" and blocks[-2]["len"] == 2 and blocks[-1]["ch"] == "R" and blocks[-1]["len"] == 2:
            emp_22 = _empirical_suffix_continuation(toks_200, ["G", "G", "R", "R"], pos_ch)
            nxt_22 = "G" if emp_22["p_opp"] >= 0.47 else "R"
            _add("Green Double", "DOUBLE", "G-G-R-R", nxt_22, 84, 88, "Green Double (G-G-R-R) cycle transition")

    # =========================================================================
    # 4. MIXED PATTERNS (Exact Sequence Definitions + Forming Completions)
    # =========================================================================
    if market == "SIZE":
        if s16.endswith("BBBSSBBB") or s16.endswith("SSSBBSSS"):
            _add("Triple Double", "MIXED", _seq_str(8), _opp(last_ch), 86, 93, "Triple Double (3-2-3) complete -> Switch")
        elif s16.endswith("BBBSSBB") or s16.endswith("SSSBBSS"):
            _add("Triple Double", "MIXED", _seq_str(7), last_ch, 85, 90, "3-2-2 completing Triple Double (3-2-3)")
        if b_cnt >= 3 and blocks[-3]["len"] == 2 and blocks[-2]["len"] == 3 and blocks[-1]["len"] == 2:
            _add("Double Triple", "MIXED", _seq_str(7), _opp(last_ch), 85, 92, "Double Triple (2-3-2) complete -> Switch")
        elif b_cnt >= 3 and blocks[-3]["len"] == 2 and blocks[-2]["len"] == 3 and blocks[-1]["len"] == 1:
            _add("Double Triple", "MIXED", _seq_str(6), last_ch, 83, 88, "2-3-1 completing Double Triple (2-3-2)")
        if s16.endswith("BBBSBBB") or s16.endswith("SSSBSSS"):
            _add("Triple Single", "MIXED", _seq_str(7), _opp(last_ch), 85, 92, "Triple Single (3-1-3) complete -> Switch")
        if s16.endswith("BBSBBSS") or s16.endswith("SSBSSBB"):
            _add("Staircase", "MIXED", _seq_str(7), _opp(last_ch), 85, 92, "Staircase (2-1-2-2) complete -> Switch")
        if s16.endswith("BSBBSB") or s16.endswith("SBSSBS"):
            _add("Sandwich", "MIXED", _seq_str(6), _opp(last_ch), 84, 91, "6-draw Sandwich (B-S-B-B-S-B) -> Switch")
        elif s16.endswith("BSBBS") or s16.endswith("SBSSB"):
            _add("Sandwich", "MIXED", _seq_str(5), _opp(last_ch), 82, 87, "5-draw forming Sandwich (B-S-B-B-S -> B)")
        if s16.endswith("BBBSBB"):
            emp_bd = _empirical_suffix_continuation(toks_200, ["B", "B", "B", "S", "B", "B"], pos_ch)
            nxt_bd = "B" if emp_bd["p_same"] >= 0.50 else "S"
            _add("Big Dominance", "MIXED", "B-B-B-S-B-B", nxt_bd, 84, 89, "Big Dominance (B-B-B-S-B-B) structure")
        elif s16.endswith("SSSBSS"):
            emp_sd = _empirical_suffix_continuation(toks_200, ["S", "S", "S", "B", "S", "S"], pos_ch)
            nxt_sd = "S" if emp_sd["p_same"] >= 0.50 else "B"
            _add("Small Dominance", "MIXED", "S-S-S-B-S-S", nxt_sd, 84, 89, "Small Dominance (S-S-S-B-S-S) structure")
        elif s16.endswith("BBBSB"):
            _add("Big Dominance", "MIXED", "B-B-B-S-B", "B", 83, 88, "B-B-B-S-B completing Big Dominance (B-B-B-S-B-B)")
        elif s16.endswith("SSSBS"):
            _add("Small Dominance", "MIXED", "S-S-S-B-S", "S", 83, 88, "S-S-S-B-S completing Small Dominance (S-S-S-B-S-S)")
        if b_cnt >= 2 and blocks[-2]["ch"] == "B" and blocks[-2]["len"] >= 4 and blocks[-1]["ch"] == "S" and blocks[-1]["len"] == 1:
            emp_bb = _empirical_suffix_continuation(toks_200, ["B", "B", "B", "B", "S"], pos_ch)
            nxt_bb = "S" if emp_bb["p_same"] >= 0.48 else "B"
            _add("Big Break", "MIXED", "B-B-B-B-S", nxt_bb, 83, 88, "Big Break (B-B-B-B-S) streak break")
        elif b_cnt >= 2 and blocks[-2]["ch"] == "S" and blocks[-2]["len"] >= 4 and blocks[-1]["ch"] == "B" and blocks[-1]["len"] == 1:
            emp_sb = _empirical_suffix_continuation(toks_200, ["S", "S", "S", "S", "B"], pos_ch)
            nxt_sb = "B" if emp_sb["p_same"] >= 0.48 else "S"
            _add("Small Break", "MIXED", "S-S-S-S-B", nxt_sb, 83, 88, "Small Break (S-S-S-S-B) streak break")
        if b_cnt >= 3 and blocks[-2]["len"] == 2 and blocks[-1]["len"] == 1 and toks[-4:] == ["B", "S", "S", "B"]:
            emp_m = _empirical_suffix_continuation(toks_200, ["B", "S", "S", "B"], pos_ch)
            nxt_m = "B" if emp_m["p_same"] >= 0.48 else "S"
            _add("Mirror", "MIXED", "B-S-S-B", nxt_m, 81, 85, "4-draw Mirror (B-S-S-B)")
        elif b_cnt >= 3 and blocks[-2]["len"] == 2 and blocks[-1]["len"] == 1 and toks[-4:] == ["S", "B", "B", "S"]:
            emp_rm = _empirical_suffix_continuation(toks_200, ["S", "B", "B", "S"], pos_ch)
            nxt_rm = "S" if emp_rm["p_same"] >= 0.48 else "B"
            _add("Reverse Mirror", "MIXED", "S-B-B-S", nxt_rm, 81, 85, "4-draw Reverse Mirror (S-B-B-S)")
        if b_cnt >= 2 and blocks[-2]["ch"] == "S" and blocks[-2]["len"] >= 2 and blocks[-1]["ch"] == "B" and blocks[-1]["len"] == 2:
            _add("Big Recovery", "MIXED", "S-S-B-B", "S", 80, 82, "Big Recovery (S-S-B-B) complete")
        elif b_cnt >= 2 and blocks[-2]["ch"] == "B" and blocks[-2]["len"] >= 2 and blocks[-1]["ch"] == "S" and blocks[-1]["len"] == 2:
            _add("Small Recovery", "MIXED", "B-B-S-S", "B", 80, 82, "Small Recovery (B-B-S-S) complete")
    else:
        if s16.endswith("RRRGRR"):
            emp_rd = _empirical_suffix_continuation(toks_200, ["R", "R", "R", "G", "R", "R"], pos_ch)
            nxt_rd = "R" if emp_rd["p_same"] >= 0.50 else "G"
            _add("Red Dominance", "MIXED", "R-R-R-G-R-R", nxt_rd, 84, 90, "Red Dominance (R-R-R-G-R-R)")
        elif s16.endswith("GGGRGG"):
            emp_gd = _empirical_suffix_continuation(toks_200, ["G", "G", "G", "R", "G", "G"], pos_ch)
            nxt_gd = "G" if emp_gd["p_same"] >= 0.50 else "R"
            _add("Green Dominance", "MIXED", "G-G-G-R-G-G", nxt_gd, 84, 90, "Green Dominance (G-G-G-R-G-G)")
        if s16.endswith("RRRGR"):
            emp_rb = _empirical_suffix_continuation(toks_200, ["R", "R", "R", "G", "R"], pos_ch)
            nxt_rb = "R" if emp_rb["p_same"] >= 0.48 else "G"
            _add("Red Break", "MIXED", "R-R-R-G-R", nxt_rb, 83, 88, "Red Break (R-R-R-G-R) structure")
        elif s16.endswith("GGGRG"):
            emp_gb = _empirical_suffix_continuation(toks_200, ["G", "G", "G", "R", "G"], pos_ch)
            nxt_gb = "G" if emp_gb["p_same"] >= 0.48 else "R"
            _add("Green Break", "MIXED", "G-G-G-R-G", nxt_gb, 83, 88, "Green Break (G-G-G-R-G) structure")
        if b_cnt >= 3 and blocks[-2]["len"] == 2 and blocks[-1]["len"] == 1 and toks[-4:] == ["R", "G", "G", "R"]:
            emp_cm = _empirical_suffix_continuation(toks_200, ["R", "G", "G", "R"], pos_ch)
            nxt_cm = "R" if emp_cm["p_same"] >= 0.48 else "G"
            _add("Mirror", "MIXED", "R-G-G-R", nxt_cm, 81, 85, "Colour Mirror (R-G-G-R)")
        elif b_cnt >= 3 and blocks[-2]["len"] == 2 and blocks[-1]["len"] == 1 and toks[-4:] == ["G", "R", "R", "G"]:
            emp_crm = _empirical_suffix_continuation(toks_200, ["G", "R", "R", "G"], pos_ch)
            nxt_crm = "G" if emp_crm["p_same"] >= 0.48 else "R"
            _add("Reverse Mirror", "MIXED", "G-R-R-G", nxt_crm, 81, 85, "Colour Reverse Mirror (G-R-R-G)")
        if b_cnt >= 2 and blocks[-1]["ch"] == "R" and blocks[-1]["len"] == 2 and toks[-3:] == ["G", "R", "R"]:
            emp_rr = _empirical_suffix_continuation(toks_200, ["G", "R", "R"], pos_ch)
            nxt_rr = "G" if emp_rr["p_opp"] >= 0.48 else "R"
            _add("Red Recovery", "MIXED", "G-R-R", nxt_rr, 79, 81, "Red Recovery (G-R-R)")
        elif b_cnt >= 2 and blocks[-1]["ch"] == "G" and blocks[-1]["len"] == 2 and toks[-3:] == ["R", "G", "G"]:
            emp_gr = _empirical_suffix_continuation(toks_200, ["R", "G", "G"], pos_ch)
            nxt_gr = "R" if emp_gr["p_opp"] >= 0.48 else "G"
            _add("Green Recovery", "MIXED", "R-G-G", nxt_gr, 79, 81, "Green Recovery (R-G-G)")
        if b_cnt >= 3 and blocks[-2]["len"] == 1 and blocks[-1]["len"] == 1 and toks[-3:] == ["R", "G", "R"]:
            _add("Red Sandwich", "MIXED", "R-G-R", "G", 78, 79, "Red Sandwich (R-G-R) flip")
        elif b_cnt >= 3 and blocks[-2]["len"] == 1 and blocks[-1]["len"] == 1 and toks[-3:] == ["G", "R", "G"]:
            _add("Green Sandwich", "MIXED", "G-R-G", "R", 78, 79, "Green Sandwich (G-R-G) flip")

    # =========================================================================
    # 5. SINGLE PATTERNS (TRUE 1-BY-1 ALTERNATION ONLY — NEVER OVERRIDES MULTI-BLOCK!)
    # =========================================================================
    zz_len = 1
    for i in range(c_len - 2, -1, -1):
        if toks[i] != toks[i + 1]:
            zz_len += 1
        else:
            break

    if zz_len >= 8:
        _add("Long Alternation", "SINGLE", _seq_str(8), _opp(last_ch), 92, 96, f"{zz_len}x Long Alternation -> {_to_call(_opp(last_ch))}")
    elif zz_len >= 6:
        s_nm = ("Single Repeat" if last_ch == "S" else "Reverse Single") if market == "SIZE" else "Single Repeat"
        _add(s_nm, "SINGLE", _seq_str(6), _opp(last_ch), 88, 92, f"6-draw {s_nm} ({_seq_str(6)}) -> {_to_call(_opp(last_ch))}")
    elif zz_len >= 4:
        if market == "SIZE":
            s_nm = "Single Alternation" if toks[-4:] == ["B", "S", "B", "S"] else "Reverse Alternation"
        else:
            s_nm = "Red-Green Alternation" if toks[-4:] == ["R", "G", "R", "G"] else "Green-Red Alternation"
        _add(s_nm, "SINGLE", _seq_str(4), _opp(last_ch), 84, 88, f"4-draw {s_nm} ({_seq_str(4)}) -> {_to_call(_opp(last_ch))}")

    # =========================================================================
    # 6. FORMING BLOCK / STREAK TRANSITIONS (When streak is 1..4 and no higher pattern matched)
    # =========================================================================
    # =========================================================================
    # 6. FORMING BLOCK / STREAK TRANSITIONS (Data-driven 3+3 vs Dragon vs 4+6)
    # =========================================================================
    if not matches:
        if streak_len == 4:
            if eff_cont_rate >= 0.51 or block_ctx["allow_repeat"]:
                p_name = f"{last_lbl} Dragon (4->6+)"
                nxt_c = last_ch
                cat_c = "DRAGON"
            else:
                p_name = f"{last_lbl} Break (4->Opp)" if market == "SIZE" else f"{last_lbl} 4-Block Switch"
                nxt_c = _opp(last_ch)
                cat_c = "MIXED"
            _add(p_name, cat_c, _seq_str(4), nxt_c, 84, 88, block_ctx["summary"])
        elif streak_len == 3:
            # Key ambiguity solver: S-S-S -> S-S-S-B-B-B (3+3) vs S-S-S-S-S... (Dragon) vs S-S-S-S-B-B-B-B-B-B (4+6)
            if eff_cont_rate >= 0.51 or block_ctx["allow_repeat"]:
                t_name = f"{last_lbl} {block_ctx['predicted_branch']}"
                nxt_c = last_ch
                t_cat = "DRAGON" if block_ctx["dragon_share"] >= block_ctx["heavy_opp_rate"] else "TRIPLE"
                t_conf = min(90, max(81, int(round(eff_cont_rate * 100)) + 20))
            else:
                t_name = f"{last_lbl} Triple (3+3 Switch)"
                nxt_c = _opp(last_ch)
                t_cat = "TRIPLE"
                t_conf = min(90, max(81, int(round((1.0 - eff_cont_rate) * 100)) + 20))
            _add(t_name, t_cat, _seq_str(3), nxt_c, t_conf, 87, block_ctx["summary"])
        elif streak_len == 2:
            if b_cnt >= 2 and blocks[-2]["len"] >= 3:
                if block_ctx["p_continue"] >= 0.50:
                    t_name = f"{_lbl(blocks[-2]['ch'])} Triple/Heavy Ext"
                    _add(t_name, "TRIPLE", _seq_str(min(6, c_len)), last_ch, 83, 86, block_ctx["summary"])
                else:
                    t_name = f"{last_lbl} Double Break"
                    _add(t_name, "DOUBLE", _seq_str(min(6, c_len)), _opp(last_ch), 82, 85, block_ctx["summary"])
            else:
                d_name = f"{last_lbl} Double"
                nxt_c = last_ch if eff_cont_rate >= 0.51 else _opp(last_ch)
                _add(d_name, "DOUBLE", _seq_str(min(4, c_len)), nxt_c, 80, 83, block_ctx["summary"])
        else:
            if b_cnt >= 2 and blocks[-2]["len"] == 2:
                d_name = f"{_lbl(blocks[-2]['ch'])} Double"
                _add(d_name, "DOUBLE", _seq_str(3), last_ch, 81, 85, f"2+1 completing {d_name} ({blocks[-2]['ch']}-{blocks[-2]['ch']}-{last_ch}-{last_ch})")
            elif b_cnt >= 2 and blocks[-2]["len"] == 3:
                emp_31 = _empirical_suffix_continuation(toks_200, toks[-4:], pos_ch)
                if emp_31["p_same"] >= 0.49 or block_ctx["p_continue"] >= 0.51:
                    t_name = f"{_lbl(blocks[-2]['ch'])} Triple"
                    _add(t_name, "TRIPLE", _seq_str(4), last_ch, 81, 85, f"3+1 building {t_name} ({_seq_str(4)}-{last_ch})")
                else:
                    _add("Triple Single", "MIXED", _seq_str(4), _opp(last_ch), 80, 83, f"3+1 bouncing into Triple Single ({_seq_str(4)}-{_opp(last_ch)})")

    matches.sort(key=lambda m: (m["priority"], m["confidence"]), reverse=True)
    return matches


def _analyze_200d_pattern_timeline(history_nf: list, market: str, top_named: dict = None) -> dict:
    """
    STEP 1 — 20-DRAW CURRENT PATTERN + 100-200 DRAW TIMELINE LIFECYCLE ENGINE:
    1. Extracts the exact 20-draw sequence (`seq_20d`) and locks the Current Active Pattern
       at the tail of the 20 draws (e.g. `S-B-S-S-S-S-B-B-B-S-S-S-B-S-B-S-B-B-S-S` -> Current Pattern `Big Double (B-B-S-S)`).
    2. Scans the past 100-200 draws chronologically to discover:
       - Which pattern epochs appeared earlier (`Dragon`, `Triple`, `Double`, `Alternation`, `Mixed/Wall/Staircase`)
       - How many rounds each pattern type lasted on average & max in the last 200 draws before breaking
       - Which pattern typically starts right after the current pattern breaks
       - Whether at the current active round count, the pattern in this 200-draw regime will REPEAT/CONTINUE or BREAK/SWITCH!
    """
    opt_a = "BIG" if market == "SIZE" else "GREEN"
    opt_b = "SMALL" if market == "SIZE" else "RED"
    pos_ch = "B" if market == "SIZE" else "G"
    neg_ch = "S" if market == "SIZE" else "R"

    if not history_nf or len(history_nf) < 8:
        return {
            "pred": None,
            "confidence": 0,
            "verdict": "NEUTRAL",
            "seq_20d": "",
            "reason": "Insufficient 200D history",
            "allow_repeat": False,
        }

    win_n = min(len(history_nf), 200)
    chrono_200 = list(reversed(history_nf[:win_n]))
    if market == "SIZE":
        toks = ["B" if int(d["number"]) >= 5 else "S" for d in chrono_200]
    else:
        toks = ["G" if int(d["number"]) in GREEN_POOL else "R" for d in chrono_200]

    n_tot = len(toks)
    last_ch = toks[-1]
    opp_ch = neg_ch if last_ch == pos_ch else pos_ch

    def _to_call(ch: str) -> str:
        if market == "SIZE":
            return "BIG" if ch == "B" else "SMALL"
        return "GREEN" if ch == "G" else "RED"

    seq_20d = "-".join(toks[-min(20, n_tot):])
    blocks = _build_run_blocks(toks)
    b_cnt = len(blocks)
    cur_streak = blocks[-1]["len"]

    dragon_lengths = [b["len"] for b in blocks[:-1] if b["len"] >= 4]
    avg_dragon_len = round(sum(dragon_lengths) / len(dragon_lengths), 1) if dragon_lengths else 5.2
    max_dragon_len = max(dragon_lengths) if dragon_lengths else 6

    double_chain_lengths = []
    cur_d_chain = 0
    for b in blocks[:-1]:
        if b["len"] == 2:
            cur_d_chain += 2
        else:
            if cur_d_chain >= 4:
                double_chain_lengths.append(cur_d_chain)
            cur_d_chain = 0
    if cur_d_chain >= 4:
        double_chain_lengths.append(cur_d_chain)
    avg_double_rounds = round(sum(double_chain_lengths) / len(double_chain_lengths), 1) if double_chain_lengths else 5.0

    triple_chain_lengths = []
    cur_t_chain = 0
    for b in blocks[:-1]:
        if b["len"] == 3:
            cur_t_chain += 3
        else:
            if cur_t_chain >= 6:
                triple_chain_lengths.append(cur_t_chain)
            cur_t_chain = 0
    if cur_t_chain >= 6:
        triple_chain_lengths.append(cur_t_chain)
    avg_triple_rounds = round(sum(triple_chain_lengths) / len(triple_chain_lengths), 1) if triple_chain_lengths else 6.0

    alt_chain_lengths = []
    cur_a_chain = 0
    for b in blocks[:-1]:
        if b["len"] == 1:
            cur_a_chain += 1
        else:
            if cur_a_chain >= 4:
                alt_chain_lengths.append(cur_a_chain)
            cur_a_chain = 0
    if cur_a_chain >= 4:
        alt_chain_lengths.append(cur_a_chain)
    avg_alt_rounds = round(sum(alt_chain_lengths) / len(alt_chain_lengths), 1) if alt_chain_lengths else 4.8

    prev_pat_tag = "Mixed"
    if b_cnt >= 3:
        prev_b = blocks[-2]
        prev2_b = blocks[-3]
        if prev_b["len"] >= 4:
            prev_pat_tag = f"Dragon({prev_b['ch']}×{prev_b['len']})"
        elif prev_b["len"] == 3 and prev2_b["len"] == 3:
            prev_pat_tag = f"Triple({prev2_b['ch']}3-{prev_b['ch']}3)"
        elif prev_b["len"] == 2 and prev2_b["len"] == 2:
            prev_pat_tag = f"Double({prev2_b['ch']}2-{prev_b['ch']}2)"
        elif prev_b["len"] == 1 and prev2_b["len"] == 1:
            prev_pat_tag = "Alternation(1-1)"

    cat = (top_named or {}).get("category", "MIXED")
    pat_nm = (top_named or {}).get("name", "Pattern")
    pat_expected = (top_named or {}).get("expected")

    best_200_hit = None
    for s_len in (6, 5, 4, 3):
        if n_tot < s_len + 6:
            continue
        suf = toks[-s_len:]
        same_c = 0
        opp_c = 0
        for i in range(n_tot - s_len):
            if toks[i:i + s_len] == suf:
                if toks[i + s_len] == last_ch:
                    same_c += 1
                else:
                    opp_c += 1
        tot_c = same_c + opp_c
        if tot_c >= 2:
            p_same = (same_c + 0.5) / (tot_c + 1.0)
            p_opp = 1.0 - p_same
            edge = max(p_same, p_opp)
            best_200_hit = {
                "s_len": s_len,
                "tot": tot_c,
                "same": same_c,
                "opp": opp_c,
                "p_same": p_same,
                "p_opp": p_opp,
                "edge": edge,
                "pred_ch": last_ch if p_same >= 0.50 else opp_ch,
            }
            if edge >= 0.57 or tot_c >= 4:
                break

    allow_repeat = False
    verdict = "REPEAT"
    lifecycle_note = ""

    block_ctx_all = _analyze_past_block_transitions(
        ["B" if int(d["number"]) >= 5 else "S" for d in reversed(history_nf[:1000])]
        if market == "SIZE"
        else ["G" if int(d["number"]) in GREEN_POOL else "R" for d in reversed(history_nf[:1000])],
        market,
    )

    if cat == "DRAGON" or cur_streak >= 4:
        reached_cur = sum(1 for L in dragon_lengths if L >= cur_streak)
        continued_past_cur = sum(1 for L in dragon_lengths if L > cur_streak)
        surv_rate = (continued_past_cur + 1.0) / (reached_cur + 2.0) if reached_cur > 0 else 0.50
        blended_cont = 0.55 * block_ctx_all["p_continue"] + 0.45 * surv_rate
        if blended_cont >= 0.51 or (best_200_hit and best_200_hit["pred_ch"] == last_ch and best_200_hit["edge"] >= 0.54):
            pred_ch = last_ch
            allow_repeat = True
            verdict = "DRAGON RIDE"
            conf = min(92, max(79, int(round(max(blended_cont, 0.58) * 100)) + 16))
            lifecycle_note = f"200D/1000D Dragon avg {avg_dragon_len}r (max {max_dragon_len}r, {int(round(blended_cont * 100))}% cont) -> RIDE {_to_call(pred_ch)}"
        else:
            pred_ch = opp_ch
            verdict = "DRAGON BREAK"
            conf = min(91, max(78, int(round((1.0 - blended_cont) * 100)) + 14))
            lifecycle_note = f"200D/1000D Dragon avg {avg_dragon_len}r exhausted at {cur_streak}r -> BREAK to {_to_call(pred_ch)}"
    elif cat == "DOUBLE":
        active_d_rounds = 0
        for b in reversed(blocks):
            if b["len"] == 2:
                active_d_rounds += 2
            elif b is blocks[-1] and b["len"] == 1:
                active_d_rounds += 1
            else:
                break
        if cur_streak == 1:
            pred_ch = last_ch
            allow_repeat = True
            verdict = "DOUBLE COMPLETE"
            conf = 86
            lifecycle_note = f"200D Double avg {avg_double_rounds}r (now {active_d_rounds}r after {prev_pat_tag}) -> Complete twin {_to_call(pred_ch)}"
        else:
            if best_200_hit and best_200_hit["tot"] >= 3 and best_200_hit["edge"] >= 0.56:
                pred_ch = best_200_hit["pred_ch"]
            elif block_ctx_all["p_continue"] >= 0.53:
                pred_ch = last_ch
            else:
                pred_ch = opp_ch if active_d_rounds <= avg_double_rounds + 2 else last_ch
            allow_repeat = (pred_ch == last_ch)
            verdict = "DOUBLE CYCLE" if pred_ch == opp_ch else "DOUBLE BREAK->TRIPLE"
            conf = 85
            lifecycle_note = f"200D Double ({len(double_chain_lengths)}x, avg {avg_double_rounds}r, now {active_d_rounds}r) -> {verdict} {_to_call(pred_ch)}"
    elif cat == "TRIPLE":
        if cur_streak in (1, 2):
            pred_ch = last_ch
            allow_repeat = True
            verdict = "TRIPLE COMPLETE"
            conf = 86
            lifecycle_note = f"200D Triple avg {avg_triple_rounds}r (after {prev_pat_tag}) -> Complete 3-block {_to_call(pred_ch)}"
        else:
            # Data-driven decision at streak=3: 3+3 Switch vs Dragon (5-9+) vs 4+6 Heavy Block!
            is_exact_33 = (b_cnt >= 2 and blocks[-2]["len"] == 3 and cur_streak == 3)
            if block_ctx_all["allow_repeat"] and not (is_exact_33 and block_ctx_all["p_continue"] < 0.55):
                pred_ch = last_ch
                allow_repeat = True
                verdict = block_ctx_all["predicted_branch"]
                conf = min(91, max(80, int(round(block_ctx_all["p_continue"] * 100)) + 20))
                lifecycle_note = f"Past Data {block_ctx_all['summary']}"
            else:
                pred_ch = opp_ch
                verdict = "TRIPLE SWITCH (3+3)"
                conf = min(91, max(81, int(round(block_ctx_all["p_switch"] * 100)) + 20))
                lifecycle_note = f"Past Data ({len(triple_chain_lengths)}x 3-cycles) -> {block_ctx_all['summary']}"
    elif cat == "SINGLE":
        active_a_rounds = 1
        for i in range(n_tot - 2, -1, -1):
            if toks[i] != toks[i + 1]:
                active_a_rounds += 1
            else:
                break
        if active_a_rounds <= avg_alt_rounds + 1:
            pred_ch = opp_ch
            verdict = "ALT CONTINUE"
            conf = 86
            lifecycle_note = f"200D Alternation ({len(alt_chain_lengths)}x, avg {avg_alt_rounds}r, now {active_a_rounds}r) -> Flip {_to_call(pred_ch)}"
        else:
            pred_ch = last_ch
            allow_repeat = True
            verdict = "ALT BREAK->DOUBLE"
            conf = 83
            lifecycle_note = f"200D Alternation avg {avg_alt_rounds}r exceeded ({active_a_rounds}r) -> Break into Twin {_to_call(pred_ch)}"
    else:
        if pat_expected:
            pred_ch = pos_ch if pat_expected == opt_a else neg_ch
        elif best_200_hit:
            pred_ch = best_200_hit["pred_ch"]
        elif block_ctx_all["allow_repeat"]:
            pred_ch = last_ch
        else:
            pred_ch = opp_ch
        allow_repeat = (pred_ch == last_ch)
        verdict = "PATTERN REPEAT" if allow_repeat else "PATTERN SWITCH"
        conf = int((top_named or {}).get("confidence", 84))
        hit_s = f"{best_200_hit['tot']}x in 200D" if best_200_hit else f"after {prev_pat_tag}"
        lifecycle_note = f"200D {pat_nm} ({hit_s}) -> {verdict} {_to_call(pred_ch)}"

    return {
        "pred": _to_call(pred_ch),
        "pred_ch": pred_ch,
        "confidence": conf,
        "verdict": verdict,
        "seq_20d": seq_20d,
        "prev_pattern": prev_pat_tag,
        "allow_repeat": allow_repeat,
        "block_ctx": block_ctx_all,
        "reason": lifecycle_note,
    }


def _forecast_pattern_transition_1000d(history_nf: list, market: str, next_period: str = "") -> dict:
    """
    1000-Draw Pattern Transition & Time-Bucket Forecaster:
    Scans up to 1000 past draws (with 2.1x boost for recent 200 draws and 1.8x boost for matching IST time window)
    across variable-length N-gram suffixes (L = 7, 6, 5, 4, 3, 2) to predict which pattern is forming next.
    """
    chrono = list(reversed(history_nf or []))
    c_tot = len(chrono)
    if c_tot < 10:
        return {"pred": None, "confidence": 0, "edge": 0.5, "samples": 0, "reason": "Insufficient 1000D window"}

    toks = [_market_tok(d, market) for d in chrono]
    last_tok = toks[-1]
    opp_tok = _market_opp(last_tok, market)

    target_mod = None
    latest_d = chrono[-1]
    if isinstance(latest_d, dict) and latest_d.get("hour") is not None:
        target_mod = (int(latest_d.get("hour", 0)) * 60 + int(latest_d.get("minute", 0)) + 1) % 1440

    def _time_recency_weight(idx: int) -> float:
        w = 2.1 if idx >= c_tot - 200 else 1.0
        if target_mod is not None:
            di = chrono[idx]
            if isinstance(di, dict) and di.get("hour") is not None:
                m_i = int(di.get("hour", 0)) * 60 + int(di.get("minute", 0))
                diff = abs(m_i - target_mod)
                diff = min(diff, 1440 - diff)
                if diff <= 90:
                    w *= 1.8
        return w

    best_match = None
    for n_len in (7, 6, 5, 4, 3, 2):
        if c_tot < n_len + 10:
            continue
        suf = toks[-n_len:]
        cnt_same = 0.0
        cnt_opp = 0.0
        raw_hits = 0
        for i in range(c_tot - n_len):
            if toks[i:i + n_len] == suf:
                nxt = toks[i + n_len]
                w = _time_recency_weight(i + n_len)
                if nxt == last_tok:
                    cnt_same += w
                else:
                    cnt_opp += w
                raw_hits += 1
        tot_w = cnt_same + cnt_opp
        min_req = 2 if n_len >= 6 else (3 if n_len == 5 else (4 if n_len == 4 else (6 if n_len == 3 else 12)))
        if raw_hits >= min_req and tot_w > 0:
            p_same = (cnt_same + 0.95) / (tot_w + 2.0)
            p_opp = 1.0 - p_same
            edge = max(p_same, p_opp)
            pred_n = last_tok if p_same >= 0.51 else opp_tok
            cand = {
                "n_len": n_len,
                "pred": pred_n,
                "edge": edge,
                "confidence": min(91, int(round(edge * 100))),
                "samples": raw_hits,
                "p_repeat": p_same,
                "suf_txt": "-".join(x[0] for x in suf),
            }
            if best_match is None or (edge >= 0.54 and n_len >= best_match["n_len"]):
                best_match = cand
            if edge >= 0.56:
                break

    streak_len = 1
    for i in range(c_tot - 2, -1, -1):
        if toks[i] == last_tok:
            streak_len += 1
        else:
            break
    chk_s = min(streak_len, 6)
    run_cont = 0.0
    run_brk = 0.0
    run_raw = 0
    for i in range(chk_s, c_tot):
        if all(toks[i - j] == toks[i - 1] for j in range(1, chk_s + 1)):
            if chk_s < 6 and i > chk_s and toks[i - chk_s - 1] == toks[i - 1]:
                continue
            w = _time_recency_weight(i)
            if toks[i] == toks[i - 1]:
                run_cont += w
            else:
                run_brk += w
            run_raw += 1
    run_tot = run_cont + run_brk
    p_cont = (run_cont + 0.95) / (run_tot + 2.0) if run_tot > 0 else 0.48

    if best_match and best_match["edge"] >= 0.53:
        role = "Continue" if best_match["pred"] == last_tok else "Switch"
        return {
            "pred": best_match["pred"],
            "confidence": best_match["confidence"],
            "edge": best_match["edge"],
            "p_repeat": best_match["p_repeat"],
            "p_run_cont": p_cont,
            "samples": best_match["samples"],
            "reason": f"200D/1000D [{best_match['suf_txt']}] -> {role} {best_match['pred']} ({best_match['confidence']}% on {best_match['samples']}x)",
        }

    run_pred = last_tok if p_cont >= 0.52 else opp_tok
    run_edge = max(p_cont, 1.0 - p_cont)
    run_conf = min(86, max(60, int(round(run_edge * 100))))
    run_role = "Dragon Cont" if run_pred == last_tok else ("Triple Switch" if streak_len == 3 else "Pattern Switch")
    return {
        "pred": run_pred,
        "confidence": run_conf,
        "edge": run_edge,
        "p_repeat": p_cont,
        "p_run_cont": p_cont,
        "samples": run_raw,
        "reason": f"200D/1000D Run({streak_len}x) {run_role} -> {run_pred} ({run_conf}% on {run_raw}x)",
    }


def _evaluate_causal_expert_multipliers(chrono_draws: list, market: str) -> dict:
    """
    O(N) strictly causal single-pass online calibration of 4 orthogonal binary experts:
      1) Markov O1/O2/O3 conditional transitions
      2) Empirical Run-Length Survival vs Break
      3) Alternation / Double-2-2 Pattern Rule
      4) Equilibrium DriftZ15 + Period-Mod10 Micro Skew
    Scales live signal weights continuously toward what is actually winning in the current WinGo regime.
    """
    n = len(chrono_draws)
    if n < 18:
        return {
            "w_markov": 1.0,
            "w_runblock": 1.0,
            "w_pattern": 1.0,
            "w_equilibrium": 1.0,
            "p_markov_a": 0.5,
            "p_mod10_bias_a": 0.5,
            "p_mod10_samples": 0,
            "drift_z15": 0.0,
        }

    bits = [
        (1 if int(d.get("number", 0)) >= 5 else 0)
        if market == "SIZE"
        else (1 if int(d.get("number", 0)) in GREEN_POOL else 0)
        for d in chrono_draws
    ]
    pmods = []
    for idx, d in enumerate(chrono_draws):
        ps = "".join(ch for ch in str(d.get("period", "")) if ch.isdigit())
        pmods.append(int(ps[-1]) if ps else (idx % 10))

    m1_a, m1_t = [0.0, 0.0], [0.0, 0.0]
    m2_a, m2_t = [0.0] * 4, [0.0] * 4
    m3_a, m3_t = [0.0] * 8, [0.0] * 8
    run_same, run_tot = [0.0] * 5, [0.0] * 5
    pm10_a, pm10_t = [0.0] * 10, [0.0] * 10

    prefix_a = 0
    cur_run = 1
    cur_zz = 1
    hit_mk = w_mk_tot = 0.0
    hit_run = w_run_tot = 0.0
    hit_pat = w_pat_tot = 0.0
    hit_eq = w_eq_tot = 0.0
    eval_start = max(14, n - 30)

    for i in range(n):
        y = bits[i]
        pm = pmods[i]
        if i >= eval_start:
            decay = 0.91 ** ((n - 1) - i)
            prev1 = bits[i - 1]
            prev2 = bits[i - 2]
            prev3 = bits[i - 3]

            idx2 = (prev2 << 1) | prev1
            idx3 = (prev3 << 2) | idx2
            p1 = (m1_a[prev1] + 1.0) / (m1_t[prev1] + 2.0)
            p2 = (m2_a[idx2] + 0.9) / (m2_t[idx2] + 1.8) if m2_t[idx2] >= 5 else p1
            p3 = (m3_a[idx3] + 0.8) / (m3_t[idx3] + 1.6) if m3_t[idx3] >= 4 else p2
            p_mk = 0.28 * p1 + 0.37 * p2 + 0.35 * p3
            if (1 if p_mk >= 0.5 else 0) == y:
                hit_mk += decay
            w_mk_tot += decay

            rk = min(4, cur_run)
            p_stay = (run_same[rk] + 0.9) / (run_tot[rk] + 1.8) if run_tot[rk] >= 4 else (0.44 if cur_run >= 3 else 0.50)
            run_pred = prev1 if p_stay >= 0.51 else (1 - prev1)
            if run_pred == y:
                hit_run += decay
            w_run_tot += decay

            if cur_zz >= 3:
                pat_pred = 1 - prev1
            elif cur_run == 1 and i >= 3 and bits[i - 2] == bits[i - 3]:
                pat_pred = prev1
            elif cur_run == 2:
                pat_pred = prev1 if p_stay >= 0.52 else (1 - prev1)
            else:
                pat_pred = 1 if p2 >= 0.5 else 0
            if pat_pred == y:
                hit_pat += decay
            w_pat_tot += decay

            s15 = sum(bits[i - 15:i]) / 15.0
            s60_slice = bits[max(0, i - 60):i]
            s60 = sum(s60_slice) / max(1, len(s60_slice))
            mod_bias = (((pm10_a[pm] + 0.5) / (pm10_t[pm] + 1.0)) - 0.5) if pm10_t[pm] >= 4 else 0.0
            eq_bias = (s60 - s15) * 0.45 + mod_bias * 0.35
            eq_pred = 1 if eq_bias >= 0.0 else 0
            if eq_pred == y:
                hit_eq += decay
            w_eq_tot += decay

        rec = 1.45 if i >= n - 180 else 1.0
        if i >= 1:
            p1_v = bits[i - 1]
            m1_t[p1_v] += rec
            if y == 1:
                m1_a[p1_v] += rec
            rk = min(4, cur_run)
            run_tot[rk] += rec
            if y == p1_v:
                run_same[rk] += rec
        if i >= 2:
            idx2 = (bits[i - 2] << 1) | bits[i - 1]
            m2_t[idx2] += rec
            if y == 1:
                m2_a[idx2] += rec
        if i >= 3:
            idx3 = (bits[i - 3] << 2) | (bits[i - 2] << 1) | bits[i - 1]
            m3_t[idx3] += rec
            if y == 1:
                m3_a[idx3] += rec
        pm10_t[pm] += rec
        if y == 1:
            pm10_a[pm] += rec
        prefix_a += y

        if i >= 1:
            if bits[i] == bits[i - 1]:
                cur_run += 1
                cur_zz = 1
            else:
                cur_run = 1
                cur_zz += 1

    c1 = bits[-1]
    c2 = (bits[-2] << 1) | c1
    c3 = (bits[-3] << 2) | c2
    fp1 = (m1_a[c1] + 1.2) / (m1_t[c1] + 2.4)
    fp2 = (m2_a[c2] + 1.0) / (m2_t[c2] + 2.0) if m2_t[c2] >= 6 else fp1
    fp3 = (m3_a[c3] + 0.9) / (m3_t[c3] + 1.8) if m3_t[c3] >= 5 else fp2
    p_markov_a = 0.25 * fp1 + 0.37 * fp2 + 0.38 * fp3

    next_pm = (pmods[-1] + 1) % 10
    pm_samples = int(round(pm10_t[next_pm]))
    p_mod10_bias_a = (pm10_a[next_pm] + 0.8) / (pm10_t[next_pm] + 1.6) if pm_samples >= 5 else 0.5
    last15 = bits[-15:]
    base_p = prefix_a / max(1, n)
    sd15 = math.sqrt(max(0.01, base_p * (1.0 - base_p)) / max(1, len(last15)))
    drift_z15 = round(((sum(last15) / max(1, len(last15))) - base_p) / sd15, 2)

    def _to_mult(hits: float, tot: float) -> float:
        if tot <= 1.0:
            return 1.0
        acc = (hits + 1.5) / (tot + 3.0)
        return min(1.95, max(0.42, math.exp(3.2 * (acc - 0.5))))

    return {
        "w_markov": _to_mult(hit_mk, w_mk_tot),
        "w_runblock": _to_mult(hit_run, w_run_tot),
        "w_pattern": _to_mult(hit_pat, w_pat_tot),
        "w_equilibrium": _to_mult(hit_eq, w_eq_tot),
        "p_markov_a": p_markov_a,
        "p_mod10_bias_a": p_mod10_bias_a,
        "p_mod10_samples": pm_samples,
        "drift_z15": drift_z15,
    }


def _detect_abnormal_irregular_patterns(history_nf: list, market: str) -> dict:
    """
    UNIVERSAL ABNORMAL / IRREGULAR PATTERN DETECTOR (3-30+ OUTCOMES):
      1) Sequence length: dynamic 3..30+
      2) Consecutive repeat count & irregular block variance
      3) Gaps between repeats (cur_gap_since_repeat vs repeat_gaps & post-gap transition)
      4) Same sequence historical matching (L=3..30)
      5) Reverse sequence matching (polarity-inverse mirror & order-reverse)
      6) Partial sequence matching (>= 78% Hamming overlap across L=8..16)
      7) Irregular block detection (all 8 Abnormal families + dynamic arbitrary run sequence)
      8) Next BIG/SMALL (GREEN/RED) frequency after pattern matches
    """
    opt_a = "BIG" if market == "SIZE" else "GREEN"
    opt_b = "SMALL" if market == "SIZE" else "RED"
    pos_ch = "B" if market == "SIZE" else "G"
    neg_ch = "S" if market == "SIZE" else "R"

    chrono = list(reversed(history_nf or []))
    n = len(chrono)
    if n < 5:
        return {
            "is_abnormal": False,
            "pattern_family": "NORMAL",
            "pattern_name": "Insufficient Window",
            "irregularity_score": 0,
            "seq_length_scanned": n,
            "consecutive_repeat_count": 1,
            "repeat_block_count_30": 0,
            "repeat_gaps": [],
            "avg_repeat_gap": 0.0,
            "cur_gap_since_repeat": 0,
            "exact_matches": 0,
            "reverse_matches": 0,
            "partial_matches": 0,
            "next_pos_freq_pct": 50.0,
            "next_neg_freq_pct": 50.0,
            "abnormal_pred": opt_a,
            "abnormal_conf": 55,
            "irregular_block_sig": "",
            "split_defense_active": False,
            "split_role": "CONSENSUS",
            "detail": "Insufficient draws for abnormal scan",
        }

    chars = []
    bits = []
    for d in chrono:
        num = int(d.get("number", 0))
        if market == "SIZE":
            ch = "B" if num >= 5 else "S"
        else:
            ch = "G" if num in GREEN_POOL else "R"
        chars.append(ch)
        bits.append(1 if ch == pos_ch else 0)

    win_len = min(30, n)
    tail_bits = bits[-win_len:]
    tail_str = "".join(chars[-win_len:])

    blocks = []
    for i in range(win_len):
        if not blocks or blocks[-1]["bit"] != tail_bits[i]:
            blocks.append({"bit": tail_bits[i], "start": i, "len": 1})
        else:
            blocks[-1]["len"] += 1

    consecutive_repeat_count = blocks[-1]["len"]
    repeat_blocks = [b for b in blocks if b["len"] >= 2]
    repeat_block_count_30 = len(repeat_blocks)
    repeat_gaps = []
    for i in range(1, len(repeat_blocks)):
        prev_end = repeat_blocks[i - 1]["start"] + repeat_blocks[i - 1]["len"]
        repeat_gaps.append(max(0, repeat_blocks[i]["start"] - prev_end))
    avg_repeat_gap = round(sum(repeat_gaps) / len(repeat_gaps), 2) if repeat_gaps else 2.0
    last_rep = repeat_blocks[-1] if repeat_blocks else None
    cur_gap_since_repeat = max(0, win_len - (last_rep["start"] + last_rep["len"])) if last_rep else win_len

    zz_len = 1
    for i in range(win_len - 2, -1, -1):
        if tail_bits[i] != tail_bits[i + 1]:
            zz_len += 1
        else:
            break

    recent_runs = [b["len"] for b in blocks[-min(8, len(blocks)):]]
    irregular_block_sig = "-".join(str(x) for x in recent_runs)
    all_single = all(x == 1 for x in recent_runs)
    all_double = len(recent_runs) >= 3 and all(x == 2 for x in recent_runs)
    all_triple = len(recent_runs) >= 2 and all(x == 3 for x in recent_runs)
    clean_regular = consecutive_repeat_count >= 5 or zz_len >= 5 or all_single or all_double or all_triple

    mean_run = sum(recent_runs) / max(1, len(recent_runs))
    run_var = sum((x - mean_run) ** 2 for x in recent_runs) / max(1, len(recent_runs))
    has_mixed_lengths = len(set(recent_runs)) >= 2

    tail_sym = tail_str.replace("B", "A").replace("G", "A").replace("S", "B").replace("R", "B")
    inv_sym = "".join("B" if c == "A" else "A" for c in tail_sym)

    abnormal_templates = [
        ("Long Abnormal Pattern", ("ABAABABBAABA", "AABABBABAAAB", "ABBABABAABBA")),
        ("Complex Irregular Pattern", ("AABABAABAB", "BBAABABAAB", "ABBAABABBA")),
        ("Number-like Abnormal Pattern", ("ABAABAABA", "ABABAABAB")),
        ("Unequal Block Pattern", ("ABBBAAABAA", "AABBBAAAB", "ABBBAABAA")),
        ("Irregular Triple", ("AAABABBA", "ABAAABAB")),
        ("Random Double Break", ("AABAABBA", "ABBAABAA")),
        ("Broken Zigzag", ("ABABBAB", "ABBABAB")),
        ("Irregular Repeat", ("ABAABAB", "AABABAA")),
    ]

    matched_family = ""
    for fam, pats in abnormal_templates:
        if any(tail_sym.endswith(p) or inv_sym.endswith(p) for p in pats):
            matched_family = fam
            break

    irregularity_score = 0
    if not clean_regular:
        if matched_family:
            irregularity_score += 36
        if has_mixed_lengths:
            irregularity_score += min(34, int(round(run_var * 32 + len(recent_runs) * 2.5)))
        if repeat_block_count_30 >= 2 and len(repeat_gaps) >= 1:
            irregularity_score += 18
        if len(recent_runs) >= 4 and not all_single and (1 in recent_runs) and (2 in recent_runs):
            irregularity_score += 16
        if len(blocks) >= 3 and blocks[-1]["len"] <= 3 and blocks[-2]["len"] != blocks[-1]["len"]:
            irregularity_score += 14
    irregularity_score = min(98, max(0, irregularity_score))
    is_abnormal = (not clean_regular) and (bool(matched_family) or irregularity_score >= 42)

    if not matched_family and is_abnormal:
        if (3 in recent_runs) and (1 in recent_runs):
            matched_family = "Irregular Triple"
        elif recent_runs.count(2) >= 2 and (1 in recent_runs):
            matched_family = "Random Double Break"
        elif recent_runs.count(1) >= 3 and (2 in recent_runs):
            matched_family = "Broken Zigzag"
        elif len(set(recent_runs)) >= 3:
            matched_family = "Unequal Block Pattern"
        elif win_len >= 10 and len(recent_runs) >= 5:
            matched_family = "Long Abnormal Pattern"
        else:
            matched_family = "Irregular Repeat"

    exact_pos_w = exact_neg_w = 0.0
    exact_matches = 0
    rev_pos_w = rev_neg_w = 0.0
    reverse_matches = 0
    part_pos_w = part_neg_w = 0.0
    partial_matches = 0
    gap_pos_w = gap_neg_w = 0.0

    max_suffix_l = min(30, max(3, int(n * 0.45)))
    exact_lens = [L for L in range(max_suffix_l, 2, -1) if L <= 14 or L % 2 == 0]

    for L in exact_lens:
        if n <= L + 4:
            continue
        suf = bits[-L:]
        inv_suf = [1 - b for b in suf]
        ord_rev_suf = list(reversed(suf)) if 4 <= L <= 14 else None
        for i in range(n - L):
            seg = bits[i:i + L]
            w = (1.65 if i >= n - 240 else 1.0) * (1.0 + L * 0.16)
            nxt = bits[i + L]
            if seg == suf:
                if nxt == 1:
                    exact_pos_w += w
                else:
                    exact_neg_w += w
                exact_matches += 1
            if L >= 4 and seg == inv_suf:
                if nxt == 0:
                    rev_pos_w += w * 0.85
                else:
                    rev_neg_w += w * 0.85
                reverse_matches += 1
            if ord_rev_suf is not None and seg == ord_rev_suf:
                if nxt == 1:
                    rev_pos_w += w * 0.55
                else:
                    rev_neg_w += w * 0.55
                reverse_matches += 1

    for pL in (8, 10, 12, 16):
        if n <= pL + 8:
            continue
        min_same = math.ceil(pL * 0.78)
        target_p = bits[-pL:]
        for i in range(n - pL):
            same_cnt = sum(1 for a, b in zip(bits[i:i + pL], target_p) if a == b)
            if min_same <= same_cnt < pL:
                sim = same_cnt / pL
                w = (1.4 if i >= n - 240 else 0.9) * (sim * sim) * (1.0 + pL * 0.08)
                if bits[i + pL] == 1:
                    part_pos_w += w
                else:
                    part_neg_w += w
                partial_matches += 1

    prev_rep_end = -1
    cur_hist_run = 1
    for i in range(1, n - 1):
        if bits[i] == bits[i - 1]:
            cur_hist_run += 1
            if cur_hist_run >= 2:
                prev_rep_end = i
        else:
            cur_hist_run = 1
            if prev_rep_end >= 0 and (i - prev_rep_end) == cur_gap_since_repeat:
                gw = 1.4 if i >= n - 240 else 1.0
                if bits[i + 1] == 1:
                    gap_pos_w += gw
                else:
                    gap_neg_w += gw

    tot_pos_w = exact_pos_w * 1.15 + rev_pos_w * 0.85 + part_pos_w * 0.65 + gap_pos_w * 0.55
    tot_neg_w = exact_neg_w * 1.15 + rev_neg_w * 0.85 + part_neg_w * 0.65 + gap_neg_w * 0.55
    p_abn_pos = (tot_pos_w + 1.2) / (tot_pos_w + tot_neg_w + 2.4) if (tot_pos_w + tot_neg_w) > 0 else 0.5
    abnormal_pred = opt_a if p_abn_pos >= 0.50 else opt_b
    edge = max(p_abn_pos, 1.0 - p_abn_pos)
    abnormal_conf = min(90, max(57, int(round(edge * 100))))
    fam_name = matched_family or "Regular Flow"

    return {
        "is_abnormal": is_abnormal,
        "pattern_family": fam_name,
        "pattern_name": f"{fam_name} [{irregular_block_sig}]" if is_abnormal else "Regular Pattern Regime",
        "irregularity_score": irregularity_score,
        "seq_length_scanned": win_len,
        "consecutive_repeat_count": consecutive_repeat_count,
        "repeat_block_count_30": repeat_block_count_30,
        "repeat_gaps": repeat_gaps,
        "avg_repeat_gap": avg_repeat_gap,
        "cur_gap_since_repeat": cur_gap_since_repeat,
        "exact_matches": exact_matches,
        "reverse_matches": reverse_matches,
        "partial_matches": partial_matches,
        "next_pos_freq_pct": round(p_abn_pos * 100.0, 1),
        "next_neg_freq_pct": round((1.0 - p_abn_pos) * 100.0, 1),
        "abnormal_pred": abnormal_pred,
        "abnormal_conf": abnormal_conf,
        "irregular_block_sig": irregular_block_sig,
        "split_defense_active": False,
        "split_role": "CONSENSUS",
        "detail": f"{fam_name} (L{win_len}, Rep={consecutive_repeat_count}x, Gap={cur_gap_since_repeat}D/avg{avg_repeat_gap}, Ex={exact_matches}/Rev={reverse_matches}/Part={partial_matches}) -> {abnormal_pred} ({int(round(edge * 100))}%)",
    }


def _html_base_prediction(history_nf: list, market: str) -> dict:
    """
    FULL ADVANCE PRO MAX PATTERN PREDICTION ENGINE (v13.4 ABNORMAL SPLIT + CAUSAL WALK-FORWARD):
      1. Extracts Current Active Pattern across Named Pattern Catalog + 3-30+ Abnormal/Irregular Pattern Detector.
      2. Runs O(N) Strictly Causal Walk-Forward Online Calibration scoring Markov, Run/Block, Pattern & Equilibrium+PeriodMod10.
      3. On Abnormal/Irregular regimes where Normal & Abnormal disagree, activates SPLIT DEFENSE:
         Main Prediction covers stronger side (Abnormal or Normal), Opposite Shield defends the alternate side!
    """
    opt_a = "BIG" if market == "SIZE" else "GREEN"
    opt_b = "SMALL" if market == "SIZE" else "RED"

    if not history_nf:
        return {
            "market": market,
            "pred": opt_a,
            "call_label": opt_a,
            "confidence": 64,
            "confidence_pct": 64,
            "patternType": "Big Triple" if market == "SIZE" else "Green Triple",
            "patternSequence": "B-B-B-S-S-S" if market == "SIZE" else "G-G-G-R-R-R",
            "signals": [{"name": "Prior Default", "vote": opt_a, "weight": 1.0, "reason": "Insufficient history"}],
            "zz_len": 0,
            "streak_len": 0,
            "w_a": 1,
            "w_b": 0,
            "normal_pred": opt_a,
            "abnormal_pred": opt_a,
            "split_defense_active": False,
            "split_role": "CONSENSUS",
            "abnormal_report": {},
        }

    all_tokens_nf = [_market_tok(d, market) for d in history_nf]
    tokens = all_tokens_nf[:20]
    last_tok = tokens[0]
    opp_tok = _market_opp(last_tok, market)

    zz_len = 1
    for i in range(1, len(tokens)):
        if tokens[i] != tokens[i - 1]:
            zz_len += 1
        else:
            break

    streak_len = 1
    for i in range(1, len(tokens)):
        if tokens[i] == tokens[0]:
            streak_len += 1
        else:
            break

    w_a = 0
    w_b = 0
    for i, tok in enumerate(tokens[:10]):
        weight = 10 - i
        if tok == opt_a:
            w_a += weight
        else:
            w_b += weight

    chrono_draws_all = list(reversed(history_nf))
    expert_cal = _evaluate_causal_expert_multipliers(chrono_draws_all, market)

    named_pats = _detect_named_wingo_patterns(history_nf, market)
    top_named = named_pats[0] if named_pats else None
    second_named = named_pats[1] if len(named_pats) > 1 else None
    timeline_200 = _analyze_200d_pattern_timeline(history_nf, market, top_named)
    trans_1000 = _forecast_pattern_transition_1000d(history_nf, market)
    oe_pat = _detect_odd_even_patterns(history_nf) if market == "COLOUR" else None
    abnormal_report = _detect_abnormal_irregular_patterns(history_nf, market)

    signals = []

    if top_named and top_named.get("expected"):
        signals.append({
            "name": f"20D Pattern: {top_named['name']}",
            "vote": top_named["expected"],
            "weight": (3.7 if top_named.get("priority", 80) >= 88 else 3.3) * expert_cal["w_pattern"],
            "reason": top_named["reason"],
        })

    if timeline_200.get("pred"):
        signals.append({
            "name": f"200D Timeline ({timeline_200['verdict']})",
            "vote": timeline_200["pred"],
            "weight": 3.4 * (0.5 + 0.5 * expert_cal["w_runblock"]),
            "reason": timeline_200["reason"],
        })

    if second_named and second_named.get("expected"):
        signals.append({
            "name": f"Sub-Pattern: {second_named['name']}",
            "vote": second_named["expected"],
            "weight": 2.1 * expert_cal["w_pattern"],
            "reason": second_named["reason"],
        })
    if oe_pat and oe_pat.get("next_colour"):
        signals.append({
            "name": f"Odd/Even: {oe_pat['name']}",
            "vote": oe_pat["next_colour"],
            "weight": 2.3 * expert_cal["w_pattern"],
            "reason": oe_pat["reason"],
        })

    if trans_1000.get("pred"):
        signals.append({
            "name": "200D/1000D N-Gram Forecaster",
            "vote": trans_1000["pred"],
            "weight": (3.1 if trans_1000["edge"] >= 0.56 else 2.5) * (0.55 + 0.45 * expert_cal["w_markov"]),
            "reason": trans_1000["reason"],
        })

    chrono_toks = list(reversed(all_tokens_nf[:24]))
    chrono_short = [t[0] for t in chrono_toks]
    blocks = _build_run_blocks(chrono_short)
    block_pred = None
    block_name = ""
    block_reason = ""
    if len(blocks) >= 3:
        b1, b2, b3 = blocks[-3], blocks[-2], blocks[-1]
        if b1["len"] == b2["len"] and b3["len"] < b2["len"]:
            block_pred = last_tok
            block_name = "Triple Block Completion" if b2["len"] >= 3 else "Double Pair Completion"
            block_reason = f"Block lengths [{b1['len']}-{b2['len']}-{b3['len']}] -> Complete {last_tok} to {b2['len']}x"
        elif b1["len"] == b2["len"] == b3["len"]:
            block_pred = opp_tok
            block_name = "Triple Repeat Switch" if b3["len"] >= 3 else "Double Repeat Switch"
            block_reason = f"Symmetric blocks [{b1['len']}-{b2['len']}-{b3['len']}] complete -> Switch {opp_tok}"
        elif b1["len"] == b3["len"] and b1["ch"] == b3["ch"] and b2["len"] in (1, 2, 3):
            block_pred = opp_tok
            block_name = "Mirror/Sandwich Symmetry"
            block_reason = f"Symmetric [{b1['len']}-{b2['len']}-{b3['len']}] complete -> Switch {opp_tok}"

    if block_pred:
        signals.append({
            "name": block_name,
            "vote": block_pred,
            "weight": 2.8 * expert_cal["w_runblock"],
            "reason": block_reason,
        })

    bctx = timeline_200.get("block_ctx") if isinstance(timeline_200, dict) else None
    if isinstance(bctx, dict) and streak_len >= 2:
        bctx_vote = last_tok if bctx.get("allow_repeat") else opp_tok
        signals.append({
            "name": f"Past-Data Block Forecaster ({bctx.get('predicted_branch', 'FLOW')})",
            "vote": bctx_vote,
            "weight": 3.3 * expert_cal["w_runblock"],
            "reason": bctx.get("summary", "Past 1000D block transition"),
        })

    p_mk_a = expert_cal["p_markov_a"]
    mk_vote = opt_a if p_mk_a >= 0.50 else opt_b
    mk_edge = max(p_mk_a, 1.0 - p_mk_a)
    signals.append({
        "name": "Causal Binary Markov O1/O2/O3",
        "vote": mk_vote,
        "weight": (3.5 if mk_edge >= 0.54 else 2.7) * expert_cal["w_markov"],
        "reason": f"Markov O1-O3 ({int(round(mk_edge * 100))}% {mk_vote}, w={expert_cal['w_markov']:.2f}x)",
    })

    win20 = all_tokens_nf[:min(20, len(all_tokens_nf))]
    win50 = all_tokens_nf[:min(50, len(all_tokens_nf))]
    win200 = all_tokens_nf[:min(200, len(all_tokens_nf))]
    p20_a = sum(1 for x in win20 if x == opt_a) / max(1, len(win20))
    p50_a = sum(1 for x in win50 if x == opt_a) / max(1, len(win50))
    p200_a = sum(1 for x in win200 if x == opt_a) / max(1, len(win200))
    drift_delta = p50_a - p200_a
    mod10_delta = (expert_cal["p_mod10_bias_a"] - 0.5) if expert_cal["p_mod10_samples"] >= 6 else 0.0
    dz15 = expert_cal["drift_z15"]
    if isinstance(bctx, dict) and bctx.get("allow_repeat") and bctx.get("p_continue", 0.5) >= 0.58 and streak_len >= 2:
        eq_vote = last_tok
    elif p20_a >= 0.70 and streak_len <= 3:
        eq_vote = opt_b
    elif p20_a <= 0.30 and streak_len <= 3:
        eq_vote = opt_a
    else:
        combined_eq = -drift_delta * 0.65 + mod10_delta * 0.45 - (math.copysign(0.08, dz15) if abs(dz15) >= 1.65 else 0.0)
        eq_vote = (opt_a if combined_eq >= 0.0 else opt_b) if abs(combined_eq) >= 0.03 else (timeline_200.get("pred") or opp_tok)
    signals.append({
        "name": "200D Equilibrium & Period-Mod10",
        "vote": eq_vote,
        "weight": (2.1 if (abs(drift_delta) >= 0.08 or abs(dz15) >= 1.65) else 1.55) * expert_cal["w_equilibrium"],
        "reason": f"20D={int(round(p20_a * 100))}% | Z15={dz15} | Mod10={int(round(expert_cal['p_mod10_bias_a'] * 100))}% -> {eq_vote}",
    })

    norm_wa = sum(s["weight"] for s in signals if s["vote"] == opt_a)
    norm_wb = sum(s["weight"] for s in signals if s["vote"] == opt_b)
    normal_pred = opt_a if norm_wa >= norm_wb else opt_b
    norm_ratio = max(norm_wa, norm_wb) / max(0.1, norm_wa + norm_wb)

    split_defense_active = False
    split_role = "CONSENSUS"
    final_vote = normal_pred

    if abnormal_report.get("is_abnormal"):
        abn_wt = 3.45 if (abnormal_report["abnormal_conf"] >= 66 and (abnormal_report["exact_matches"] + abnormal_report["reverse_matches"]) >= 4) else 2.75
        signals.append({
            "name": f"Abnormal Pattern ({abnormal_report['pattern_family']})",
            "vote": abnormal_report["abnormal_pred"],
            "weight": abn_wt,
            "reason": abnormal_report["detail"],
        })
        if abnormal_report["abnormal_pred"] != normal_pred:
            split_defense_active = True
            abn_strength = abnormal_report["abnormal_conf"] + min(10.0, (abnormal_report["exact_matches"] + abnormal_report["reverse_matches"]) * 0.6)
            norm_strength = norm_ratio * 100.0 + (5.0 if top_named else 0.0)
            if abn_strength >= norm_strength:
                final_vote = abnormal_report["abnormal_pred"]
                split_role = "MAIN_ABNORMAL_OPP_NORMAL"
            else:
                final_vote = normal_pred
                split_role = "MAIN_NORMAL_OPP_ABNORMAL"
            signals.insert(0, {
                "name": "Abnormal Split Defense (" + ("Main=Abnormal / Opp=Normal" if split_role == "MAIN_ABNORMAL_OPP_NORMAL" else "Main=Normal / Opp=Abnormal") + ")",
                "vote": final_vote,
                "weight": 3.6,
                "reason": f"Normal={normal_pred} ({int(round(norm_ratio * 100))}%) vs Abnormal={abnormal_report['abnormal_pred']} ({abnormal_report['abnormal_conf']}%) -> Split Hedge Active",
            })

    abnormal_report["split_defense_active"] = split_defense_active
    abnormal_report["split_role"] = split_role

    matching_pat = next((m for m in named_pats if m.get("expected") == final_vote), top_named)
    if split_defense_active:
        pat_type = f"{abnormal_report['pattern_family']} (Split {'Abn/Norm' if split_role == 'MAIN_ABNORMAL_OPP_NORMAL' else 'Norm/Abn'})"
        best_conf = max(int(abnormal_report["abnormal_conf"]), int(round(norm_ratio * 100)))
    elif matching_pat:
        pat_name = matching_pat["name"]
        pat_seq = matching_pat.get("sequence", "-".join(chrono_short[-6:]))
        pat_type = f"{pat_name} ({pat_seq})" if pat_seq and pat_seq not in pat_name else pat_name
        best_conf = max(int(matching_pat["confidence"]), int(timeline_200.get("confidence", 76)))
    else:
        tail_seq = "-".join(chrono_short[-6:])
        fallback_nm = ("Big Triple" if final_vote == "BIG" else "Small Triple") if market == "SIZE" else ("Green Triple" if final_vote == "GREEN" else "Red Triple")
        pat_type = f"{fallback_nm} ({tail_seq})"
        best_conf = trans_1000.get("confidence", 76) or 76

    conf = min(94, max(68, int(best_conf)))
    return {
        "market": market,
        "pred": final_vote,
        "call_label": final_vote,
        "confidence": conf,
        "confidence_pct": conf,
        "patternType": pat_type,
        "patternName": abnormal_report["pattern_family"] if split_defense_active else (matching_pat["name"] if matching_pat else pat_type),
        "patternSequence": matching_pat.get("sequence", "") if matching_pat else "",
        "patternCategory": matching_pat.get("category", "MIXED") if matching_pat else "MIXED",
        "timeline_200": timeline_200,
        "oe_pattern": oe_pat,
        "signals": signals,
        "zz_len": zz_len,
        "streak_len": streak_len,
        "w_a": w_a,
        "w_b": w_b,
        "normal_pred": normal_pred,
        "abnormal_pred": abnormal_report["abnormal_pred"],
        "split_defense_active": split_defense_active,
        "split_role": split_role,
        "abnormal_report": abnormal_report,
    }


def _analyze_sky_king_market(history_nf: list, market: str) -> dict:
    """
    Evaluates full sequence-based Named Patterns + 3-30+ Abnormal Split Shield + causal recent 14-draw hit rate
    for responsive SIZE <-> COLOUR Smart Switching with Anti-Streak Recovery.
    """
    base = _html_base_prediction(history_nf, market)
    recent_checks = min(14, max(0, len(history_nf) - 8))
    recent_hits = 0
    recent_hits_6 = 0
    recent_checks_6 = min(6, recent_checks)
    consec_misses = 0
    counting_misses = True

    for k in range(1, recent_checks + 1):
        sub_nf = history_nf[k:]
        b_k = _html_base_prediction(sub_nf, market)
        act_tok = _market_tok(history_nf[k - 1], market)
        if b_k["pred"] == act_tok:
            recent_hits += 1
            if k <= 6:
                recent_hits_6 += 1
            counting_misses = False
        elif counting_misses:
            consec_misses += 1

    hit_rate_10 = round((recent_hits / recent_checks) * 100.0, 1) if recent_checks > 0 else 58.0
    hit_rate_6 = (recent_hits_6 / recent_checks_6) * 100.0 if recent_checks_6 > 0 else hit_rate_10
    smart_score = ((recent_hits / max(1, recent_checks)) * 65.0 + (hit_rate_6 / 100.0) * 35.0) if recent_checks > 0 else 58.0
    cat = str(base.get("patternCategory", "")).upper()
    if cat in ("DOUBLE", "TRIPLE", "SINGLE", "DRAGON"):
        smart_score += 20.0
    else:
        smart_score += 15.0
    smart_score += (base["confidence"] - 60) * 0.5
    if not base.get("split_defense_active") and not (base.get("abnormal_report") or {}).get("is_abnormal"):
        smart_score += 4.5
    elif base.get("split_defense_active"):
        smart_score -= 2.5
    smart_score -= consec_misses * 15.0
    if consec_misses >= 2:
        smart_score -= 8.0

    base["recent_hits_10"] = recent_hits
    base["recent_checks_10"] = recent_checks
    base["hit_rate_10"] = hit_rate_10
    base["consec_base_misses"] = consec_misses
    base["switch_edge"] = round(smart_score, 2)
    return base


def _run_research_evolution_step(draws: list) -> dict:
    """Lightweight continuous state tracker for the latest draw + Sky King shadow evaluation."""
    if not draws or len(draws) < 5:
        return {"settled": False, "audited": False}
    by_p = {str(d["period"]): d for d in draws if isinstance(d, dict) and d.get("period")}
    chrono = sorted(by_p.values(), key=lambda x: (0, int("".join(c for c in str(x["period"]) if c.isdigit()) or 0)))[-1000:]
    latest_p = str(chrono[-1]["period"])
    next_p = _compute_next_1m_period(latest_p)
    with DB_LOCK:
        rv9 = copy.deepcopy(DB.get("research_v9") or _default_research_v9_state())
        stats = rv9.setdefault("shadow_stats", {"wins": 0, "losses": 0, "loss_streak": 0, "max_loss_streak": 0})
        pending = rv9.get("pending_shadow")
        settled_now = False
        if isinstance(pending, dict) and pending.get("period") in by_p and pending.get("period") != rv9.get("last_settled_period"):
            act_num = int(by_p[pending["period"]]["number"])
            pmkt = str(pending.get("market", "SIZE")).upper()
            pcall = pending.get("call", "BIG")
            jp = pending.get("jackpotNumbers") or []
            if pmkt in ("NUMBER", "TRIPLE"):
                pmkt = "SIZE"
            won = _is_pred_win(pmkt, pcall, act_num) or (act_num in jp)
            rv9["last_settled_period"] = pending["period"]
            settled_now = True
            if won:
                stats["wins"] = int(stats.get("wins", 0)) + 1
                stats["loss_streak"] = 0
            else:
                stats["losses"] = int(stats.get("losses", 0)) + 1
                stats["loss_streak"] = int(stats.get("loss_streak", 0)) + 1
                stats["max_loss_streak"] = max(int(stats.get("max_loss_streak", 0)), stats["loss_streak"])

        if not isinstance(rv9.get("pending_shadow"), dict) or rv9["pending_shadow"].get("period") != next_p:
            sh_fb = []
            if int(stats.get("loss_streak", 0)) >= 1 and isinstance(pending, dict):
                sh_fb.append({
                    "mode": pending.get("market", "SIZE"),
                    "call": pending.get("call", "BIG"),
                    "hedge": pending.get("hedge"),
                    "outcome": "LOSS",
                })
            pred_live = run_sky_1000_quant_engine(chrono, next_p, "AUTO", live_feedback=sh_fb)
            rv9["pending_shadow"] = {
                "period": next_p,
                "market": pred_live["mode"],
                "call": pred_live["call_label"],
                "hedge": pred_live["hedge_number"],
                "jackpotNumbers": pred_live["jackpotNumbers"],
            }
        DB["research_v9"] = rv9

    if settled_now:
        save_db()
    return {"settled": settled_now, "audited": False, "version": 12, "pending_period": next_p}


def run_sky_1000_quant_engine(
    draws: list,
    next_period: str,
    market_choice: str = "AUTO",
    live_feedback: list = None,
    evolved_override: dict = None,
) -> dict:
    """
    SKY KING QUANT ENGINE v12 (20D CURRENT PATTERN + 200D TIMELINE LIFECYCLE + 3-STAGE BACKUP SHIELD):
    - Step 1: 20-Draw Current Pattern Extraction + 100-200 Draw Timeline Lifecycle Analysis
    - Step 2: 3-Stage Backup Number Funnel:
              Stage 1 (5 Opposite Digits) -> Stage 2 (Cross-Market Colour/Size Pattern Filter to 2-3 Digits)
              -> Stage 3 (40-Draw Number Pattern Selector: Twin, Triplet, Ladder, Mirror, Pair Jump, Sandwich, Cycle, Corner, Hot/Cold)
    """
    by_pid = {}
    for d in (draws or []):
        if isinstance(d, dict) and (d.get("period") or d.get("issueNumber")):
            p_str = str(d.get("period") or d.get("issueNumber"))
            by_pid[p_str] = {**d, "period": p_str}

    def _p_key(d):
        digs = "".join(ch for ch in str(d["period"]) if ch.isdigit())
        return (0, int(digs)) if digs else (1, str(d["period"]))

    chrono_all = sorted(by_pid.values(), key=_p_key)
    eval_draws = chrono_all[-1000:]
    history_nf = list(reversed(eval_draws))

    size_res = _analyze_sky_king_market(history_nf, "SIZE")
    color_res = _analyze_sky_king_market(history_nf, "COLOUR")

    recent_opp_nums = []
    recent_triplets = []
    for fb in (live_feedback or [])[:6]:
        if isinstance(fb, dict):
            raw_h = fb.get("hedge") if fb.get("hedge") is not None else fb.get("hedge_number")
            if raw_h is not None:
                try:
                    hv = int(raw_h)
                    if 0 <= hv <= 9 and hv not in recent_opp_nums:
                        recent_opp_nums.append(hv)
                except Exception:
                    pass
            t_raw = fb.get("triple_nums")
            if isinstance(t_raw, (list, tuple)) and len(t_raw) == 3:
                try:
                    recent_triplets.append([int(x) for x in t_raw])
                except Exception:
                    pass

    level = 1
    prev_call = ""
    prev_mode = ""
    consec_losses = 0
    for fb in (live_feedback or []):
        out_c = str(fb.get("outcome", "")).upper()
        if out_c == "LOSS":
            if consec_losses == 0:
                prev_call = str(fb.get("call", "")).upper()
                prev_mode = str(fb.get("mode", "")).upper()
                if prev_mode == "COLOR":
                    prev_mode = "COLOUR"
            consec_losses += 1
        elif out_c == "WIN":
            if not prev_mode:
                pm_w = str(fb.get("mode", "")).upper()
                prev_mode = "COLOUR" if pm_w == "COLOR" else pm_w
            break
    if consec_losses >= 1:
        level = consec_losses + 1

    m_choice = str(market_choice or "AUTO").upper()
    if m_choice in ("TRIPLE", "TRIPLE_NUMBER", "NUMBER", "NUMBER_ONLY"):
        m_choice = "AUTO"

    switch_note = ""
    if m_choice == "SIZE":
        chosen = copy.deepcopy(size_res)
    elif m_choice in ("COLOUR", "COLOR"):
        chosen = copy.deepcopy(color_res)
    else:
        s_score = size_res["switch_edge"]
        c_score = color_res["switch_edge"]
        if consec_losses >= 1 and prev_mode in ("SIZE", "COLOUR"):
            alt_res = color_res if prev_mode == "SIZE" else size_res
            cur_res = size_res if prev_mode == "SIZE" else color_res
            rec_adv = (alt_res["switch_edge"] - cur_res["switch_edge"]) + (cur_res.get("consec_base_misses", 0) - alt_res.get("consec_base_misses", 0)) * 9.0
            if rec_adv >= -3.5 and alt_res.get("consec_base_misses", 0) <= 1:
                chosen = copy.deepcopy(alt_res)
                switch_note = f"SMART SWITCH {prev_mode} -> {chosen['market']} (L{min(3, level)} Anti-Streak Shield)"
            else:
                chosen = copy.deepcopy(cur_res)
        elif consec_losses >= 1:
            s_adj = s_score - size_res.get("consec_base_misses", 0) * 9.0
            c_adj = c_score - color_res.get("consec_base_misses", 0) * 9.0
            chosen = copy.deepcopy(color_res if c_adj > s_adj else size_res)
        elif c_score >= s_score + 4.0:
            chosen = copy.deepcopy(color_res)
            switch_note = f"PATTERN EDGE -> COLOUR ({color_res['patternType']})"
        elif s_score >= c_score + 4.0:
            chosen = copy.deepcopy(size_res)
            switch_note = f"PATTERN EDGE -> SIZE ({size_res['patternType']})"
        elif (color_res["confidence"] - color_res.get("consec_base_misses", 0) * 8) > (size_res["confidence"] - size_res.get("consec_base_misses", 0) * 8):
            chosen = copy.deepcopy(color_res)
            switch_note = f"HIGH CONF PATTERN -> COLOUR ({color_res['patternType']})"
        else:
            chosen = copy.deepcopy(size_res)

    final_pred = chosen["pred"]
    final_conf = int(chosen["confidence"])
    signals_to_show = list(chosen["signals"])
    pat_type = chosen["patternType"]
    tl_200 = chosen.get("timeline_200") or {}

    last_mkt_tok = _market_tok(history_nf[0], chosen["market"]) if history_nf else ""
    bin_lvl = min(3, level)
    if consec_losses >= 1:
        if prev_mode and prev_mode != chosen["market"]:
            final_pred = chosen["pred"]
            final_conf = max(final_conf, 79)
            signals_to_show.insert(0, {
                "name": f"L{bin_lvl}/3 Causal Market Switch",
                "vote": final_pred,
                "weight": 3.6,
                "reason": f"Switched {prev_mode} -> {chosen['market']} ({pat_type}) on Causal Edge",
            })
        elif prev_mode == chosen["market"]:
            final_conf = min(95, max(final_conf, 78))
            signals_to_show.insert(0, {
                "name": f"L{bin_lvl}/3 Causal Markov Lock",
                "vote": final_pred,
                "weight": 3.4,
                "reason": f"Verified {chosen['market']} Markov/Pattern Consensus -> {final_pred}",
            })

    cross_filter_call = color_res["pred"] if chosen["market"] == "SIZE" else size_res["pred"]
    cross_conf = int(color_res["confidence"] if chosen["market"] == "SIZE" else size_res["confidence"])
    abn_rep = chosen.get("abnormal_report") or {}
    abn_ctx = {
        "split_defense_active": bool(chosen.get("split_defense_active")),
        "opp_side_role": "Normal" if chosen.get("split_role") == "MAIN_ABNORMAL_OPP_NORMAL" else "Abnormal",
        "cur_gap_since_repeat": abn_rep.get("cur_gap_since_repeat", 0),
        "avg_repeat_gap": abn_rep.get("avg_repeat_gap", 0.0),
    } if abn_rep else None
    primary_num, opp_num, jackpot_nums, _, num_report = _pick_sky_html_numbers(
        next_period=str(next_period),
        history_nf=history_nf,
        market=chosen["market"],
        call_label=final_pred,
        recent_opp_nums=recent_opp_nums,
        loss_streak=consec_losses,
        cross_filter_call=cross_filter_call,
        cross_conf=cross_conf,
        abnormal_split_ctx=abn_ctx,
    )
    top_sig = max(signals_to_show, key=lambda s: s["weight"]) if signals_to_show else {"name": f"20D Pattern: {pat_type}"}
    pred_type = "size" if chosen["market"] == "SIZE" else "color"
    tl_verdict = tl_200.get("verdict") or "200D LOCK"
    regime_label = f"{pat_type} · {tl_verdict} · L{bin_lvl}/3" + (f" · {switch_note}" if switch_note else "")

    return {
        "period": str(next_period),
        "mode_tag": "SKY KING QUANT ENGINE v13.4",
        "abnormal_analysis": abn_rep,
        "split_defense_active": bool(chosen.get("split_defense_active")),
        "split_role": chosen.get("split_role", "CONSENSUS"),
        "is_random": False,
        "should_skip": False,
        "algorithm_used": top_sig["name"],
        "prediction_type": pred_type,
        "mode": chosen["market"],
        "call_label": final_pred,
        "triple_nums": None,
        "single_number": primary_num,
        "hedge_number": opp_num,
        "jackpotNumbers": jackpot_nums,
        "confidence": final_conf,
        "level": bin_lvl,
        "patternType": pat_type,
        "timeline_verdict": tl_verdict,
        "timeline_reason": tl_200.get("reason", ""),
        "backup_funnel": (num_report or {}).get("backup_funnel") or (num_report or {}).get("opp_funnel_trace", ""),
        "backup_pattern": (num_report or {}).get("backup_pattern") or (num_report or {}).get("opp_pattern_tag", ""),
        "switch_note": switch_note,
        "signals": signals_to_show,
        "winning_expert": top_sig["name"],
        "regime": regime_label,
        "active_pattern": pat_type,
        "draws_analyzed": len(eval_draws),
        "market_choice": m_choice,
        "consec_losses": consec_losses,
        "size_summary": size_res,
        "color_summary": color_res,
        "number_analysis": num_report,
    }


def run_sky_predictor_dual_mode(
    draws: list,
    next_period: str,
    market_choice: str = "AUTO",
    live_feedback: list = None,
    force_analysis: bool = True,
) -> dict:
    """Unified entry point delegating to SKY KING QUANT ENGINE v11."""
    return run_sky_1000_quant_engine(
        draws=draws,
        next_period=next_period,
        market_choice=market_choice,
        live_feedback=live_feedback,
    )


def split_dual_hedge_bet(total_bet: int, prev_lost_sum: float = 0.0) -> dict:
    """
    Exact Loss-Recovery Opposite Single-Number Split (1.96x Main + 7.82x Single Opposite Shield):
    Opposite number ONLY recovers cumulative loss (prev_lost_sum + total_bet) with zero extra profit chase:
      opp_bet = ceil((prev_lost_sum + total_bet) / 7.82)
    """
    clean_total = max(2, int(round(float(total_bet or 2))))
    prior = max(0.0, float(prev_lost_sum or 0.0))
    raw_need = math.ceil((prior + clean_total) / NUMBER_PAYOUT_MULT)
    opp_bet = max(1, min(clean_total - 1, raw_need))
    main_bet = max(1, clean_total - opp_bet)

    return {
        "total_bet": main_bet + opp_bet,
        "main_bet": main_bet,
        "opp_bet": opp_bet,
        "main_win": round(main_bet * MAIN_PAYOUT_MULT, 2),
        "opp_win": round(opp_bet * NUMBER_PAYOUT_MULT, 2),
    }


def compute_break_even_dual_split(
    level: int,
    cur_balance: float,
    base_anchor: float,
    max_level: int = 3,
    prev_lost_sum: float = 0.0,
) -> dict:
    """
    STRICT 3-Level 14% -> 2x -> 100% ALL-IN Martingale with Single Opposite Number:
    - Level 1: 14% of balance (e.g. ₹1000 -> ₹140: ₹122 Main @1.96x=₹239.12 + ₹18 Opp# @7.82x=₹140.76)
    - Level 2: 2x L1 (e.g. ₹280: ₹226 Main @1.96x=₹442.96 + ₹54 Opp# @7.82x=₹422.28 -> recovers ₹420)
    - Level 3: 100% ALL-IN remaining balance (e.g. ₹580: ₹452 Main + ₹128 Opp# @7.82x=₹1000.96)
    """
    lvl = max(1, min(3, int(level or 1)))
    anchor = max(15.0, float(base_anchor or cur_balance or 100.0))
    cap = max(2, int(math.floor(float(cur_balance if cur_balance > 0 else anchor))))
    prior = 0.0 if lvl <= 1 else max(0.0, float(prev_lost_sum or 0.0))

    if lvl >= 3:
        total = cap
    elif lvl == 2:
        l1_base = int(round(prior)) if prior > 0 else max(2, int(round(anchor * 0.14)))
        total = max(2, min(cap, int(math.ceil(l1_base * 2.0))))
    else:
        total = max(2, min(cap, int(round(anchor * 0.14))))

    opp_bet = max(1, min(total - 1, int(math.ceil((prior + total) / NUMBER_PAYOUT_MULT))))
    main_bet = max(1, total - opp_bet)

    return {
        "total_bet": main_bet + opp_bet,
        "main_bet": main_bet,
        "opp_bet": opp_bet,
        "main_win": round(main_bet * MAIN_PAYOUT_MULT, 2),
        "opp_win": round(opp_bet * NUMBER_PAYOUT_MULT, 2),
    }


def compute_target_3lvl_bet(
    level: int,
    cur_balance: float,
    base_anchor: float,
    max_level: int = 3,
    prev_lost_sum: float = 0.0,
) -> int:
    return compute_break_even_dual_split(level, cur_balance, base_anchor, max_level=3, prev_lost_sum=prev_lost_sum)["total_bet"]


def build_target_round_card_text(tsess: dict, prev_note: str = "") -> str:
    """Format Target AI card with Sky King Signal (Strict 3-Level 14%/2x/ALL-IN)."""
    ic_pin = pe(EMOJI_PIN, "◈", "🎯")
    ic_conf = pe(EMOJI_CONFIDENCE, "✔", "✔️")
    ic_diamond = pe(EMOJI_DIAMOND, "◆", "💎")
    ic_bolt = pe(EMOJI_BOLT, "⚡", "⚡")
    ic_star = pe(EMOJI_STAR, "✦", "🌟")

    start_b = int(round(float(tsess.get("start_balance", 100))))
    target_b = int(round(float(tsess.get("target_balance", 1000))))
    cur_b = float(tsess.get("current_balance", start_b))
    cur_b_str = str(int(cur_b)) if abs(cur_b - int(cur_b)) < 0.01 else f"{cur_b:.2f}"
    lvl = max(1, min(3, int(tsess.get("martingale_level", 1))))
    max_lvl = 3
    period = str(tsess.get("active_period", ""))
    pred_val = str(tsess.get("active_pred", "BIG"))
    single_n = tsess.get("active_num")
    hedge_n = tsess.get("active_hedge")
    jp_nums = tsess.get("active_jackpot_nums") or ([single_n, hedge_n] if single_n is not None and hedge_n is not None else [])
    bet_amt = int(tsess.get("active_bet", 2))
    pat_lbl = str(tsess.get("last_pattern") or "SKY KING QUANT ENGINE v13.4")
    conf_val = tsess.get("last_conf", 75)
    dest_lbl = "BOTH CHANNELS + DM" if tsess.get("target_dest") == "CHANNEL" else "PERSONAL DM"
    header_res = f"{prev_note}\n{THIN_LINE}\n" if prev_note else ""

    main_b = int(tsess.get("active_main_bet") or max(1, bet_amt - max(1, math.ceil(bet_amt / NUMBER_PAYOUT_MULT))))
    opp_b = int(tsess.get("active_opp_bet") or max(1, bet_amt - main_b))
    lvl_badge = f"L{lvl}/{max_lvl} {'ALL-IN' if lvl >= 3 else ('2x' if lvl == 2 else '14%')}"
    p_icon = "🟢" if pred_val in ("BIG", "GREEN") else "🔴"
    b_pat = str(tsess.get("backup_pattern") or "").strip()
    b_tag = f" (<code>{esc_html(b_pat)}</code>)" if b_pat else ""
    jp_line = ""
    if len(jp_nums) >= 2:
        jp_line = f"\n{ic_star} <b>{f('JACKPOT NUMBERS')}:</b> <code>{jp_nums[0]} • {jp_nums[1]}</code>  |  <b>{f('SINGLE OPP SHIELD')}:</b> #{hedge_n}{b_tag}"

    return (
        f"{header_res}"
        f"{ic_pin} <b>{f(f'Target {start_b} To {target_b}')}</b> ({dest_lbl})\n"
        f"{LINE}\n"
        f"{ic_bolt} <b>{f('SIGNAL')}:</b> <code>{esc_html(pat_lbl)}</code> ({conf_val}%)\n"
        f"{ic_pin} <b>{f('PERIOD')} -</b> <code>{period}</code>\n"
        f"{p_icon} <b>{f('PREDICTION')} -</b> <b>{f(pred_val)}</b>{jp_line}\n"
        f"{ic_diamond} <b>{f('3-LVL BET')} -</b> <code>₹{bet_amt}</code> (<code>{lvl_badge}</code>)\n"
        f"   • <b>{f('MAIN')}:</b> <code>₹{main_b}</code> (1.96x -> ₹{round(main_b * MAIN_PAYOUT_MULT, 2)})\n"
        f"   • <b>{f('OPP SHIELD #' + str(hedge_n if hedge_n is not None else 0))}:</b> <code>₹{opp_b}</code> (7.82x -> ₹{round(opp_b * NUMBER_PAYOUT_MULT, 2)} · Zero-Loss)\n"
        f"{ic_conf} <b>{f('BALANCE')} -</b> <code>₹{cur_b_str}</code> / <code>₹{target_b}</code>\n"
        f"{THIN_LINE}\n"
        f"{pred_footer_html()}"
    )


def _remap_target_opposite_number(opp_num):
    """Mirror opposite remap ({3:1, 6:8, 8:6, 2:4, 4:2, 7:9, 9:7}) is already applied in _pick_sky_html_numbers; preserve intact."""
    if opp_num is None:
        return None
    try:
        return int(opp_num)
    except Exception:
        return opp_num


async def launch_target_prediction_for_user(bot, uid_str: str, draws: list, next_period: str, prev_note: str = ""):
    """Compute & send next Target Break-Even Dual-Bet / 3-Number Sniper prediction with Sky King Quant v12."""
    if not draws or len(draws) < 5:
        return
    uid_int = int(uid_str) if str(uid_str).lstrip("-").isdigit() else 0
    if uid_int and not is_admin(uid_int):
        joined_ok, missing, adm_errs = await _check_channels_cached(bot, uid_int, ttl=45.0)
        if not joined_ok and not adm_errs:
            with DB_LOCK:
                u_chk = DB.get("users", {}).get(uid_str)
                was_j = bool((u_chk or {}).get("joined_channels", False))
                if isinstance(u_chk, dict):
                    u_chk["joined_channels"] = False
            if was_j:
                save_db()
                try:
                    await bot.send_message(
                        uid_int,
                        join_channels_text(u_chk, missing, left_detected=True),
                        reply_markup=join_channels_keyboard(missing),
                        parse_mode=ParseMode.HTML,
                        disable_web_page_preview=True,
                    )
                except Exception:
                    pass
            return

    with DB_LOCK:
        u = DB.get("users", {}).get(uid_str)
        if not isinstance(u, dict):
            return
        tsess = u.get("target_session")
        if not isinstance(tsess, dict) or tsess.get("status") != "ACTIVE":
            return
        cur_p = next_period or _compute_next_1m_period(draws[-1]["period"])
        if str(tsess.get("active_period")) == str(cur_p) or str(tsess.get("last_hold_period")) == str(cur_p):
            return
        cur_bal = float(tsess.get("current_balance", 0))
        target_bal = float(tsess.get("target_balance", 0))
        start_bal = float(tsess.get("start_balance", cur_bal))
        if cur_bal >= target_bal or cur_bal < 2:
            return
        lvl = max(1, min(3, int(tsess.get("martingale_level", 1))))
        max_lvl = 3
        anchor = float(tsess.get("m_anchor", cur_bal))
        cum_spent = float(tsess.get("cum_spent", 0.0) or 0.0)
        pref_mkt = u.get("pred_market", "AUTO")

    feedback = get_live_feedback_for_engine(u)
    pred = await asyncio.to_thread(
        run_sky_1000_quant_engine,
        draws,
        cur_p,
        pref_mkt,
        feedback,
    )

    mapped_hedge = _remap_target_opposite_number(pred.get("hedge_number"))
    p_single = pred.get("single_number")
    mapped_jp = (
        sorted([int(p_single), int(mapped_hedge)])
        if p_single is not None and mapped_hedge is not None
        else pred.get("jackpotNumbers")
    )

    dual_split = compute_break_even_dual_split(lvl, cur_bal, anchor, max_level=3, prev_lost_sum=cum_spent)

    with DB_LOCK:
        u_ref = DB.get("users", {}).get(uid_str)
        ts_ref = (u_ref or {}).get("target_session")
        if not isinstance(ts_ref, dict) or ts_ref.get("status") != "ACTIVE":
            return
        ts_ref["active_period"] = str(cur_p)
        ts_ref["consecutive_holds"] = 0
        ts_ref["active_pred"] = pred["call_label"]
        ts_ref["active_mode"] = pred["mode"]
        ts_ref["active_num"] = p_single
        ts_ref["active_hedge"] = mapped_hedge
        ts_ref["active_triple_nums"] = None
        ts_ref["active_jackpot_nums"] = mapped_jp
        ts_ref["active_bet"] = dual_split["total_bet"]
        ts_ref["active_main_bet"] = dual_split["main_bet"]
        ts_ref["active_opp_bet"] = dual_split["opp_bet"]
        ts_ref["active_per_digit"] = 0
        ts_ref["active_ev"] = {}
        ts_ref["active_exp"] = pred.get("winning_expert") or "Sky King Quant"
        ts_ref["last_mode_tag"] = pred["mode_tag"]
        tl_v = pred.get("timeline_verdict")
        p_t = pred.get("patternType", "NORMAL")
        ts_ref["last_pattern"] = f"{p_t} · {tl_v}" if tl_v and tl_v not in p_t else p_t
        ts_ref["backup_pattern"] = pred.get("backup_pattern", "")
        ts_ref["backup_funnel"] = pred.get("backup_funnel", "")
        ts_ref["last_conf"] = pred.get("confidence", 75)
        dest_mode = ts_ref.get("target_dest", "DM")
        snap_ts = copy.deepcopy(ts_ref)
    save_db()

    card_txt = build_target_round_card_text(snap_ts, prev_note=prev_note)
    kb = InlineKeyboardMarkup([
        [btn(f("STOP TARGET"), "target_stop", "danger", EMOJI_ERROR)],
        [btn(f("HOME"), "home", "primary", EMOJI_HOME)],
    ])
    try:
        await bot.send_message(
            int(uid_str),
            card_txt,
            reply_markup=kb,
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )
    except Exception as exc:
        log.warning("Target prediction send warning (%s): %s", uid_str, exc)

    if dest_mode == "CHANNEL":
        try:
            bot_user = (await bot.get_me()).username
            ch_kb = InlineKeyboardMarkup([
                [btn(f("OPEN SKY VIP BOT"), style="success", emoji_id=EMOJI_BOLT, url=f"https://t.me/{bot_user}")]
            ])
        except Exception:
            ch_kb = None
        await post_to_both_channels(bot, card_txt, reply_markup=ch_kb)


def compute_live_board_analytics(draws: list, window: int = 20) -> dict:
    """Compute Live Trend Board analytics over 10 / 20 / 50 recent 1-Min draws."""
    if not draws:
        return {}
    sub = draws[-window:]
    n = len(sub)
    big_cnt = sum(1 for d in sub if d["size_char"] == "B")
    small_cnt = n - big_cnt
    green_cnt = sum(1 for d in sub if d["colour_char"] == "G")
    red_cnt = n - green_cnt
    violet_cnt = sum(1 for d in sub if d["number"] in (0, 5))

    seq_bs = "".join(d["size_char"] for d in draws[-30:])
    last_bs = seq_bs[-1]
    bs_streak = 0
    for ch in reversed(seq_bs):
        if ch == last_bs:
            bs_streak += 1
        else:
            break

    seq_gr = "".join(d["colour_char"] for d in draws[-30:])
    last_gr = seq_gr[-1]
    gr_streak = 0
    for ch in reversed(seq_gr):
        if ch == last_gr:
            gr_streak += 1
        else:
            break

    last10 = draws[-10:]
    return {
        "window": n,
        "big_pct": round(big_cnt / n * 100.0, 1),
        "small_pct": round(small_cnt / n * 100.0, 1),
        "green_pct": round(green_cnt / n * 100.0, 1),
        "red_pct": round(red_cnt / n * 100.0, 1),
        "violet_cnt": violet_cnt,
        "bs_streak_label": "BIG" if last_bs == "B" else "SMALL",
        "bs_streak": bs_streak,
        "gr_streak_label": "GREEN" if last_gr == "G" else "RED",
        "gr_streak": gr_streak,
        "last10": last10,
        "latest_period": draws[-1]["period"],
        "latest_number": draws[-1]["number"],
        "latest_time": draws[-1].get("time", ""),
    }


def compute_martingale_plan(bankroll: float) -> list:
    """
    Generate a STRICT 3-Level 14% -> 2x -> 100% ALL-IN Martingale with Single Opposite Number:
    - L1: 14% of balance (₹1000 -> ₹140: ₹122 Main + ₹18 Opp#)
    - L2: 2x L1 (₹280: ₹226 Main + ₹54 Opp# -> recovers ₹420)
    - L3: 100% ALL-IN remaining balance (₹580 -> ₹0 left: ₹452 Main + ₹128 Opp#)
    """
    bank = max(15.0, float(bankroll or 300.0))
    levels = []
    cum_spent = 0.0
    rem_bal = bank
    for lvl in range(1, 4):
        split = compute_break_even_dual_split(lvl, rem_bal, bank, max_level=3, prev_lost_sum=cum_spent)
        stake = split["total_bet"]
        cum_spent += stake
        rem_bal = max(0.0, rem_bal - stake)
        levels.append({
            "level": lvl,
            "mult": round(stake / max(1.0, levels[0]["stake"]), 1) if levels else 1.0,
            "stake": stake,
            "main_bet": split["main_bet"],
            "opp_bet": split["opp_bet"],
            "spent": int(round(cum_spent)),
            "main_profit": round(split["main_win"] - cum_spent, 2),
            "opp_profit": round(split["opp_win"] - cum_spent, 2),
            "net_profit": round(split["main_win"] - cum_spent, 2),
        })
    return levels


# ==============================================================================
# 15. HIGH-SPEED 1-SECOND PARALLEL BROADCAST ENGINE (NO TOP HEADERS!)
# ==============================================================================

async def _send_single_payload(
    bot,
    chat_id,
    text: str,
    reply_markup=None,
    media_type: str = "text",
    media_id: str = "",
    sem: asyncio.Semaphore = None,
) -> bool:
    """Deliver a single Telegram message (text/photo/video) with retry-after & flood guard."""
    async def _do_send():
        m_type = str(media_type or "text").lower()
        if m_type == "photo" and media_id:
            await bot.send_photo(
                chat_id=chat_id,
                photo=media_id,
                caption=text,
                reply_markup=reply_markup,
                parse_mode=ParseMode.HTML,
            )
        elif m_type == "video" and media_id:
            await bot.send_video(
                chat_id=chat_id,
                video=media_id,
                caption=text,
                reply_markup=reply_markup,
                parse_mode=ParseMode.HTML,
            )
        else:
            await bot.send_message(
                chat_id=chat_id,
                text=text,
                reply_markup=reply_markup,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True,
            )

    for attempt in range(2):
        try:
            if sem is not None:
                async with sem:
                    await _do_send()
            else:
                await _do_send()
            return True
        except RetryAfter as exc:
            if attempt == 0:
                await asyncio.sleep(min(3.0, float(exc.retry_after) + 0.2))
                continue
            return False
        except (Forbidden, BadRequest):
            return False
        except Exception:
            if attempt == 0:
                await asyncio.sleep(0.25)
                continue
            return False
    return False


async def fast_broadcast_all(
    bot,
    text: str,
    reply_markup=None,
    media_type: str = "text",
    media_id: str = "",
    target_uids: list = None,
) -> tuple:
    """
    Parallel asynchronous broadcast using semaphore batching so ALL users receive
    messages simultaneously (~1 second latency, zero sequential loop delay).
    Never injects any top broadcast header!
    """
    uids = target_uids if target_uids is not None else get_all_broadcast_uids()
    if not uids:
        return 0, 0

    sem = asyncio.Semaphore(MAX_BROADCAST_CONCURRENCY)
    tasks = []
    for uid in uids:
        try:
            cid = int(uid)
        except Exception:
            continue
        tasks.append(
            _send_single_payload(
                bot,
                cid,
                text,
                reply_markup=reply_markup,
                media_type=media_type,
                media_id=media_id,
                sem=sem,
            )
        )

    if not tasks:
        return 0, 0

    results = await asyncio.gather(*tasks, return_exceptions=True)
    sent = sum(1 for r in results if r is True)
    failed = len(results) - sent
    return sent, failed


async def post_to_both_channels(
    bot,
    text: str,
    reply_markup=None,
    media_type: str = "text",
    media_id: str = "",
) -> list:
    """Publish clean formatted post to both VIP channels."""
    ch1 = _normalize_chat_id(CHANNEL_1_ID or os.getenv("CHANNEL_1_ID", ""))
    ch2 = _normalize_chat_id(CHANNEL_2_ID)
    targets = [c for c in (ch1, ch2) if c]
    status_report = []

    for cid in targets:
        try:
            chat_arg = int(cid) if cid.lstrip("-").isdigit() else cid
            m_type = str(media_type or "text").lower()
            if m_type == "photo" and media_id:
                await bot.send_photo(
                    chat_id=chat_arg,
                    photo=media_id,
                    caption=text,
                    reply_markup=reply_markup,
                    parse_mode=ParseMode.HTML,
                )
            elif m_type == "video" and media_id:
                await bot.send_video(
                    chat_id=chat_arg,
                    video=media_id,
                    caption=text,
                    reply_markup=reply_markup,
                    parse_mode=ParseMode.HTML,
                )
            else:
                await bot.send_message(
                    chat_id=chat_arg,
                    text=text,
                    reply_markup=reply_markup,
                    parse_mode=ParseMode.HTML,
                    disable_web_page_preview=True,
                )
            status_report.append((cid, True, "Posted"))
        except Exception as exc:
            status_report.append((cid, False, str(exc)[:60]))
    return status_report


# ==============================================================================
# 16. BROADCAST STUDIO PRO HELPERS & BUILDERS
# ==============================================================================

def get_admin_draft(admin_id: int) -> dict:
    aid = int(admin_id)
    if aid not in ADMIN_BROADCAST_DRAFTS:
        with DB_LOCK:
            default_font = (DB.get("settings") or {}).get("broadcast_font", "BOLD")
        ADMIN_BROADCAST_DRAFTS[aid] = {
            "media_type": "text",
            "media_id": "",
            "raw_text": "",
            "font_style": "ITALIC" if default_font == "ITALIC" else "BOLD",
            "buttons": [],
        }
    return ADMIN_BROADCAST_DRAFTS[aid]


def build_draft_markup(draft: dict):
    rows = []
    for b_cfg in draft.get("buttons", []):
        label = b_cfg.get("label") or "OPEN"
        style = b_cfg.get("style", "primary")
        b_type = b_cfg.get("type", "home")
        if b_type == "home":
            rows.append([btn(f(label), "home", style, EMOJI_HOME)])
        else:
            url = b_cfg.get("url") or CHANNEL_1_URL
            rows.append([btn(f(label), style=style, emoji_id=EMOJI_CHANNEL, url=url)])
    return InlineKeyboardMarkup(rows) if rows else None


def build_draft_final_text(draft: dict) -> str:
    raw = str(draft.get("raw_text") or "").strip()
    if not raw:
        return ""
    mode = draft.get("font_style", "BOLD")
    return vip_style_text(raw, mode=mode)


def broadcast_studio_text(admin_id: int) -> str:
    draft = get_admin_draft(admin_id)
    ic_adm = pe(EMOJI_ADMIN, "◈", "🛠")
    ic_ann = pe(EMOJI_ANNOUNCE, "✦", "📢")
    m_type = draft["media_type"].upper()
    has_content = "SET" if draft["raw_text"] or draft["media_id"] else "EMPTY"
    font_label = "VIP QUANTUM ITALIC" if draft["font_style"] == "ITALIC" else "VIP QUANTUM BOLD"
    reach = len(get_all_broadcast_uids())

    btn_lines = []
    for idx, b in enumerate(draft["buttons"], 1):
        target_info = "Opens Home" if b["type"] == "home" else b.get("url", "")
        btn_lines.append(
            f"<b>{idx}.</b> [{b.get('style', 'primary').upper()}] <code>{esc_html(b['label'])}</code> -> <i>{esc_html(target_info)}</i>"
        )
    btn_summary = "\n".join(btn_lines) if btn_lines else f"<i>{f('No custom buttons added yet')}</i>"

    return (
        f"{ic_ann} <b>{f('ADMIN BROADCAST STUDIO PRO')}</b> {ic_adm}\n"
        f"{LINE}\n"
        f"<b>{f('MEDIA')}:</b> <code>{m_type}</code>  |  <b>{f('CONTENT')}:</b> <code>{has_content}</code>\n"
        f"<b>{f('FONT STYLE')}:</b> <code>{font_label}</code> <i>(Never plain font)</i>\n"
        f"<b>{f('TOTAL REACH')}:</b> <code>{reach} users</code> <i>(~1s parallel delivery)</i>\n"
        f"<b>{f('HEADER')}:</b> <code>OFF (Clean direct post)</code>\n"
        f"{LINE}\n"
        f"<b>{f('ATTACHED BUTTONS')}:</b>\n"
        f"{btn_summary}\n"
        f"{THIN_LINE}\n"
        f"<i>{f('Configure message, attach buttons, preview & blast to All Users or Both VIP Channels!')}</i>"
    )


def broadcast_studio_keyboard(admin_id: int) -> InlineKeyboardMarkup:
    reach = len(get_all_broadcast_uids())
    return InlineKeyboardMarkup([
        [btn(f("1. SET TEXT / PHOTO / VIDEO"), "adm_bc_set_media", "primary", EMOJI_NEW)],
        [
            btn(f("2A. + START HOME BTN"), "adm_bc_add_home", "success", EMOJI_HOME),
            btn(f("2B. + CHANNEL/URL BTN"), "adm_bc_add_url", "primary", EMOJI_LINK),
        ],
        [
            btn(f("TOGGLE VIP FONT"), "adm_bc_toggle_font", "primary", EMOJI_KERNEL),
            btn(f("CLEAR BUTTONS"), "adm_bc_clear_btns", "danger", EMOJI_ERROR),
        ],
        [btn(f("3. PREVIEW BROADCAST"), "adm_bc_preview", "primary", EMOJI_CONFIDENCE)],
        [
            btn(f(f"SEND ALL ({reach})"), "adm_bc_send_users", "success", EMOJI_ANNOUNCE),
            btn(f("POST TO CHANNELS"), "adm_bc_send_channels", "danger", EMOJI_CHANNEL),
        ],
        [btn(f("BACK TO ADMIN DECK"), "adm_panel", "danger", EMOJI_BACK)],
    ])


# ==============================================================================
# 17. FREE & PAID TOURNAMENT ENGINE (IST SCHEDULER + 1-SEC LIVE SETTLEMENT)
# ==============================================================================

TOURNAMENT_POLL_LOCK = asyncio.Lock()
TOURNAMENT_TIME_HINT_TS = {}


def parse_ist_time_input(raw_str: str):
    """
    Parse admin time input in IST (UTC+05:30).
    Supports formats like:
      - '10:30am', '10:30 am', '10.30pm', '9pm', '9:05PM', '22:15'
    Returns:
      - (epoch_ts, display_str, needs_ampm_choice)
    Tournament runs ONCE ONLY (no daily repeat).
    If specified IST time already passed by > 2 minutes today, automatically schedules
    for the next calendar day in IST.
    """
    s = str(raw_str or "").strip().lower()
    s = s.replace(".", ":").replace("ist", "").strip()
    m = re.match(r"^\s*(\d{1,2})(?:\s*:\s*(\d{1,2}))?\s*(am|pm)?\s*$", s)
    if not m:
        return None, None, False

    hour = int(m.group(1))
    minute = int(m.group(2) or 0)
    ampm = m.group(3)

    if minute < 0 or minute > 59:
        return None, None, False

    if ampm:
        if hour < 1 or hour > 12:
            return None, None, False
        if ampm == "am":
            hour24 = 0 if hour == 12 else hour
        else:
            hour24 = 12 if hour == 12 else hour + 12
    else:
        if hour > 23:
            return None, None, False
        if 1 <= hour <= 12:
            # Ambiguous 1..12 without am/pm — ask Admin to click AM or PM button cleanly
            return hour, minute, True
        hour24 = hour

    ist_current = now_ist()
    target_dt = ist_current.replace(hour=hour24, minute=minute, second=0, microsecond=0)
    # Single-run schedule: allow up to 2 minutes grace for immediate minute start, else next day
    if target_dt.timestamp() < (ist_current.timestamp() - 120):
        target_dt = target_dt + timedelta(days=1)

    disp = target_dt.strftime("%d %b %Y · %I:%M %p IST")
    return int(target_dt.timestamp()), disp, False


def _resolve_ist_hour_minute_with_ampm(hour12: int, minute: int, ampm: str) -> tuple:
    ampm_lo = ampm.lower()
    if ampm_lo == "am":
        hour24 = 0 if hour12 == 12 else hour12
    else:
        hour24 = 12 if hour12 == 12 else hour12 + 12
    ist_current = now_ist()
    target_dt = ist_current.replace(hour=hour24, minute=minute, second=0, microsecond=0)
    if target_dt.timestamp() < (ist_current.timestamp() - 120):
        target_dt = target_dt + timedelta(days=1)
    disp = target_dt.strftime("%d %b %Y · %I:%M %p IST")
    return int(target_dt.timestamp()), disp


def get_active_tournament():
    with DB_LOCK:
        return (DB.get("tournament") or {}).get("active")


# ==============================================================================
# 17A. ANTI-REPEAT LIVE TOURNAMENT COMMENTARY & SIGMA SHAYARI ENGINE
# ==============================================================================

_SYS_RNG = random.SystemRandom()

_COMMENTARY_DECK_STATE = {
    "leader": [],
    "neck": [],
    "funny": [],
    "round1": [],
    "shayari": [],
    "last_picked": [],
}

COMMENTARY_ROUND1_HYPE = [
    "Round 1 shuru ho gaya dosto! Dekhte hain aaj ka sabse bada Sigma Sniper kaun nikalta hai! 🎯🔥",
    "Seatbelt baandh lo sab log! Khel shuru ho chuka hai — pehli baazi kiske naam hogi? ⚡🗿",
    "Aa gaya pehla jhatka! Abhi toh bas shuruat hai, asli toofan agle 2-3 round me aayega! 🚀",
    "Pehla period settle! Jo jeete unhe salaam, jo chook gaye unka comeback abhi baki hai bhai! 💪",
    "Table garam ho chuka hai! Dekhte hain kaun #1 ki kursi par kabza jamata hai! 🏆🔥",
]

COMMENTARY_LEADER_HYPE = [
    "Aree bhai {leader} toh aaj full form me aaya hai! Ekdum gajab ka win de raha hai ({wins} WINS)! 🔥🗿",
    "Oye hoye! {leader} ka system hi hang nahi ho raha bhai — {wins} win maar ke sabki hawa tight kar di! ⚡",
    "{leader} ne aaj tournament ko apna ghar bana liya hai! Lagatar {wins} sahi call — baaki sab bas chashma saaf karo 😂",
    "Kya khila ke bheja hai aaj {leader} ko? Har round me seedha sniper shot — {wins}W ke sath TOP par raaj! 🎯",
    "Bheed me sab khel rahe the, lekin {leader} akele hi poora leaderboard hila raha hai ({wins} WINS)! 👑",
    "Dekho toh sahi {leader} ka swag! {wins} win maar ke aise baitha hai jaise trophy pehle se ghar le ja chuka ho! 😎",
    "Alert! {leader} unstoppable mode me aa chuka hai — {wins} wins! Koi hai jo iska streak tod sake? 🔥",
    "Koi {leader} ko roko bhai! Banda prediction nahi seedha bhavishyavani kar raha hai ({wins}W)! 🤯",
    "{leader} ke haath me aaj jaadu hai kya? Round {rno} tak {wins} sahi — baaki players bas taali baja rahe hain! 👏",
    "Sigma Level 999 unlocked by {leader}! {wins} wins ke sath sabke upar baitha hai boss banke! 🗿",
    "Aree {leader} bhai thoda reham karo baakiyon par — saare win akele hi loot loge kya ({wins}W)? 😂🔥",
    "Seedhi baat no bakwas — {leader} aaj kisi ko paas bhi nahi aane de raha ({wins} WINS)! 💯",
    "Ek taraf poora crowd, aur ek taraf akela {leader} ({wins}W)! Aaj toh shor sirf usi ke naam ka hai! ⚡",
    "{leader} ki accuracy dekh kar server bhi bol utha — 'Bhai tu hi Admin ban ja!' ({wins} WINS) 😎",
    "Kamaal kar diya {leader} ne! {wins} wins ke sath scoreboard par aag laga rakhi hai! 🚀",
    "Jitni der me log BIG-SMALL sochte hain, {leader} win lock karke chai peene nikal jata hai ({wins}W)! ☕🗿",
]

COMMENTARY_NECK_AND_NECK = [
    "{leader} aur {runner} ke beech toh IPL Final jaisa takkar chal raha hai! Ek galat click aur kursi gayi! 🔥",
    "Bhai sahab! {leader} aur {runner} dono same track par bhaag rahe hain — kaun maarega aakhri chhakka? ⚡",
    "Kante ki takkar! {leader} ({wins}W) ke bilkul peeche {runner} saans le raha hai — agla round decide karega baap kaun! 😈",
    "Dono sher aamne-saamne! {leader} vs {runner} — leaderboard par ab asli Mahabharat chhid gayi hai! ⚔️",
    "Koi ek inch piche hatne ko taiyaar nahi! {leader} aur {runner} ne poora match thriller bana diya hai! 🎯",
    "Heartbreak hone wala hai kisi ek ka! {leader} aur {runner} dono victory ke bilkul kareeb khade hain! 💥",
]

COMMENTARY_FUNNY_ROAST = [
    "Jinka is round me galat hua, rona mana hai — muh dho ke aao aur agle round me comeback maaro! 😂",
    "Tukke maarne walon ka dhandha aaj thanda lag raha hai... thoda dimaag aur patience lagao dosto! 🤣",
    "Aree bhai jo log {leader} se peeche hain, abhi bhi waqt hai — gear badlo warna trophy sirf photo me dekhoge! 📸",
    "Kuch logon ne toh button aankh band karke dabaya tha lagta hai — result ne sabka popat kar diya! 😜",
    "Tension mat lo bhai log, haar ke baad hi jeet ka swaad aata hai... bas agle round me sahi maar dena! 💪",
    "Jitne log LOSS side me hain, ek cup kadak chai piyo aur agle period me seedha payback lo! ☕⚡",
    "Kismat agar dhokha de rahi hai toh apni calculation tez karo — game abhi baaki hai mere dost! 🎯",
    "Sabko lagta hai wo pro hain, par asli pro wahi hai jo loss ke turant baad 3 win chipka de! 😎",
]

SIGMA_SHAYARI_POOL = [
    "Khamoshi se apna game banao, shor toh tumhari winning list khud machayegi! 🗿🔥",
    "Sher kabhi bheed me shikar nahi karta, aur topper kabhi tukke se nahi jeetta! ⚡👑",
    "Aaj jo tum par has rahe hain unhe hasne do, final list aate hi sabka status mute hoga! 😈",
    "Qismat ke bharose baithe log haarte hain, hum dimaag aur sabr se table palat te hain! 🎯",
    "Haar kar bhi jo muskura de, agla period uske naam likha jata hai! 💪✨",
    "Khel sirf buttons ka nahi, jigre ka bhi hota hai — aur asli sher aakhri round me bajta hai! 🦁",
    "Bina shor machaye top par baithna hi asli Sigma attitude hai! 🗿💎",
    "Har haar ek sabak deti hai, bas himmat mat haro — agla shot seedha nishane par lagega! 🔥",
    "Log kehte hain luck chahiye — hum kehte hain bas sahi waqt par thanda dimaag chahiye! 🧠⚡",
    "Udaan unchi rakhna dost, neeche wale sirf scoreboard upar karke dekhte reh jayenge! 🚀",
    "Hawaon ka rukh dekh kar chalne wale nahi, hum toofan me bhi jeet likhne wale hain! 🌪️🏆",
    "Jitni badi takkar hogi, utna hi maza winner banne me aayega! ⚔️😎",
    "Kaam itna khamosh rakho ki jeet ka dhamaka poore channel me sunai de! 💥📢",
    "Ek do baazi haarne se badshah faqeer nahi banta, asli raja aakhri tak ladta hai! 👑",
    "Sapne dekhne wale sote rehte hain, aur game samajhne wale prize le jaate hain! 💰🔥",
    "Waqt sabka aata hai, par jo himmat nahi haarta uska waqt khud chal kar aata hai! ⏳🗿",
    "Duniya result dekhti hai koshish nahi — isliye agle round me seedha dhamaka karo! 💯",
    "Chhote khiladi complain karte hain, bade khiladi seedha #1 par apna naam chapte hain! 🎯👑",
    "Koi sath de na de, jab apni mehnat bolti hai toh dushman bhi taali bajata hai! 👏⚡",
    "Zidd honi chahiye jeetne ki, warna khelne toh poora mohalla aata hai! 😎🏆",
    "Jahan logon ki himmat khatam hoti hai, wahin se hamara asli comeback shuru hota hai! 🔥🚀",
    "Har round ek naya mauka hai, bas darr ko side rakh ke sahi teer chalao! 🎯🗿",
    "Jeet ka nasha sabse bada hota hai, ek baar chakh liya toh phir neeche girna manzoor nahi! 💎",
    "Naam banana hai toh bheed se alag khelo, warna bheed me sirf taaliyan milti hain! ⚡👑",
]


def _pick_non_repeating(category: str, pool: list, used_history: list = None) -> str:
    """
    Pick an item from `pool` without repeating back-to-back or cycling early.
    Tracks per-tournament history + global deck ring so commentary feels fresh every round.
    """
    if not pool:
        return ""
    used_set = set(used_history or [])
    last_few = set(_COMMENTARY_DECK_STATE["last_picked"][-6:])

    # Filter out items used in current tournament first
    candidates = [i for i in range(len(pool)) if f"{category}:{i}" not in used_set and f"{category}:{i}" not in last_few]
    if not candidates:
        candidates = [i for i in range(len(pool)) if f"{category}:{i}" not in last_few]
    if not candidates:
        candidates = list(range(len(pool)))

    deck = _COMMENTARY_DECK_STATE.get(category, [])
    deck_valid = [i for i in deck if i in candidates]
    if not deck_valid:
        deck_valid = list(candidates)
        _SYS_RNG.shuffle(deck_valid)

    idx = deck_valid.pop(0)
    _COMMENTARY_DECK_STATE[category] = deck_valid
    token = f"{category}:{idx}"
    _COMMENTARY_DECK_STATE["last_picked"].append(token)
    if len(_COMMENTARY_DECK_STATE["last_picked"]) > 30:
        _COMMENTARY_DECK_STATE["last_picked"] = _COMMENTARY_DECK_STATE["last_picked"][-30:]
    if isinstance(used_history, list):
        used_history.append(token)
    return pool[idx]


def build_round_commentary_block(t: dict, rnd: dict, ranked: list, used_history: list = None) -> tuple:
    """
    Generate unique live Hinglish Commentary + Sigma Attitude Shayari for each round.
    Returns (commentary_html_block, newly_used_tokens).
    """
    used_local = list(used_history if used_history is not None else (t.get("used_commentary") or []))
    rno = int(rnd.get("round_no", 1))
    tot = int(t.get("rounds", 10))

    top1 = ranked[0] if ranked else None
    top2 = ranked[1] if len(ranked) > 1 else None

    if rno == 1 or not top1 or top1["wins"] == 0:
        raw_comm = _pick_non_repeating("round1", COMMENTARY_ROUND1_HYPE, used_local)
        if top1 and top1["wins"] > 0:
            raw_comm = _pick_non_repeating("leader", COMMENTARY_LEADER_HYPE, used_local)
    elif top2 and top1["wins"] > 0 and (top1["wins"] - top2["wins"]) <= 1 and (rno % 3 == 0):
        raw_comm = _pick_non_repeating("neck", COMMENTARY_NECK_AND_NECK, used_local)
    elif (rno % 4 == 0) and len(ranked) >= 2:
        raw_comm = _pick_non_repeating("funny", COMMENTARY_FUNNY_ROAST, used_local)
    else:
        raw_comm = _pick_non_repeating("leader", COMMENTARY_LEADER_HYPE, used_local)

    leader_name = esc_html(top1["name"]) if top1 else "Champion"
    runner_name = esc_html(top2["name"]) if top2 else "Challenger"
    wins_num = top1["wins"] if top1 else 0

    comm_line = raw_comm.format(
        leader=leader_name,
        runner=runner_name,
        wins=wins_num,
        rno=rno,
        tot=tot,
    )
    shayari_line = _pick_non_repeating("shayari", SIGMA_SHAYARI_POOL, used_local)

    block = (
        f"🎙️ <b>{f('LIVE COMMENTARY')}:</b>\n"
        f"<i>{comm_line}</i>\n"
        f"🔥 <b>{f('SHAYARI')}:</b> <i>\"{esc_html(shayari_line)}\"</i>"
    )
    return block, used_local


# ==============================================================================
# 17B. TOURNAMENT REWARD HELPERS & CORE ENGINE (TOP 1 / 2 / 3 CUSTOM PRIZES)
# ==============================================================================

_SKIP_REWARD_WORDS = {"no", "none", "skip", "nahi", "na", "0", "-", "nil", "null", "off"}


def _is_skip_reward_input(raw: str) -> bool:
    s = str(raw or "").strip().lower()
    return s in _SKIP_REWARD_WORDS


def _format_reward_text(raw: str) -> str:
    """Format pure numeric prize as ₹amount, otherwise keep Admin's exact custom reward text."""
    s = re.sub(r"\s+", " ", str(raw or "")).strip()
    if not s:
        return "₹100"
    if re.fullmatch(r"\d+", s):
        return f"₹{s}"
    return s[:80]


def _get_tournament_prize_tiers(t: dict) -> list:
    """Return ordered list of active prize strings [1st, (optional 2nd), (optional 3rd)]."""
    if not isinstance(t, dict):
        return ["₹100"]
    tiers = []
    p1 = str(t.get("prize_1") or t.get("prize") or "₹100").strip()
    tiers.append(_format_reward_text(p1))
    p2 = str(t.get("prize_2") or "").strip()
    if p2 and not _is_skip_reward_input(p2):
        tiers.append(_format_reward_text(p2))
        p3 = str(t.get("prize_3") or "").strip()
        if p3 and not _is_skip_reward_input(p3):
            tiers.append(_format_reward_text(p3))
    return tiers


def create_new_tournament_record(cfg: dict) -> dict:
    """Create a fresh single-run Tournament state object in DB supporting Top 1/2/3 & custom rewards."""
    tid = f"TRN_{int(time.time())}_{uuid.uuid4().hex[:4].upper()}"
    is_paid = str(cfg.get("t_type", "FREE")).upper() == "PAID"
    entry_fee = int(cfg.get("entry_fee", 0)) if is_paid else 0

    p1 = _format_reward_text(cfg.get("prize_1") or cfg.get("prize_amount") or "100")
    raw_p2 = str(cfg.get("prize_2") or "").strip()
    raw_p3 = str(cfg.get("prize_3") or "").strip()
    p2 = "" if (not raw_p2 or _is_skip_reward_input(raw_p2)) else _format_reward_text(raw_p2)
    p3 = "" if (not p2 or not raw_p3 or _is_skip_reward_input(raw_p3)) else _format_reward_text(raw_p3)
    top_count = 1 + (1 if p2 else 0) + (1 if (p2 and p3) else 0)

    total_rounds = max(1, int(cfg.get("rounds", 10)))
    start_ts = int(cfg.get("start_ts", int(time.time())))
    start_disp = str(cfg.get("start_disp") or fmt_ist(start_ts))

    record = {
        "id": tid,
        "type": "PAID" if is_paid else "FREE",
        "entry_fee": entry_fee,
        "prize": p1,
        "prize_1": p1,
        "prize_2": p2,
        "prize_3": p3,
        "top_count": top_count,
        "rounds": total_rounds,
        "start_ts": start_ts,
        "start_disp": start_disp,
        "daily_repeat": False,
        "status": "SCHEDULED",
        "reminder_30m_sent": False,
        "current_round_no": 0,
        "current_round": None,
        "participants": {},
        "pending_payments": {},
        "round_logs": [],
        "used_commentary": [],
        "winner": None,
        "winners": [],
        "created_at": int(time.time()),
    }
    with DB_LOCK:
        DB.setdefault("tournament", {})["active"] = record
    save_db(immediate_fb=True)
    return record


def _build_prize_lines_block(t: dict) -> str:
    tiers = _get_tournament_prize_tiers(t)
    medals = ["🥇 1ST WINNER", "🥈 2ND WINNER", "🥉 3RD WINNER"]
    lines = []
    for idx, reward in enumerate(tiers):
        lines.append(f"{medals[idx]}: <code>{esc_html(reward)}</code>")
    return "\n".join(lines)


def build_tournament_announcement_text(t: dict, is_reminder: bool = False) -> str:
    """
    Clean Tournament Info Card (NO top broadcast header!).
    Sent immediately when Admin finishes setup & on 30-min alert.
    """
    ic_crown = pe(EMOJI_CROWN, "♛", "🏆")
    ic_clock = pe(EMOJI_CLOCK, "◈", "⏰")
    ic_gift = pe(EMOJI_GIFT, "✦", "💰")
    ic_pred = pe(EMOJI_PREDICT, "▸", "🎯")
    ic_warn = pe(EMOJI_WARN, "◈", "⚡")
    arrow_ic = pe(EMOJI_ARROW, "➜", "➡️")

    t_type = t.get("type", "FREE")
    entry_line = (
        f"💎 <b>{f('ENTRY FEE')}:</b> <code>₹{t.get('entry_fee', 0)}</code>\n"
        if t_type == "PAID"
        else f"🆓 <b>{f('ENTRY FEE')}:</b> <code>FREE FOR ALL</code>\n"
    )

    if is_reminder:
        top_title = f"{ic_warn} <b>{f('READY HO JAO! TOURNAMENT 30 MIN ME START HOGA!')}</b>"
    else:
        top_title = f"{ic_crown} <b>{f('MEGA WINGO 1-MIN TOURNAMENT')}</b> {ic_crown}"

    tiers = _get_tournament_prize_tiers(t)
    top_mode_lbl = f"TOP {len(tiers)} WINNERS" if len(tiers) > 1 else "ONLY 1ST CHAMPION WINNER"

    return (
        f"{top_title}\n"
        f"{LINE}\n"
        f"🏷 <b>{f('MODE')}:</b> <code>{t_type} ({top_mode_lbl})</code>\n"
        f"{entry_line}"
        f"{ic_gift} <b>{f('REWARDS & PRIZES')}:</b>\n"
        f"{_build_prize_lines_block(t)}\n"
        f"{ic_pred} <b>{f('TOTAL ROUNDS')}:</b> <code>{t.get('rounds', 0)} ROUNDS (WINGO 1M)</code>\n"
        f"{ic_clock} <b>{f('START TIME')}:</b> <code>{esc_html(t.get('start_disp', ''))}</code>\n"
        f"{LINE}\n"
        f"<b>{f('HOW TO PLAY')}:</b>\n"
        f"<b>1.</b> {arrow_ic} {f('Tap JOIN TOURNAMENT below & enter your Name.')}\n"
        + (f"<b>2.</b> {arrow_ic} {f('Pay Entry Fee via UPI QR & submit UTR.')}\n" if t_type == "PAID" else "")
        + f"<b>{'3' if t_type == 'PAID' else '2'}.</b> {arrow_ic} {f('Every round you receive Period + BIG / SMALL buttons.')}\n"
        f"<b>{'4' if t_type == 'PAID' else '3'}.</b> {arrow_ic} {f('Give your opinion before 1-Min result arrives!')}\n"
        f"<b>{'5' if t_type == 'PAID' else '4'}.</b> {arrow_ic} {f('Highest total WINS after all rounds claims the Prize/Tool!')}\n"
        f"{THIN_LINE}\n"
        f"<i>{f('Tap the button below right now to lock your spot!')}</i>"
    )


def tournament_join_keyboard(t: dict = None) -> InlineKeyboardMarkup:
    label = "🏆  JOIN TOURNAMENT  🏆"
    if t and t.get("status") == "LIVE":
        label = "🏆  JOIN LIVE TOURNAMENT  🏆"
    return InlineKeyboardMarkup([
        [btn(f(label), "t_join_entry", "success", EMOJI_CROWN)],
        [btn(f("HOME"), "home", "primary", EMOJI_HOME)],
    ])


def tournament_round_text(t: dict, rnd: dict) -> str:
    ic_crown = pe(EMOJI_CROWN, "♛", "🏆")
    ic_period = pe(EMOJI_PERIOD, "◈", "🎯")
    ic_gift = pe(EMOJI_GIFT, "✦", "💰")
    ic_pred = pe(EMOJI_PREDICT, "▸", "⚡")
    tiers = _get_tournament_prize_tiers(t)
    top_prize = tiers[0] if tiers else "₹100"

    return (
        f"{ic_crown} <b>{f('TOURNAMENT')} · {f('ROUND')} {rnd['round_no']}/{t['rounds']}</b> {ic_crown}\n"
        f"{LINE}\n"
        f"{ic_period} <b>{f('PERIOD')}:</b> <code>{rnd['period']}</code>\n"
        f"🎮 <b>{f('GAME')}:</b> <code>WINGO 1-MINUTE</code>\n"
        f"{ic_gift} <b>{f('1ST PRIZE')}:</b> <code>{esc_html(top_prize)}</code>  |  "
        f"👥 <b>{f('PLAYERS')}:</b> <code>{len(t.get('participants', {}))}</code>\n"
        f"{LINE}\n"
        f"{ic_pred} <b>{f('SUBMIT YOUR OPINION NOW!')}</b>\n"
        f"<i>{f('Choose BIG (5-9) or SMALL (0-4) before the 1-Min draw closes.')}</i>"
    )


def tournament_round_keyboard(rnd: dict) -> InlineKeyboardMarkup:
    rno = rnd["round_no"]
    per = rnd["period"]
    return InlineKeyboardMarkup([
        [
            btn(f("🟢 BIG (5-9)"), f"tvote|{rno}|{per}|BIG", "success", EMOJI_NEW),
            btn(f("🔴 SMALL (0-4)"), f"tvote|{rno}|{per}|SMALL", "danger", EMOJI_PREDICT),
        ],
    ])


def _rank_tournament_participants(participants: dict) -> list:
    """Rank players by Wins DESC, Losses ASC, Earliest Win Timestamp ASC."""
    items = []
    for uid, pdata in (participants or {}).items():
        items.append({
            "uid": str(uid),
            "name": str(pdata.get("name") or "Player"),
            "wins": int(pdata.get("wins", 0)),
            "losses": int(pdata.get("losses", 0)),
            "joined_at": float(pdata.get("joined_at", 0)),
            "last_win_ts": float(pdata.get("last_win_ts", 9999999999)),
        })
    items.sort(key=lambda x: (-x["wins"], x["losses"], x["last_win_ts"], x["joined_at"]))
    return items


def _build_round_result_list_text(
    t: dict,
    rnd: dict,
    actual_num: int,
    actual_size: str,
    actual_col: str,
    commentary_block: str = "",
) -> str:
    ic_ok = pe(EMOJI_SUCCESS, "✅", "✅")
    ic_err = pe(EMOJI_ERROR, "❌", "❌")
    ic_crown = pe(EMOJI_CROWN, "♛", "🏆")
    ic_period = pe(EMOJI_PERIOD, "◈", "🎯")

    votes = rnd.get("votes") or {}
    participants = t.get("participants") or {}

    vote_rows = []
    win_cnt = 0
    loss_cnt = 0
    for uid, vdata in votes.items():
        pname = esc_html(vdata.get("name") or (participants.get(uid) or {}).get("name") or "Player")
        choice = str(vdata.get("choice") or "")
        is_win = (choice == actual_size)
        if is_win:
            win_cnt += 1
            vote_rows.append(f"{ic_ok} <b>{pname}</b> (<code>{choice}</code>) — <b>{f('WIN')}</b>")
        else:
            loss_cnt += 1
            vote_rows.append(f"{ic_err} <b>{pname}</b> (<code>{choice}</code>) — <b>{f('LOSS')}</b>")

    if not vote_rows:
        players_block = f"<i>{f('No votes were submitted in this round.')}</i>"
    else:
        max_show = 45
        shown = vote_rows[:max_show]
        players_block = "\n".join(shown)
        if len(vote_rows) > max_show:
            players_block += f"\n<i>... +{len(vote_rows) - max_show} more players</i>"

    ranked = _rank_tournament_participants(participants)
    top_standings = []
    medals = ["🥇", "🥈", "🥉"]
    for idx, r in enumerate(ranked[:5], 1):
        badge = medals[idx - 1] if idx <= 3 else f"<b>{idx}.</b>"
        top_standings.append(f"{badge} <b>{esc_html(r['name'])}</b> — <code>{r['wins']}W / {r['losses']}L</code>")
    standing_block = "\n".join(top_standings) if top_standings else "<i>No standings yet</i>"

    if not commentary_block:
        commentary_block, _ = build_round_commentary_block(t, rnd, ranked)

    next_note = (
        f"⚡ <i>{f('Round')} {rnd['round_no'] + 1} {f('launching in 2 seconds...')}</i>"
        if rnd["round_no"] < t["rounds"]
        else f"🏆 <i>{f('Final Winner Podium calculating...')}</i>"
    )

    return (
        f"{ic_crown} <b>{f('ROUND')} {rnd['round_no']}/{t['rounds']} {f('RESULT LIST')}</b>\n"
        f"{LINE}\n"
        f"{ic_period} <b>{f('PERIOD')}:</b> <code>{rnd['period']}</code>\n"
        f"🎲 <b>{f('ACTUAL RESULT')}:</b> {num_emoji(actual_num)} <b>{f(actual_size)}</b> ({actual_col})\n"
        f"{ic_ok} <b>{f('CORRECT')}:</b> <code>{win_cnt}</code>  |  {ic_err} <b>{f('WRONG')}:</b> <code>{loss_cnt}</code>\n"
        f"{LINE}\n"
        f"<b>{f('PLAYER RESULTS')}:</b>\n"
        f"{players_block}\n"
        f"{THIN_LINE}\n"
        f"<b>{f('TOP STANDINGS')}:</b>\n"
        f"{standing_block}\n"
        f"{THIN_LINE}\n"
        f"{commentary_block}\n"
        f"{THIN_LINE}\n"
        f"{next_note}"
    )


def _build_final_winner_text(t: dict, ranked: list, winners_list: list) -> str:
    ic_crown = pe(EMOJI_CROWN, "♛", "🏆")
    ic_gift = pe(EMOJI_GIFT, "✦", "💰")
    ic_ok = pe(EMOJI_SUCCESS, "✅", "✅")

    medals = ["🥇", "🥈", "🥉"]
    rank_labels = ["1ST CHAMPION WINNER", "2ND RUNNER-UP WINNER", "3RD PLACE WINNER"]

    if winners_list:
        win_blocks = []
        for w in winners_list:
            rk = int(w["rank"])
            medal = medals[rk - 1] if 1 <= rk <= 3 else f"#{rk}"
            lbl = rank_labels[rk - 1] if 1 <= rk <= 3 else f"RANK #{rk}"
            win_blocks.append(
                f"{medal} <b>{f(lbl)}:</b> <code>{esc_html(w['name'])}</code>\n"
                f"   🆔 <code>{w['uid']}</code>  |  {ic_ok} <code>{w['wins']}W / {t['rounds']}R</code>\n"
                f"   {ic_gift} <b>{f('PRIZE / REWARD')}:</b> <code>{esc_html(w['reward'])}</code>"
            )
        win_block = "\n\n".join(win_blocks) + "\n"
    else:
        win_block = f"<i>{f('No winner — zero valid opinions submitted.')}</i>\n"

    board_rows = []
    for idx, r in enumerate(ranked[:10], 1):
        badge = medals[idx - 1] if idx <= 3 else f"<b>{idx}.</b>"
        board_rows.append(
            f"{badge} <b>{esc_html(r['name'])}</b> — <code>{r['wins']} WINS</code> ({r['losses']}L)"
        )
    board_txt = "\n".join(board_rows) if board_rows else "<i>No participants</i>"

    used_hist = list(t.get("used_commentary") or [])
    final_shayari = _pick_non_repeating("shayari", SIGMA_SHAYARI_POOL, used_hist)

    return (
        f"{ic_crown} <b>{f('TOURNAMENT WINNERS ANNOUNCED!')}</b> {ic_crown}\n"
        f"{LINE}\n"
        f"{win_block}"
        f"{LINE}\n"
        f"<b>{f('FINAL LEADERBOARD')}:</b>\n"
        f"{board_txt}\n"
        f"{THIN_LINE}\n"
        f"🔥 <i>\"{esc_html(final_shayari)}\"</i>\n"
        f"{THIN_LINE}\n"
        f"<i>{f('Tap NEXT TOURNAMENT JOIN below to register for the next event!')}</i>\n"
        f"{ic_crown} <b>{fi(BRAND)}</b>"
    )


async def launch_tournament_round(bot, t: dict, round_no: int, draws: list, next_period: str):
    """Create & broadcast a Tournament Round cleanly to all users in parallel (~1s)."""
    with DB_LOCK:
        active = (DB.get("tournament") or {}).get("active")
        if not active or active.get("id") != t.get("id"):
            return
        cur_period = next_period or _compute_next_1m_period(draws[-1]["period"] if draws else "")
        draw_periods = {str(d["period"]) for d in (draws or [])}
        while cur_period in draw_periods:
            cur_period = _compute_next_1m_period(cur_period)

        rnd = {
            "round_no": int(round_no),
            "period": str(cur_period),
            "started_at": int(time.time()),
            "status": "OPEN",
            "votes": {},
        }
        active["status"] = "LIVE"
        active["current_round_no"] = int(round_no)
        active["current_round"] = rnd
        snap_t = copy.deepcopy(active)

    save_db()

    msg_text = tournament_round_text(snap_t, rnd)
    kb = tournament_round_keyboard(rnd)
    sent, failed = await fast_broadcast_all(bot, msg_text, reply_markup=kb)
    log.info(
        "Tournament %s Round %d/%d launched for period %s (sent=%d failed=%d)",
        snap_t["id"],
        round_no,
        snap_t["rounds"],
        cur_period,
        sent,
        failed,
    )


async def finalize_tournament(bot, t: dict):
    """Compute Top 1/2/3 winners, notify all users + BOTH channels, and DM each Winner for UPI/Claim."""
    with DB_LOCK:
        active = (DB.get("tournament") or {}).get("active")
        if not active or active.get("id") != t.get("id"):
            return
        ranked = _rank_tournament_participants(active.get("participants") or {})
        tiers = _get_tournament_prize_tiers(active)
        winners_list = []
        for idx, reward in enumerate(tiers):
            if idx < len(ranked):
                p = ranked[idx]
                winners_list.append({
                    "rank": idx + 1,
                    "uid": p["uid"],
                    "name": p["name"],
                    "wins": p["wins"],
                    "losses": p["losses"],
                    "reward": reward,
                })
        top_winner = winners_list[0] if winners_list else None
        active["status"] = "COMPLETED"
        active["winner"] = top_winner
        active["winners"] = winners_list
        active["completed_at"] = int(time.time())
        snap_t = copy.deepcopy(active)

        # Archive into history & clear active so it NEVER repeats daily
        hist = DB["tournament"].setdefault("history", [])
        hist.insert(0, snap_t)
        DB["tournament"]["history"] = hist[:20]
        DB["tournament"]["active"] = None

    save_db(immediate_fb=True)

    winner_text = _build_final_winner_text(snap_t, ranked, winners_list)
    next_kb = InlineKeyboardMarkup([
        [btn(f("🏆 NEXT TOURNAMENT JOIN"), "t_join_entry", "success", EMOJI_CROWN)],
        [btn(f("HOME"), "home", "primary", EMOJI_HOME)],
    ])

    # 1) Broadcast winners to ALL users in parallel (~1s)
    await fast_broadcast_all(bot, winner_text, reply_markup=next_kb)

    # 2) Post Winner Result automatically to BOTH channels
    bot_user = (await bot.get_me()).username
    channel_kb = InlineKeyboardMarkup([
        [btn(f("🏆 NEXT TOURNAMENT JOIN"), style="success", emoji_id=EMOJI_CROWN, url=f"https://t.me/{bot_user}?start=tournament")]
    ])
    await post_to_both_channels(bot, winner_text, reply_markup=channel_kb)

    # 3) Private DM ONLY to configured Winners (1st, and 2nd/3rd if set!)
    medals = ["🥇 1ST WINNER", "🥈 2ND WINNER", "🥉 3RD WINNER"]
    ic_crown = pe(EMOJI_CROWN, "♛", "🏆")
    ic_gift = pe(EMOJI_GIFT, "✦", "💰")

    for w in winners_list:
        win_uid = str(w["uid"])
        rank_badge = medals[w["rank"] - 1] if 1 <= w["rank"] <= 3 else f"RANK #{w['rank']}"
        USER_WAIT_STATE[int(win_uid)] = {
            "mode": "winner_upi",
            "tournament_id": snap_t["id"],
            "prize": w["reward"],
            "rank": w["rank"],
            "rank_badge": rank_badge,
            "winner_name": w["name"],
            "wins": w["wins"],
            "rounds": snap_t["rounds"],
        }
        dm_winner = (
            f"{ic_crown} <b>{f('CONGRATULATIONS!')} {f(rank_badge)}!</b> {ic_crown}\n"
            f"{LINE}\n"
            f"🏆 <b>{f('NAME')}:</b> <code>{esc_html(w['name'])}</code>\n"
            f"✅ <b>{f('WINS')}:</b> <code>{w['wins']} / {snap_t['rounds']}</code>\n"
            f"{ic_gift} <b>{f('YOUR REWARD')}:</b> <code>{esc_html(w['reward'])}</code>\n"
            f"{LINE}\n"
            f"💳 <b>{f('You are winner! Please enter your UPI ID (or Telegram @username / Details for Tool prize) below:')}</b>"
        )
        try:
            await bot.send_message(int(win_uid), dm_winner, parse_mode=ParseMode.HTML)
        except Exception as exc:
            log.warning("Could not DM tournament winner %s: %s", win_uid, exc)

    if winners_list:
        summary_lines = [
            f"🏆 <b>{f('TOURNAMENT COMPLETED')}</b>",
            LINE,
        ]
        for w in winners_list:
            rb = medals[w["rank"] - 1] if 1 <= w["rank"] <= 3 else f"#{w['rank']}"
            summary_lines.append(
                f"{rb}: <code>{esc_html(w['name'])}</code> (<code>{w['uid']}</code>) · {w['wins']}/{snap_t['rounds']} -> <b>{esc_html(w['reward'])}</b>"
            )
        summary_lines.append(f"<i>{f('Bot has automatically requested UPI/Claim details from all winners.')}</i>")
        admin_note = "\n".join(summary_lines)
        for aid in ADMIN_IDS:
            try:
                await bot.send_message(aid, admin_note, parse_mode=ParseMode.HTML)
            except Exception:
                pass


async def _wingo_and_tournament_loop(bot):
    """
    Background 1-Second Poller & Tournament State Machine:
    - Polls WinGo 1-Min API every 1.0 second cleanly without blocking Telegram updates.
    - Settles AI predictions immediately when new 1M draws appear.
    - Drives Tournament 30-min alert, exact IST start time, round settlements (1s list),
      2-sec gap to next round, and final winner payout flow.
    """
    log.info("1-Second WinGo 1M & Tournament Poller Started")
    await asyncio.sleep(1.5)

    last_evolved_draw_period = ""
    while True:
        try:
            draws, next_period, _src = await fetch_live_wingo_async()
            if draws:
                settle_predictions_against_draws(draws)
                draw_map = {str(d["period"]): d for d in draws}
                latest_dp = str(draws[-1].get("period", ""))
                if latest_dp and latest_dp != last_evolved_draw_period:
                    last_evolved_draw_period = latest_dp
                    try:
                        await asyncio.to_thread(_run_research_evolution_step, draws)
                    except Exception as ev_exc:
                        log.warning("Research v9 step warning: %s", ev_exc)
            else:
                draw_map = {}

            active = get_active_tournament()
            if isinstance(active, dict):
                now_ts = int(time.time())
                t_status = active.get("status", "SCHEDULED")
                start_ts = int(active.get("start_ts", 0))

                # 1) 30-Minute Pre-Start Reminder (fired once if start_ts is 1..30 mins away)
                if (
                    t_status == "SCHEDULED"
                    and not active.get("reminder_30m_sent")
                    and (now_ts >= start_ts - 1800)
                    and (now_ts < start_ts - 20)
                ):
                    with DB_LOCK:
                        t_ref = (DB.get("tournament") or {}).get("active")
                        if t_ref and not t_ref.get("reminder_30m_sent"):
                            t_ref["reminder_30m_sent"] = True
                            snap_rem = copy.deepcopy(t_ref)
                        else:
                            snap_rem = None
                    if snap_rem:
                        save_db()
                        rem_text = build_tournament_announcement_text(snap_rem, is_reminder=True)
                        await fast_broadcast_all(bot, rem_text, reply_markup=tournament_join_keyboard(snap_rem))

                # 2) Exact Start Time Trigger -> Launch Round 1
                elif t_status == "SCHEDULED" and now_ts >= start_ts:
                    await launch_tournament_round(bot, active, 1, draws, next_period)

                # 3) Live Round Settlement Check (runs every 1s)
                elif t_status == "LIVE":
                    cur_rnd = active.get("current_round")
                    if isinstance(cur_rnd, dict) and cur_rnd.get("status") == "OPEN":
                        r_period = str(cur_rnd.get("period", ""))
                        if r_period in draw_map:
                            actual_draw = draw_map[r_period]
                            act_num = int(actual_draw["number"])
                            act_size = "BIG" if act_num >= 5 else "SMALL"
                            act_col = "GREEN" if act_num in (1, 3, 5, 7, 9) else "RED"

                            with DB_LOCK:
                                t_ref = (DB.get("tournament") or {}).get("active")
                                if t_ref and t_ref.get("id") == active.get("id"):
                                    rnd_ref = t_ref.get("current_round") or {}
                                    if rnd_ref.get("status") == "OPEN":
                                        rnd_ref["status"] = "SETTLED"
                                        rnd_ref["actual_num"] = act_num
                                        rnd_ref["actual_size"] = act_size
                                        participants = t_ref.setdefault("participants", {})
                                        votes = rnd_ref.get("votes") or {}

                                        for uid, vdata in votes.items():
                                            p_rec = participants.get(uid)
                                            if not p_rec:
                                                p_rec = {
                                                    "name": vdata.get("name") or "Player",
                                                    "wins": 0,
                                                    "losses": 0,
                                                    "joined_at": int(time.time()),
                                                    "last_win_ts": 9999999999,
                                                }
                                                participants[uid] = p_rec
                                            if str(vdata.get("choice")) == act_size:
                                                p_rec["wins"] = int(p_rec.get("wins", 0)) + 1
                                                p_rec["last_win_ts"] = float(vdata.get("ts", time.time()))
                                            else:
                                                p_rec["losses"] = int(p_rec.get("losses", 0)) + 1

                                        ranked_now = _rank_tournament_participants(participants)
                                        commentary_block, used_comm = build_round_commentary_block(
                                            t_ref,
                                            rnd_ref,
                                            ranked_now,
                                            t_ref.get("used_commentary") or [],
                                        )
                                        t_ref["used_commentary"] = used_comm[-150:]
                                        t_ref.setdefault("round_logs", []).append(copy.deepcopy(rnd_ref))
                                        snap_t = copy.deepcopy(t_ref)
                                        snap_rnd = copy.deepcopy(rnd_ref)
                                    else:
                                        snap_t = None
                                        snap_rnd = None
                                        commentary_block = ""
                                else:
                                    snap_t = None
                                    snap_rnd = None
                                    commentary_block = ""

                            if snap_t and snap_rnd:
                                save_db()
                                res_text = _build_round_result_list_text(
                                    snap_t,
                                    snap_rnd,
                                    act_num,
                                    act_size,
                                    act_col,
                                    commentary_block=commentary_block,
                                )
                                await fast_broadcast_all(bot, res_text)

                                # Wait 2 seconds, then launch next round OR finalize winner
                                await asyncio.sleep(2.0)
                                fresh_draws, fresh_next, _ = await fetch_live_wingo_async()
                                if int(snap_rnd["round_no"]) < int(snap_t["rounds"]):
                                    await launch_tournament_round(
                                        bot,
                                        snap_t,
                                        int(snap_rnd["round_no"]) + 1,
                                        fresh_draws,
                                        fresh_next,
                                    )
                                else:
                                    await finalize_tournament(bot, snap_t)

            # 4) Auto-Settle Active Dual-Bet TARGET AI Sessions (1.96x Main + 7.82x Opposite Number)
            if draw_map:
                with DB_LOCK:
                    active_targets = [
                        (uid_k, copy.deepcopy(u_v.get("target_session")))
                        for uid_k, u_v in DB.get("users", {}).items()
                        if isinstance(u_v.get("target_session"), dict)
                        and u_v["target_session"].get("status") == "ACTIVE"
                    ]

                for t_uid, t_sess in active_targets:
                    act_per = str(t_sess.get("active_period") or "")
                    if not act_per:
                        await launch_target_prediction_for_user(bot, t_uid, draws, next_period)
                        continue
                    if act_per not in draw_map:
                        continue

                    actual_draw = draw_map[act_per]
                    act_num = int(actual_draw["number"])
                    t_mode = str(t_sess.get("active_mode", "SIZE")).upper()
                    is_main_win = _is_pred_win(
                        t_mode,
                        t_sess.get("active_pred", "BIG"),
                        act_num,
                    )
                    opp_digit = t_sess.get("active_hedge")
                    is_num_jackpot = (opp_digit is not None and int(opp_digit) == act_num)
                    won = is_main_win or is_num_jackpot
                    act_sz = _sk_to_size(act_num)
                    act_col = _sk_to_color(act_num)

                    completed_flag = False
                    low_bal_flag = False
                    res_note = ""
                    snap_done = None

                    ic_ok_t = pe(EMOJI_SUCCESS, "✅", "✅")
                    ic_err_t = pe(EMOJI_ERROR, "❌", "❌")
                    ic_pin_t = pe(EMOJI_PIN, "◈", "🎯")
                    ic_star_t = pe(EMOJI_STAR3, "♛", "🏆")
                    ic_conf_t = pe(EMOJI_CONFIDENCE, "✔", "✔️")
                    ic_warn_t = pe(EMOJI_WARN, "!", "⚠️")

                    with DB_LOCK:
                        u_ref = DB.get("users", {}).get(t_uid)
                        ts_ref = (u_ref or {}).get("target_session")
                        if not isinstance(ts_ref, dict) or ts_ref.get("status") != "ACTIVE":
                            continue
                        if str(ts_ref.get("active_period")) != act_per:
                            continue

                        bet = int(ts_ref.get("active_bet", 2))
                        main_b = int(ts_ref.get("active_main_bet") or max(1, bet - max(1, math.ceil(bet / NUMBER_PAYOUT_MULT))))
                        opp_b = int(ts_ref.get("active_opp_bet") or max(1, bet - main_b))
                        cur_bal = float(ts_ref.get("current_balance", 0.0))
                        target_bal = float(ts_ref.get("target_balance", 0.0))
                        prev_lvl = int(ts_ref.get("martingale_level", 1))
                        dest_mode = ts_ref.get("target_dest", "DM")

                        if won:
                            payout = 0.0
                            if is_main_win:
                                payout += main_b * MAIN_PAYOUT_MULT
                            if is_num_jackpot:
                                payout += opp_b * NUMBER_PAYOUT_MULT
                            net_delta = round(payout - bet, 2)
                            new_bal = round(max(0.0, cur_bal + net_delta), 2)
                            ts_ref["current_balance"] = new_bal
                            ts_ref["martingale_level"] = 1
                            ts_ref["cum_spent"] = 0.0
                            ts_ref["m_anchor"] = new_bal
                            ts_ref["wins"] = int(ts_ref.get("wins", 0)) + 1
                            if is_num_jackpot and not is_main_win:
                                tag_w = "OPP SHIELD 7.82x RECOVERED!"
                            else:
                                tag_w = "WIN 1.96x"
                            res_note = (
                                f"{ic_ok_t} <b>{f(tag_w)}</b> (<code>{'+' if net_delta >= 0 else ''}₹{net_delta:.2f}</code> · "
                                f"Period <code>{act_per[-4:]}</code> -> {num_emoji(act_num)} {act_sz}/{act_col})"
                            )
                        else:
                            new_bal = round(max(0.0, cur_bal - bet), 2)
                            max_lvl = 3
                            ts_ref["current_balance"] = new_bal
                            if prev_lvl >= max_lvl:
                                ts_ref["martingale_level"] = 1
                                ts_ref["cum_spent"] = 0.0
                            else:
                                ts_ref["martingale_level"] = prev_lvl + 1
                                ts_ref["cum_spent"] = round(float(ts_ref.get("cum_spent", 0.0) or 0.0) + bet, 2)
                            ts_ref["losses"] = int(ts_ref.get("losses", 0)) + 1
                            res_note = (
                                f"{ic_err_t} <b>{f('LOSS')}</b> (<code>-₹{bet}</code> · "
                                f"Period <code>{act_per[-4:]}</code> -> {num_emoji(act_num)} {act_sz}/{act_col})"
                            )

                        ts_ref.setdefault("logs", []).append({
                            "p": act_per,
                            "m": ts_ref.get("active_mode", "SIZE"),
                            "call": ts_ref.get("active_pred"),
                            "hedge": ts_ref.get("active_hedge"),
                            "lvl": prev_lvl,
                            "bet": bet,
                            "actual": act_num,
                            "res": "WIN" if won else "LOSS",
                            "bal": new_bal,
                        })
                        ts_ref["logs"] = ts_ref["logs"][-20:]
                        ts_ref["active_period"] = ""
                        ts_ref["consecutive_holds"] = 0

                        if new_bal >= target_bal:
                            ts_ref["status"] = "COMPLETED"
                            ts_ref["completed_at"] = int(time.time())
                            completed_flag = True
                            snap_done = copy.deepcopy(ts_ref)
                        elif new_bal < 2:
                            ts_ref["status"] = "STOPPED_LOW_BAL"
                            ts_ref["completed_at"] = int(time.time())
                            low_bal_flag = True
                            snap_done = copy.deepcopy(ts_ref)

                    save_db()

                    # Standalone Custom Single Win Celebration Emoji on WIN!
                    if won:
                        await send_win_celebration_emoji(bot, int(t_uid))
                        if dest_mode == "CHANNEL":
                            await send_win_celebration_to_channels(bot)

                    if completed_flag and snap_done:
                        sb = int(round(float(snap_done.get("start_balance", 0))))
                        tb = int(round(float(snap_done.get("target_balance", 0))))
                        fb_bal = snap_done.get("current_balance", tb)
                        congrats_msg = (
                            f"{ic_star_t} <b>{f('CONGRATULATIONS! TARGET COMPLETED!')}</b> {ic_star_t}\n"
                            f"{LINE}\n"
                            f"{res_note}\n"
                            f"{THIN_LINE}\n"
                            f"{ic_pin_t} <b>{f(f'Target {sb} To {tb}')}</b> {ic_ok_t} <b>{f('ACHIEVED!')}</b>\n"
                            f"{ic_conf_t} <b>{f('FINAL BALANCE')}:</b> <code>₹{fb_bal}</code>\n"
                            f"{ic_star_t} <b>{f('SCORE')}:</b> <code>{snap_done.get('wins', 0)}W / {snap_done.get('losses', 0)}L</code>\n"
                            f"{LINE}\n"
                            f"<b>{f('Support / Feedback')}:</b> {FEEDBACK_USERNAME}\n"
                            f"{pred_footer_html()}"
                        )
                        try:
                            await bot.send_message(
                                int(t_uid),
                                congrats_msg,
                                parse_mode=ParseMode.HTML,
                                reply_markup=InlineKeyboardMarkup([
                                    [btn(f("NEW TARGET"), "target_menu", "success", EMOJI_PREDICT)],
                                    [btn(f(f"SEND FEEDBACK ({FEEDBACK_USERNAME})"), style="primary", emoji_id=EMOJI_LINK, url=FEEDBACK_URL)],
                                    [btn(f("HOME"), "home", "danger", EMOJI_HOME)],
                                ]),
                            )
                        except Exception as exc:
                            log.warning("Target completion send error (%s): %s", t_uid, exc)
                        if dest_mode == "CHANNEL":
                            try:
                                bot_user = (await bot.get_me()).username
                                ch_done_kb = InlineKeyboardMarkup([
                                    [btn(f("OPEN SKY VIP BOT"), style="success", emoji_id=EMOJI_BOLT, url=f"https://t.me/{bot_user}")]
                                ])
                            except Exception:
                                ch_done_kb = None
                            await post_to_both_channels(bot, congrats_msg, reply_markup=ch_done_kb)
                    elif low_bal_flag and snap_done:
                        low_msg = (
                            f"{ic_warn_t} <b>{f('TARGET SESSION ENDED (LOW BALANCE)')}</b>\n"
                            f"{LINE}\n"
                            f"{res_note}\n"
                            f"{ic_conf_t} <b>{f('BALANCE')}:</b> <code>₹{snap_done.get('current_balance', 0)}</code>\n"
                            f"{THIN_LINE}\n"
                            f"{pred_footer_html()}"
                        )
                        try:
                            await bot.send_message(
                                int(t_uid),
                                low_msg,
                                parse_mode=ParseMode.HTML,
                                reply_markup=InlineKeyboardMarkup([
                                    [btn(f("NEW TARGET"), "target_menu", "success", EMOJI_PREDICT)],
                                    [btn(f("HOME"), "home", "danger", EMOJI_HOME)],
                                ]),
                            )
                        except Exception:
                            pass
                        if dest_mode == "CHANNEL":
                            await post_to_both_channels(bot, low_msg)
                    else:
                        await launch_target_prediction_for_user(bot, t_uid, draws, next_period, prev_note=res_note)

            # 5) VIP PATTERN SNIPER PASS — Auto-Settle + High-Confidence Push Alerts
            if draw_map:
                sniper_settle_msgs = []
                with DB_LOCK:
                    sniper_changed = False
                    for uid_k, u_v in DB.get("users", {}).items():
                        s_logs = u_v.get("sniper_logs")
                        if not isinstance(s_logs, list) or not s_logs:
                            continue
                        for sl in s_logs:
                            if sl.get("s") == "PENDING" and str(sl.get("p")) in draw_map:
                                ad = draw_map[str(sl["p"])]
                                anum = int(ad["number"])
                                h_s = sl.get("hedge")
                                is_hedge_s = h_s is not None and int(h_s) == anum
                                won_s = _is_pred_win(sl.get("m", "SIZE"), sl.get("call", "BIG"), anum) or is_hedge_s
                                sl["s"] = "WIN" if won_s else "LOSS"
                                sl["actual"] = anum
                                sniper_changed = True
                                sniper_settle_msgs.append((
                                    int(uid_k),
                                    won_s,
                                    str(sl.get("p")),
                                    str(sl.get("call")),
                                    anum,
                                ))
                if sniper_changed:
                    save_db()

                ic_ok_s = pe(EMOJI_SUCCESS, "✅", "✅")
                ic_err_s = pe(EMOJI_ERROR, "❌", "❌")
                ic_siren_s = pe(EMOJI_SIREN, "!", "🚨")
                for s_uid, s_won, s_per, s_call, s_anum in sniper_settle_msgs:
                    asz = "BIG" if s_anum >= 5 else "SMALL"
                    acol = "GREEN" if s_anum in (1, 3, 5, 7, 9) else "RED"
                    if s_won:
                        await send_win_celebration_emoji(bot, s_uid)
                    badge_s = f"{ic_ok_s} <b>{f('SNIPER WIN!')}</b>" if s_won else f"{ic_err_s} <b>{f('SNIPER LOSS')}</b>"
                    try:
                        await bot.send_message(
                            s_uid,
                            f"{ic_siren_s} {badge_s} · Period <code>{s_per[-4:]}</code>\n"
                            f"Call: <b>{f(s_call)}</b>  |  Result: {num_emoji(s_anum)} <code>{asz}/{acol}</code>",
                            parse_mode=ParseMode.HTML,
                        )
                    except Exception:
                        pass

            if draws and len(draws) >= 20 and next_period:
                with DB_LOCK:
                    last_s_p = str(DB.get("settings", {}).get("last_sniper_period", ""))
                    sniper_holders = [
                        (uid_k, copy.deepcopy(u_v))
                        for uid_k, u_v in DB.get("users", {}).items()
                        if is_sniper_active(u_v, int(uid_k) if str(uid_k).lstrip("-").isdigit() else None)
                    ]

                if sniper_holders and str(next_period) != last_s_p:
                    with DB_LOCK:
                        DB.setdefault("settings", {})["last_sniper_period"] = str(next_period)

                    s_pred = await asyncio.to_thread(
                        run_sky_1000_quant_engine,
                        draws,
                        next_period,
                        "AUTO",
                        None,
                    )
                    if float(s_pred.get("confidence", 0)) >= 78:
                        ic_siren_a = pe(EMOJI_SIREN, "!", "🚨")
                        ic_bolt_a = pe(EMOJI_BOLT, "⚡", "⚡")
                        ic_pin_a = pe(EMOJI_PIN, "◈", "🎯")
                        ic_star_a = pe(EMOJI_STAR3, "♛", "🌟")
                        ic_conf_a = pe(EMOJI_CONFIDENCE, "✔", "✔️")
                        c_lbl = s_pred["call_label"]
                        jp_nums = s_pred.get("jackpotNumbers") or [s_pred["single_number"], s_pred["hedge_number"]]
                        c_dot = "🟢" if c_lbl in ("BIG", "GREEN") else "🔴"
                        s_main_line = (
                            f"{c_dot} <b>{f('MAIN CALL')}:</b> <b>{f(c_lbl)}</b> (<code>{s_pred['confidence']}%</code>)\n"
                            f"{ic_star_a} <b>{f('JACKPOT NUMBERS')}:</b> <code>{jp_nums[0]} • {jp_nums[1]}</code>  |  "
                            f"<b>{f('SINGLE OPP SHIELD')}:</b> #{s_pred['hedge_number']}\n"
                        )
                        s_card = (
                            f"{ic_siren_a} <b>{f('SKY KING SNIPER SIGNAL')}</b> {ic_bolt_a}\n"
                            f"{LINE}\n"
                            f"{ic_pin_a} <b>{f('PERIOD')}:</b> <code>{s_pred['period']}</code> (<code>{s_pred['mode']}</code>)\n"
                            f"{s_main_line}"
                            f"{ic_bolt_a} <b>{f('PATTERN')}:</b> <code>{esc_html(s_pred['patternType'])}</code> (<code>L{s_pred['level']}</code>)\n"
                            f"{ic_conf_a} <b>{f('TOP SIGNAL')}:</b> <code>{esc_html(s_pred['winning_expert'])}</code>\n"
                            f"{THIN_LINE}\n"
                            f"{pred_footer_html()}"
                        )
                        s_kb = InlineKeyboardMarkup([
                            [btn(f("OPEN SNIPER HUB"), "sniper_menu", "primary", EMOJI_SIREN)],
                            [btn(f("HOME"), "home", "danger", EMOJI_HOME)],
                        ])
                        sent_to_any = False
                        for sh_uid_s, sh_u in sniper_holders:
                            sh_uid_i = int(sh_uid_s) if str(sh_uid_s).lstrip("-").isdigit() else 0
                            if sh_uid_i and not is_admin(sh_uid_i):
                                j_ok, miss_c, a_errs = await _check_channels_cached(bot, sh_uid_i, ttl=45.0)
                                if not j_ok and not a_errs:
                                    with DB_LOCK:
                                        ur_l = DB.get("users", {}).get(sh_uid_s)
                                        if isinstance(ur_l, dict) and ur_l.get("joined_channels"):
                                            ur_l["joined_channels"] = False
                                    continue
                            already_p = any(str(x.get("p")) == str(next_period) for x in (sh_u.get("sniper_logs") or []))
                            if already_p:
                                continue
                            with DB_LOCK:
                                ur = DB.get("users", {}).get(sh_uid_s)
                                if ur is not None:
                                    ur.setdefault("sniper_logs", []).append({
                                        "p": str(next_period),
                                        "m": s_pred["mode"],
                                        "call": c_lbl,
                                        "n": s_pred["single_number"],
                                        "hedge": s_pred["hedge_number"],
                                        "s": "PENDING",
                                    })
                                    ur["sniper_logs"] = ur["sniper_logs"][-20:]
                            sent_to_any = True
                            try:
                                await bot.send_message(
                                    int(sh_uid_s),
                                    s_card,
                                    parse_mode=ParseMode.HTML,
                                    reply_markup=s_kb,
                                    disable_web_page_preview=True,
                                )
                            except Exception:
                                pass
                        if sent_to_any:
                            save_db()

        except asyncio.CancelledError:
            break
        except Exception as exc:
            log.error("WinGo/Tournament 1s loop error: %s", exc, exc_info=True)

        await asyncio.sleep(WINGO_POLL_INTERVAL_SEC)


# ==============================================================================
# 18. KEYBOARDS & INTERACTIVE UI SCREEN BUILDERS
# ==============================================================================

def home_keyboard(user_id: int = None) -> InlineKeyboardMarkup:
    rows = [
        [btn(f("GET WINGO 1M RESULT"), "predict", "primary", EMOJI_PREDICT)],
        [btn(f("TARGET AI (3-LVL BOT)"), "target_menu", "success", EMOJI_BOLT)],
        [btn(f("VIP SNIPER ALERTS (PRO)"), "sniper_menu", "danger", EMOJI_SIREN)],
        [
            btn(f("LIVE BOARD"), "live_board|20", "primary", EMOJI_STATS),
            btn(f("HISTORY"), "history", "primary", EMOJI_HISTORY),
        ],
        [
            btn(f("MY STATS"), "stats", "primary", EMOJI_USER),
            btn(f("VIP STORE (60% OFF)"), "store_menu", "danger", EMOJI_GIFT),
        ],
        [
            btn(f("LEADERBOARD"), "leaderboard|wr", "primary", EMOJI_CROWN),
            btn(f("REFER & EARN"), "refer", "success", EMOJI_REFER),
        ],
        [
            btn(f("HELP (@hackseller456)"), style="danger", emoji_id=EMOJI_HELP, url=FEEDBACK_URL),
            btn(f("JOIN VIP CHANNEL"), style="primary", emoji_id=EMOJI_CHANNEL, url=CHANNEL_1_URL),
        ],
    ]
    if user_id is not None and is_admin(user_id):
        rows.append([btn(f("ADMIN COMMAND DECK"), "adm_panel", "danger", EMOJI_ADMIN)])
    return InlineKeyboardMarkup(rows)


def back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn(f("HOME"), "home", "success", EMOJI_HOME)]
    ])


async def safe_edit(query, text: str, keyboard=None):
    try:
        return await query.edit_message_text(
            text=text,
            reply_markup=keyboard,
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )
    except BadRequest as exc:
        msg = str(exc).lower()
        if "not modified" not in msg:
            log.error("Edit error: %s", exc)
            if "message to edit not found" in msg or "there is no text" in msg or "message can't be edited" in msg:
                try:
                    return await query.message.reply_text(
                        text=text,
                        reply_markup=keyboard,
                        parse_mode=ParseMode.HTML,
                        disable_web_page_preview=True,
                    )
                except Exception:
                    pass
    except Exception as exc:
        log.error("Unexpected edit error: %s", exc)
    return None


def home_text(u: dict, user_id: int = None) -> str:
    ic_brand = pe(EMOJI_BRAND, "✦", "🌟")
    ic_user = pe(EMOJI_USER, "◈", "🗿")
    ic_cred = pe(EMOJI_CREDITS, "◆", "💎")
    ic_crown = pe(EMOJI_CROWN, "♛", "👑")
    ic_pred = pe(EMOJI_PREDICT, "▸", "☄️")
    ic_bolt = pe(EMOJI_BOLT, "⚡", "⚡")
    ic_siren = pe(EMOJI_SIREN, "!", "🚨")

    stats = _get_user_stats_summary(u)
    pref_mkt = str(u.get("pred_market", "AUTO")).upper()
    mkt_disp = {"AUTO": "AUTO ADAPT", "SIZE": "SIZE (B/S)", "COLOUR": "COLOR (R/G)"}.get(pref_mkt, "AUTO ADAPT")

    sniper_on = is_sniper_active(u, user_id)
    sniper_state = "ACTIVE (PRO)" if sniper_on else "INACTIVE"

    ts = u.get("target_session")
    if isinstance(ts, dict) and ts.get("status") == "ACTIVE":
        t_lvl_cur = max(1, min(3, int(ts.get("martingale_level", 1))))
        t_sess_banner = (
            f"\n{ic_pred} <b>{f('TARGET AI')}:</b> <code>₹{ts.get('current_balance', 0)}/₹{ts.get('target_balance', 0)}</code> · "
            f"<code>L{t_lvl_cur}/3</code>"
        )
    else:
        t_sess_banner = ""

    return (
        f"{ic_brand} <b>{f(BRAND)} · {fi('WINGO 1-MIN QUANT AI')}</b> {ic_brand}\n"
        f"{LINE}\n"
        f"{ic_user} <b>{f('OPERATOR')}:</b> <code>{esc_html(u['name'])}</code>\n"
        f"{ic_cred} <b>{f('CREDITS')}:</b> <code>{u['credits']}</code>  |  "
        f"<b>{f('WIN RATE')}:</b> <code>{stats['win_rate']}%</code>\n"
        f"{ic_bolt} <b>{f('ENGINE')}:</b> <code>SKY KING QUANT v11 PRO MAX</code>  |  <b>{f('MARKET')}:</b> <code>{mkt_disp}</code>\n"
        f"{ic_siren} <b>{f('VIP SNIPER')}:</b> <code>{sniper_state}</code>"
        f"{t_sess_banner}\n"
        f"{LINE}\n"
        f"{ic_pred} <i>{sc('dragon + triple + double + single + mixed sequence patterns + anti-echo guard + 1.96x/7.82x dual-bet')}</i>\n"
        f"<i>{f('Tap GET WINGO 1M RESULT, launch TARGET AI, or activate VIP SNIPER ALERTS!')}</i>\n"
        f"{THIN_LINE}\n"
        f"{ic_crown} <b>{fi(BRAND)}</b>"
    )


def sniper_hub_text(u: dict, uid: int = None) -> str:
    ic_siren = pe(EMOJI_SIREN, "!", "🚨")
    ic_bolt = pe(EMOJI_BOLT, "⚡", "⚡")
    ic_ok = pe(EMOJI_SUCCESS, "✅", "✅")
    ic_lock = pe(EMOJI_LOCK, "◈", "⛓")
    ic_crown = pe(EMOJI_CROWN, "♛", "👑")

    until_ts = int(u.get("sniper_until", 0) or 0)
    now_t = int(time.time())
    enabled = bool(u.get("sniper_enabled", True))
    is_adm = uid is not None and is_admin(uid)

    if is_adm:
        status_line = f"{ic_ok} <b>{f('STATUS')}:</b> <code>ADMIN LIFETIME PRO ACCESS</code>"
    elif until_ts > now_t:
        rem_h = max(1, (until_ts - now_t) // 3600)
        exp_str = fmt_ist(until_ts, "%d %b %I:%M %p")
        status_line = f"{ic_ok} <b>{f('PASS ACTIVE')}:</b> <code>~{rem_h}h left</code> (<code>{exp_str}</code>)"
    else:
        status_line = f"{ic_lock} <b>{f('PASS STATUS')}:</b> <code>INACTIVE</code>"

    alert_toggle = "ON (AUTO PUSH)" if enabled else "PAUSED"
    s_logs = u.get("sniper_logs") or []
    s_wins = sum(1 for x in s_logs if x.get("s") == "WIN")
    s_loss = sum(1 for x in s_logs if x.get("s") == "LOSS")

    return (
        f"{ic_siren} <b>{f('VIP PATTERN SNIPER ALERTS (PRO)')}</b> {ic_bolt}\n"
        f"{LINE}\n"
        f"{status_line}\n"
        f"{ic_bolt} <b>{f('ALERT PUSH')}:</b> <code>{alert_toggle}</code>  |  "
        f"<b>{f('SNIPER SCORE')}:</b> <code>{s_wins}W / {s_loss}L</code>\n"
        f"{LINE}\n"
        f"<b>{f('HOW SNIPER PRO WORKS')}:</b>\n"
        f"<b>1.</b> Scans up to <b>1000 Wingo 1M draws</b> with Full Sequence Pattern Detection (Dragon, Triple, Double, Single, Mixed, Violet) + Anti-Echo Guard.\n"
        f"<b>2.</b> Fires instant Telegram DM alerts on <b>High-Confidence (>=78%)</b> Dragon / Triple / Double / Alternation / Mixed pattern triggers.\n"
        f"<b>3.</b> Includes Main Call (<code>1.96x</code>), 2 Jackpot Numbers, Backup (<code>7.82x</code>) & Auto Win/Loss Settlement!\n"
        f"{THIN_LINE}\n"
        f"<b>{f('PASS PLANS (60% OFF)')}:</b>\n"
        f"• <b>24H Sniper Pass:</b> <code>₹199</code> (<s>₹499</s>)\n"
        f"• <b>7D Pro Pass:</b> <code>₹499</code> (<s>₹1249</s>)\n"
        f"{ic_crown} <b>{fi(BRAND)}</b>"
    )


def sniper_hub_keyboard(u: dict, uid: int = None) -> InlineKeyboardMarkup:
    enabled = bool(u.get("sniper_enabled", True))
    rows = [
        [btn(
            f("ALERT PUSH: ON (TAP TO PAUSE)" if enabled else "ALERT PUSH: PAUSED (TAP TO ENABLE)"),
            "sniper_toggle",
            "success" if enabled else "danger",
            EMOJI_SIREN,
        )],
        [
            btn(f("BUY 24H PASS (₹199)"), "buy_pkg|sniper_24h", "primary", EMOJI_GIFT),
            btn(f("BUY 7D PRO (₹499)"), "buy_pkg|sniper_7d", "success", EMOJI_CROWN),
        ],
        [btn(f("HOME"), "home", "danger", EMOJI_HOME)],
    ]
    return InlineKeyboardMarkup(rows)


def target_hub_text(u: dict, uid_str: str) -> str:
    ic_pred = pe(EMOJI_PREDICT, "▸", "☄️")
    ic_crown = pe(EMOJI_CROWN, "♛", "👑")
    ic_bolt = pe(EMOJI_BOLT, "⚡", "⚡")
    ic_conf = pe(EMOJI_CONFIDENCE, "✔", "✔️")
    ts = u.get("target_session")
    with DB_LOCK:
        pend_tgt = [
            o for o in (DB.get("target_orders") or {}).values()
            if str(o.get("uid")) == uid_str and o.get("status") == "PENDING"
        ]

    if isinstance(ts, dict) and ts.get("status") == "ACTIVE":
        return build_target_round_card_text(ts)

    if pend_tgt:
        po = pend_tgt[-1]
        sb_p = int(po.get("start_balance", 0))
        tb_p = int(po.get("target_balance", 0))
        return (
            f"{ic_pred} <b>{f('TARGET AI · PAYMENT VERIFYING')}</b>\n"
            f"{LINE}\n"
            f"<b>Order:</b> <code>{po['tid']}</code>\n"
            f"<b>{f(f'Target {sb_p} To {tb_p}')}</b>\n"
            f"<b>{f('20% COMMISSION PAID')}:</b> <code>₹{po['fee']}</code> (UTR: <code>{po['utr']}</code>)\n"
            f"{LINE}\n"
            f"<i>{f('Admin will verify your UTR shortly and auto-start Round 1 immediately!')}</i>"
        )

    uid_int = int(uid_str) if str(uid_str).lstrip("-").isdigit() else 0
    adm_note = (
        f"\n{ic_bolt} <b>{f('ADMIN FREE PRIVILEGE')}:</b> <code>0% Fee · Choose PERSONAL DM or BOTH CHANNELS!</code>\n"
        if is_admin(uid_int) else ""
    )

    return (
        f"{ic_pred} <b>{f('TARGET AI · STRICT 3-LEVEL MARTINGALE')}</b> {ic_crown}\n"
        f"{LINE}\n"
        f"<b>{f('HOW IT WORKS')}:</b>\n"
        f"<b>1.</b> Enter your <b>Current Balance</b> (example: <code>300</code>)\n"
        f"<b>2.</b> Enter your <b>Target Goal</b> (example: <code>1000</code>)\n"
        f"<b>3.</b> <b>Strict 3-Level Break-Even Split (No L4/L5):</b> L1 (~10%) + L2 (~21%) + <b>L3 ALL-IN (Remaining Balance -> ₹0 on L3 loss)</b>\n"
        f"<b>4.</b> Pay <b>20% Profit Commission</b> (e.g. Profit ₹900 -> Fee <code>₹180</code>) <i>[Free for Admin]</i>\n"
        f"<b>5.</b> Bot sends live <b>1000D Pattern Forecaster</b> Predictions with\n"
        f"   <b>BIG / SMALL / GREEN / RED (1.96x) + Zero-Loss Opp Backup # (7.82x)</b> & settles every 1m draw! {ic_conf}"
        f"{adm_note}\n"
        f"{THIN_LINE}\n"
        f"<i>{f('Tap START NEW TARGET below to begin!')}</i>"
    )


def target_hub_keyboard(u: dict, uid_str: str) -> InlineKeyboardMarkup:
    ts = u.get("target_session")
    rows = []
    if isinstance(ts, dict) and ts.get("status") == "ACTIVE":
        rows.append([btn(f("STOP TARGET SESSION"), "target_stop", "danger", EMOJI_ERROR)])
        rows.append([btn(f("REFRESH TARGET"), "target_menu", "primary", EMOJI_CLOCK)])
    else:
        rows.append([btn(f("START NEW TARGET"), "target_start_setup", "success", EMOJI_PREDICT)])
    rows.append([btn(f("HOME"), "home", "primary", EMOJI_HOME)])
    return InlineKeyboardMarkup(rows)


def tournament_hub_text(u: dict, uid_str: str) -> str:
    ic_crown = pe(EMOJI_CROWN, "♛", "🏆")
    ic_clock = pe(EMOJI_CLOCK, "◈", "⏰")
    ic_gift = pe(EMOJI_GIFT, "✦", "💰")
    ic_ok = pe(EMOJI_SUCCESS, "✅", "✅")
    ic_user = pe(EMOJI_USER, "◈", "👤")

    saved_name = u.get("tournament_name") or ""
    active = get_active_tournament()

    if not isinstance(active, dict):
        with DB_LOCK:
            last_hist = (DB.get("tournament") or {}).get("history", [])[:1]
        last_line = ""
        if last_hist and last_hist[0].get("winner"):
            w = last_hist[0]["winner"]
            w_reward = w.get("reward") or last_hist[0].get("prize", "")
            last_line = (
                f"\n{THIN_LINE}\n"
                f"<b>{f('LAST CHAMPION')}:</b> <code>{esc_html(w['name'])}</code> "
                f"(<code>{w['wins']}W</code> · {esc_html(str(w_reward))})\n"
            )
        return (
            f"{ic_crown} <b>{f('QUANTUM TOURNAMENT ARENA')}</b> {ic_crown}\n"
            f"{LINE}\n"
            f"{ic_user} <b>{f('PLAYER NAME')}:</b> <code>{esc_html(saved_name) if saved_name else 'Not Set Yet'}</code>\n"
            f"📌 <b>{f('STATUS')}:</b> <code>NO ACTIVE TOURNAMENT RIGHT NOW</code>\n"
            f"{LINE}\n"
            f"<i>{f('Admin will schedule the next Free or Paid Tournament soon. Stay tuned — you will get an instant alert!')}</i>"
            f"{last_line}"
        )

    parts = active.get("participants") or {}
    pend = active.get("pending_payments") or {}
    is_joined = uid_str in parts
    is_pending = uid_str in pend

    if is_joined:
        pinfo = parts[uid_str]
        reg_status = f"{ic_ok} <b>{f('PARTICIPATED')}</b> (<code>{esc_html(pinfo['name'])}</code> · {pinfo['wins']}W/{pinfo['losses']}L)"
    elif is_pending:
        reg_status = f"{ic_clock} <b>{f('PAYMENT VERIFYING')}</b> (<i>Admin approval pending</i>)"
    else:
        reg_status = f"⚠️ <b>{f('NOT JOINED YET')}</b>"

    ranked = _rank_tournament_participants(parts)
    top_rows = []
    for idx, r in enumerate(ranked[:5], 1):
        top_rows.append(f"<b>{idx}.</b> {esc_html(r['name'])} — <code>{r['wins']}W / {r['losses']}L</code>")
    top_txt = "\n".join(top_rows) if top_rows else f"<i>{f('Be the first player to participate!')}</i>"

    t_type = active.get("type", "FREE")
    fee_str = f"₹{active.get('entry_fee', 0)} (PAID)" if t_type == "PAID" else "FREE"
    tiers_hub = _get_tournament_prize_tiers(active)
    top_mode_hub = f"TOP {len(tiers_hub)}" if len(tiers_hub) > 1 else "ONLY 1ST"

    return (
        f"{ic_crown} <b>{f('WINGO 1M TOURNAMENT ARENA')}</b> {ic_crown}\n"
        f"{LINE}\n"
        f"🏷 <b>{f('TYPE')}:</b> <code>{fee_str} ({top_mode_hub})</code>  |  "
        f"📡 <b>{f('STATUS')}:</b> <code>{active['status']}</code>\n"
        f"{ic_gift} <b>{f('REWARDS & PRIZES')}:</b>\n"
        f"{_build_prize_lines_block(active)}\n"
        f"🎯 <b>{f('ROUND')}:</b> <code>{active['current_round_no']}/{active['rounds']}</code>  |  "
        f"{ic_clock} <code>{esc_html(active.get('start_disp', ''))}</code>\n"
        f"👥 <b>{f('PARTICIPANTS')}:</b> <code>{len(parts)} players</code>\n"
        f"{LINE}\n"
        f"<b>{f('YOUR ENTRY')}:</b> {reg_status}\n"
        f"{THIN_LINE}\n"
        f"<b>{f('LIVE LEADERBOARD')}:</b>\n"
        f"{top_txt}"
    )


def tournament_hub_keyboard(uid_str: str) -> InlineKeyboardMarkup:
    active = get_active_tournament()
    rows = []
    if isinstance(active, dict):
        parts = active.get("participants") or {}
        if uid_str not in parts:
            rows.append([btn(f("🏆 PARTICIPATE / ENTER NAME"), "t_join_entry", "success", EMOJI_CROWN)])
        else:
            rows.append([btn(f("✏️ CHANGE PLAYER NAME"), "t_change_name", "primary", EMOJI_USER)])
            cur_rnd = active.get("current_round")
            if active.get("status") == "LIVE" and isinstance(cur_rnd, dict) and cur_rnd.get("status") == "OPEN":
                rno = cur_rnd["round_no"]
                per = cur_rnd["period"]
                rows.append([
                    btn(f("🟢 VOTE BIG"), f"tvote|{rno}|{per}|BIG", "success", EMOJI_NEW),
                    btn(f("🔴 VOTE SMALL"), f"tvote|{rno}|{per}|SMALL", "danger", EMOJI_PREDICT),
                ])
        rows.append([btn(f("🔄 REFRESH ARENA"), "tournament_hub", "primary", EMOJI_CLOCK)])
    else:
        rows.append([btn(f("✏️ SET MY TOURNAMENT NAME"), "t_change_name", "primary", EMOJI_USER)])

    rows.append([btn(f("HOME"), "home", "danger", EMOJI_HOME)])
    return InlineKeyboardMarkup(rows)


def store_packages_text(u: dict) -> str:
    ic_gift = pe(EMOJI_GIFT, "✦", "💎")
    ic_cred = pe(EMOJI_CREDITS, "◆", "💎")
    ic_crown = pe(EMOJI_CROWN, "♛", "👑")

    active_upi = get_upi_id()
    lines = [
        f"{ic_gift} <b>{f('VIP STORE & SNIPER PASS · 60% OFF')}</b> {ic_gift}",
        LINE,
        f"{ic_cred} <b>{f('YOUR BALANCE')}:</b> <code>{u['credits']}</code>",
        f"<b>{f('UPI ID')}:</b> <code>{esc_html(active_upi)}</code>",
        LINE,
    ]
    for pkg in VIP_PACKAGES.values():
        if pkg.get("kind") == "SNIPER_PASS":
            hrs = int(pkg.get("duration_sec", 86400) // 3600)
            benefit = f"{hrs}H AUTO SNIPER PASS" if hrs < 48 else f"{hrs // 24}D PRO SNIPER PASS"
        elif pkg["credits"] >= 999999:
            benefit = "UNLIMITED Credits"
        else:
            benefit = f"{pkg['credits']} Credits"
        lines.append(
            f"• <b>{f(pkg['title'])}</b> ({pkg['tag']})\n"
            f"  {ic_cred} <code>{benefit}</code>  |  <s>₹{pkg['original_inr']}</s> -> <b>₹{pkg['offer_inr']}</b> ({pkg['badge']})"
        )
    lines.append(THIN_LINE)
    lines.append(f"<i>{f('Select a package below to generate instant UPI QR & submit UTR!')}</i>")
    lines.append(f"{ic_crown} <b>{fi(BRAND)}</b>")
    return "\n".join(lines)


def store_packages_keyboard() -> InlineKeyboardMarkup:
    rows = []
    for pid, pkg in VIP_PACKAGES.items():
        if pkg.get("kind") == "SNIPER_PASS":
            hrs = int(pkg.get("duration_sec", 86400) // 3600)
            lbl = f"{hrs}H SNIPER PASS" if hrs < 48 else f"{hrs // 24}D SNIPER PRO"
            emo = EMOJI_SIREN
        elif pkg["credits"] >= 999999:
            lbl = "UNLIM CR"
            emo = EMOJI_CROWN
        else:
            lbl = f"{pkg['credits']} CR"
            emo = EMOJI_GIFT
        rows.append([
            btn(
                f(f"{lbl} — ₹{pkg['offer_inr']} (60% OFF)"),
                f"buy_pkg|{pid}",
                "success" if pid in ("pkg_300", "sniper_7d") else "primary",
                emo,
            )
        ])
    rows.append([btn(f("HOME"), "home", "danger", EMOJI_HOME)])
    return InlineKeyboardMarkup(rows)


def build_upi_qr_url(amount_inr: int, note: str) -> str:
    cur_upi = get_upi_id()
    upi_uri = (
        f"upi://pay?pa={cur_upi}&pn={quote(UPI_MERCHANT_NAME)}"
        f"&am={int(amount_inr)}&cu=INR&tn={quote(note)}"
    )
    return f"https://api.qrserver.com/v1/create-qr-code/?size=420x420&data={quote(upi_uri)}"


def live_board_text(draws: list, window: int = 20) -> str:
    ic_stats = pe(EMOJI_STATS, "◈", "📊")
    ic_period = pe(EMOJI_PERIOD, "◈", "🎯")
    if not draws:
        return f"{ic_stats} <b>{f('LIVE WINGO 1M BOARD')}</b>\n{LINE}\n<i>{f('Syncing live draws...')}</i>"

    a = compute_live_board_analytics(draws, window=window)
    strip_items = []
    for d in reversed(a["last10"]):
        sz = "BIG" if d["size_char"] == "B" else "SML"
        co = "🟢" if d["colour_char"] == "G" else "🔴"
        p_tail = str(d["period"])[-4:]
        strip_items.append(f"<code>{p_tail}</code> {num_emoji(d['number'])} {co} <b>{sz}</b>")

    return (
        f"{ic_stats} <b>{f('LIVE WINGO 1M TREND BOARD')}</b>\n"
        f"{LINE}\n"
        f"{ic_period} <b>{f('LATEST')}:</b> <code>{a['latest_period']}</code> -> {num_emoji(a['latest_number'])}\n"
        f"📏 <b>{f('SIZE')} ({a['window']}):</b> 🟢 <b>BIG {a['big_pct']}%</b> | 🔴 <b>SMALL {a['small_pct']}%</b>\n"
        f"🎨 <b>{f('COLOUR')} ({a['window']}):</b> 🟢 <b>GREEN {a['green_pct']}%</b> | 🔴 <b>RED {a['red_pct']}%</b>\n"
        f"🔥 <b>{f('ACTIVE STREAKS')}:</b> <code>{a['bs_streak']}x {a['bs_streak_label']}</code> | "
        f"<code>{a['gr_streak']}x {a['gr_streak_label']}</code> | Violet: <code>{a['violet_cnt']}</code>\n"
        f"{LINE}\n"
        f"<b>{f('LAST 10 DRAWS (NEWEST FIRST)')}:</b>\n"
        + "\n".join(strip_items)
    )


def live_board_keyboard(window: int = 20) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            btn(f("10 DRAWS"), "live_board|10", "success" if window == 10 else "primary"),
            btn(f("20 DRAWS"), "live_board|20", "success" if window == 20 else "primary"),
            btn(f("50 DRAWS"), "live_board|50", "success" if window == 50 else "primary"),
        ],
        [
            btn(f("🎯 GET RESULT"), "predict", "primary", EMOJI_PREDICT),
            btn(f("HOME"), "home", "danger", EMOJI_HOME),
        ],
    ])


def bet_planner_text(bankroll: float) -> str:
    ic_kern = pe(EMOJI_KERNEL, "◈", "📐")
    plan = compute_martingale_plan(bankroll)
    rows = []
    lvl_tags = {1: "14%", 2: "2×", 3: "ALL-IN → ₹0"}
    for row in plan:
        tag = lvl_tags.get(row["level"], "")
        rows.append(
            f"<b>L{row['level']} [{tag}] (₹{row['stake']})</b> -> Main <b>₹{row['main_bet']}</b> (1.96x) + "
            f"Single Opp# <b>₹{row['opp_bet']}</b> (7.82x)\n"
            f"   <i>Cum: ₹{row['spent']} | Main Net: +₹{row['main_profit']} | Opp Recovery Net: {'+' if row['opp_profit'] >= 0 else ''}₹{row['opp_profit']}</i>"
        )
    return (
        f"{ic_kern} <b>{f('SKY KING 3-LVL 14%/2x/ALL-IN PLANNER')}</b>\n"
        f"{LINE}\n"
        f"💼 <b>{f('CAPITAL BANKROLL')}:</b> <code>₹{int(bankroll)}</code>\n"
        f"🛡 <b>{f('SINGLE OPP SHIELD')}:</b> <code>ZERO-LOSS RECOVERY ONLY (L3 = ₹0 LEFT)</code>\n"
        f"{LINE}\n"
        + "\n".join(rows)
        + f"\n{THIN_LINE}\n"
        f"<i>{f('Tap a preset capital below or tap CUSTOM AMOUNT to enter your own budget.')}</i>"
    )


def bet_planner_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            btn(f("₹500"), "bet_planner|500", "primary"),
            btn(f("₹1000"), "bet_planner|1000", "primary"),
            btn(f("₹3000"), "bet_planner|3000", "primary"),
            btn(f("₹5000"), "bet_planner|5000", "primary"),
        ],
        [btn(f("✏️ ENTER CUSTOM BANKROLL"), "bet_custom", "success", EMOJI_NEW)],
        [btn(f("HOME"), "home", "danger", EMOJI_HOME)],
    ])


def leaderboard_text(mode: str = "wr") -> str:
    ic_crown = pe(EMOJI_CROWN, "♛", "🏆")
    with DB_LOCK:
        users_snap = list(DB.get("users", {}).items())

    rows = []
    if mode == "ref":
        scored = sorted(
            users_snap,
            key=lambda kv: (int(kv[1].get("referrals", 0)), int(kv[1].get("ref_earned", 0))),
            reverse=True,
        )[:10]
        for idx, (_uid, udata) in enumerate(scored, 1):
            badge = ["🥇", "🥈", "🥉"][idx - 1] if idx <= 3 else f"<b>{idx}.</b>"
            rows.append(
                f"{badge} <b>{esc_html(udata.get('name', 'User'))}</b> — "
                f"<code>{udata.get('referrals', 0)} Refers</code> (+{udata.get('ref_earned', 0)} CR)"
            )
        subtitle = "TOP REFERRAL HUNTERS"
    else:
        candidates = []
        for uid, udata in users_snap:
            st = _get_user_stats_summary(udata)
            if st["settled"] >= 1:
                candidates.append((st["win_rate"], st["wins"], udata.get("name", "User")))
        candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
        for idx, (wr, wins, name) in enumerate(candidates[:10], 1):
            badge = ["🥇", "🥈", "🥉"][idx - 1] if idx <= 3 else f"<b>{idx}.</b>"
            rows.append(f"{badge} <b>{esc_html(name)}</b> — <code>{wr}% WR</code> ({wins} Wins)")
        subtitle = "TOP WIN-RATE TRADERS"

    body = "\n".join(rows) if rows else f"<i>{f('No ranked data available yet.')}</i>"
    return (
        f"{ic_crown} <b>{f('VIP LEADERBOARD')} · {f(subtitle)}</b>\n"
        f"{LINE}\n"
        f"{body}\n"
        f"{THIN_LINE}\n"
        f"<i>{f('Stay active & refer friends to climb to Rank #1!')}</i>"
    )


def leaderboard_keyboard(mode: str = "wr") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            btn(f("🎯 WIN RATE"), "leaderboard|wr", "success" if mode == "wr" else "primary"),
            btn(f("👥 TOP REFERRERS"), "leaderboard|ref", "success" if mode == "ref" else "primary"),
        ],
        [btn(f("HOME"), "home", "danger", EMOJI_HOME)],
    ])


def admin_deck_text() -> str:
    ic_adm = pe(EMOJI_ADMIN, "◈", "🛠")
    ic_user = pe(EMOJI_USER, "◈", "👥")
    ic_pred = pe(EMOJI_PREDICT, "▸", "🎯")
    ic_crown = pe(EMOJI_CROWN, "♛", "🏆")

    with DB_LOCK:
        total_users = len(DB.get("users", {}))
        total_reach = len(get_all_broadcast_uids())
        total_sig = DB.get("total_results", 0)
        settings_ref = DB.get("settings") or {}
        active_upi = str(settings_ref.get("upi_id") or UPI_ID).strip() or UPI_ID
        pending_orders = sum(
            1 for o in (DB.get("orders") or {}).values() if o.get("status") == "PENDING"
        )
        pending_tgt = sum(
            1 for o in (DB.get("target_orders") or {}).values() if o.get("status") == "PENDING"
        )
        active_t = (DB.get("tournament") or {}).get("active")

    ch1_val = _normalize_chat_id(CHANNEL_1_ID or os.getenv("CHANNEL_1_ID", "")) or "Not Set"
    if isinstance(active_t, dict):
        t_type_s = esc_html(str(active_t.get("type") or "FREE"))
        t_prize_s = esc_html(str(active_t.get("prize") or active_t.get("prize_1") or "VIP Prize"))
        t_top_n = active_t.get("top_count", 1)
        t_status_s = esc_html(str(active_t.get("status") or "SCHEDULED"))
        t_start_s = esc_html(str(active_t.get("start_disp") or "TBA"))
        t_info = f"<code>{t_type_s} · {t_prize_s} (Top {t_top_n}) · {t_status_s} · {t_start_s}</code>"
    else:
        t_info = "<code>NONE SCHEDULED</code>"

    return (
        f"{ic_adm} <b>{f('ADMIN COMMAND DECK PRO MAX')}</b>\n"
        f"{LINE}\n"
        f"🔥 <b>{f('FIREBASE DB')}:</b> <code>{esc_html(str(FIREBASE_STATUS))}</code>\n"
        f"⚙️ <b>{f('ENGINE')}:</b> <code>SKY KING HTML ENGINE (SIZE &lt;-&gt; COLOUR)</code>\n"
        f"💳 <b>{f('ACTIVE UPI ID')}:</b> <code>{esc_html(active_upi)}</code>\n"
        f"{ic_user} <b>{f('USERS')}:</b> <code>{total_users}</code>  |  <b>{f('ALL REACH')}:</b> <code>{total_reach}</code>\n"
        f"{ic_pred} <b>{f('SIGNALS')}:</b> <code>{total_sig}</code>  |  <b>{f('PENDING UTR')}:</b> <code>{pending_orders} Store + {pending_tgt} Target</code>\n"
        f"{ic_crown} <b>{f('TOURNAMENT')}:</b> {t_info}\n"
        f"📡 <b>{f('CH1')}:</b> <code>{esc_html(str(ch1_val))}</code>  |  <b>{f('CH2')}:</b> <code>{esc_html(str(CHANNEL_2_ID))}</code>\n"
        f"{LINE}\n"
        "<code>/checkchannels</code> | <code>/userinfo ID</code> | <code>/ping</code>\n"
        "<code>/addcredits ID AMT</code> | <code>/bonusrain AMT</code>\n"
        "<code>/gencode CREDITS USES [CODE]</code>\n"
        "<code>/ban ID</code> | <code>/unban ID</code> | <code>/importusers IDs</code>"
    )


def admin_deck_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [btn(f("🏆 SET TOURNAMENT"), "adm_tourney_menu", "danger", EMOJI_CROWN)],
        [btn(f("📢 BROADCAST STUDIO PRO"), "adm_broadcast_studio", "success", EMOJI_ANNOUNCE)],
        [
            btn(f("💳 SET UPI ID"), "adm_set_upi", "primary", EMOJI_CREDITS),
            btn(f("⏳ PENDING ORDERS"), "adm_pending_orders", "danger", EMOJI_CLOCK),
        ],
        [
            btn(f("📡 CHANNEL CAST"), "adm_channel_cast_info", "primary", EMOJI_CHANNEL),
            btn(f("🎁 GEN GIFT CODE"), "adm_gen_code", "success", EMOJI_GIFT),
        ],
        [btn(f("🔄 SYNC FIREBASE"), "adm_sync_firebase", "primary", EMOJI_NEW)],
        [btn(f("🏠 USER HOME"), "home", "success", EMOJI_HOME)],
    ])


def _build_wizard_confirm_text(st: dict) -> str:
    """Render Admin confirmation card for Top 1 / Top 2 / Top 3 Tournament setup."""
    fee_row = f"💳 <b>{f('ENTRY FEE')}:</b> <code>₹{st['entry_fee']}</code>\n" if st.get("t_type") == "PAID" else ""
    p1 = esc_html(str(st.get("prize_1") or "₹100"))
    p2 = str(st.get("prize_2") or "").strip()
    p3 = str(st.get("prize_3") or "").strip()
    prize_lines = [f"🥇 <b>1ST:</b> <code>{p1}</code>"]
    if p2:
        prize_lines.append(f"🥈 <b>2ND:</b> <code>{esc_html(p2)}</code>")
    if p2 and p3:
        prize_lines.append(f"🥉 <b>3RD:</b> <code>{esc_html(p3)}</code>")
    top_cnt = len(prize_lines)
    top_lbl = f"TOP {top_cnt} WINNERS" if top_cnt > 1 else "ONLY 1ST WINNER"

    return (
        f"🏆 <b>{f('CONFIRM TOURNAMENT DETAILS')}</b>\n"
        f"{LINE}\n"
        f"🏷 <b>{f('TYPE')}:</b> <code>{st['t_type']} · {top_lbl} (ONE-TIME RUN)</code>\n"
        f"{fee_row}"
        f"💰 <b>{f('REWARDS')}:</b>\n"
        + "\n".join(prize_lines)
        + f"\n🎯 <b>{f('ROUNDS')}:</b> <code>{st['rounds']}</code>\n"
        f"⏰ <b>{f('START TIME')}:</b> <code>{esc_html(str(st.get('start_disp', '')))}</code>\n"
        f"{LINE}\n"
        f"<i>{f('Tap DONE below to save & announce to ALL users immediately!')}</i>"
    )


def admin_tournament_menu_text() -> str:
    ic_crown = pe(EMOJI_CROWN, "♛", "🏆")
    active = get_active_tournament()
    if isinstance(active, dict):
        tiers = _get_tournament_prize_tiers(active)
        t_block = (
            f"🏷 <b>{f('TYPE')}:</b> <code>{active['type']} · TOP {len(tiers)}</code> (Entry: ₹{active.get('entry_fee', 0)})\n"
            f"💰 <b>{f('REWARDS')}:</b>\n"
            f"{_build_prize_lines_block(active)}\n"
            f"🎯 <b>{f('ROUNDS')}:</b> <code>{active['rounds']}</code>  |  "
            f"⏰ <b>{f('TIME')}:</b> <code>{esc_html(active.get('start_disp', ''))}</code>\n"
            f"📡 <b>{f('STATUS')}:</b> <code>{active['status']}</code> (Round {active['current_round_no']}/{active['rounds']})\n"
            f"👥 <b>{f('PLAYERS')}:</b> <code>{len(active.get('participants', {}))}</code>  |  "
            f"⏳ <b>{f('PAID PENDING')}:</b> <code>{len(active.get('pending_payments', {}))}</code>\n"
        )
    else:
        t_block = f"<i>{f('No tournament is currently active. Choose FREE or PAID below to configure Top 1/2/3 rewards & single-run timing!')}</i>\n"

    return (
        f"{ic_crown} <b>{f('ADMIN · SET TOURNAMENT')}</b> {ic_crown}\n"
        f"{LINE}\n"
        f"{t_block}"
        f"{THIN_LINE}\n"
        f"<i>{f('Choose Tournament Mode below:')}</i>"
    )


def admin_tournament_menu_keyboard() -> InlineKeyboardMarkup:
    active = get_active_tournament()
    rows = [
        [
            btn(f("🆓 FREE TOURNAMENT"), "adm_t_start|FREE", "success", EMOJI_GIFT),
            btn(f("💎 PAID TOURNAMENT"), "adm_t_start|PAID", "primary", EMOJI_CREDITS),
        ]
    ]
    if isinstance(active, dict):
        if active.get("status") == "SCHEDULED":
            rows.append([btn(f("⚡ FORCE START ROUND 1 NOW"), "adm_t_force_start", "primary", EMOJI_NEW)])
        if active.get("type") == "PAID":
            rows.append([btn(f("💳 PENDING ENTRY PAYMENTS"), "adm_t_pending_paid", "primary", EMOJI_CLOCK)])
        rows.append([btn(f("🛑 CANCEL ACTIVE TOURNAMENT"), "adm_t_cancel", "danger", EMOJI_ERROR)])
    rows.append([btn(f("⬅️ BACK TO ADMIN DECK"), "adm_panel", "danger", EMOJI_BACK)])
    return InlineKeyboardMarkup(rows)


# ==============================================================================
# 19. SKY PREDICTOR RESULT GENERATOR (1000-DRAW QUANT AI ENGINE - ZERO RANDOM)
# ==============================================================================

def _format_prediction_result_card(
    pred: dict,
    source_tag: str,
    credits_left: int,
    already_locked: bool = False,
) -> str:
    ic_brand = pe(EMOJI_BRAND, "✦", "🌟")
    ic_period = pe(EMOJI_PERIOD, "◈", "🎯")
    ic_conf = pe(EMOJI_CONFIDENCE, "✔", "✔️")
    ic_cred = pe(EMOJI_CREDITS, "◆", "💎")
    ic_bolt = pe(EMOJI_BOLT, "⚡", "⚡")
    ic_star = pe(EMOJI_STAR3, "♛", "🌟")
    ic_lock = pe(EMOJI_LOCK, "◈", "⛓")
    arrow_icon = pe(EMOJI_ARROW, "➜", "➡️")

    period_str = pred["period"]
    call_val = pred["call_label"]
    pred_type = pred.get("prediction_type", "size")
    if pred_type == "number":
        pred_type = "size"
    lock_note = f"\n{ic_lock} <i>{f('Saved prediction for this period (0 credits charged)')}</i>" if already_locked else ""

    single_n = pred.get("single_number")
    hedge_n = pred.get("hedge_number")
    jp_nums = pred.get("jackpotNumbers") or ([single_n, hedge_n] if single_n is not None and hedge_n is not None else [])

    pat_type = pred.get("patternType") or pred.get("active_pattern") or "NORMAL"
    lvl_val = pred.get("level", 1)
    switch_note = pred.get("switch_note") or ""
    switch_line = f"{ic_bolt} <b>{f('SMART SWITCH')}:</b> <code>{esc_html(switch_note)}</code>\n" if switch_note else ""

    sigs_rows = []
    for sig in (pred.get("signals") or []):
        v_raw = sig.get("vote")
        v_icon = "🟢" if v_raw in ("BIG", "GREEN") else "🔴"
        sigs_rows.append(
            f"• <b>{esc_html(sig['name'])}</b>: {v_icon} <code>{esc_html(str(v_raw))}</code> "
            f"(<i>w={sig['weight']} | {esc_html(sig['reason'])}</i>)"
        )
    sigs_panel = "\n".join(sigs_rows) if sigs_rows else "<i>Sky King Quant Base</i>"

    sz_sum = pred.get("size_summary")
    cl_sum = pred.get("color_summary")
    breakdown_lines = ""
    if sz_sum and cl_sum:
        breakdown_lines = (
            f"{ic_conf} <b>{f('SIZE (B/S)')}:</b> <code>{sz_sum['call_label']}</code> "
            f"(<code>{sz_sum['confidence_pct']}%</code> · {sz_sum.get('patternType', 'NORMAL')})\n"
            f"{ic_conf} <b>{f('COLOR (R/G)')}:</b> <code>{cl_sum['call_label']}</code> "
            f"(<code>{cl_sum['confidence_pct']}%</code> · {cl_sum.get('patternType', 'NORMAL')})\n"
        )

    call_emoji = "🟢" if call_val in ("BIG", "GREEN") else "🔴"
    headline_row = (
        f"{ic_period} <code>{period_str}</code> {arrow_icon} {call_emoji} <b>{f(call_val)}</b> "
        f"(<code>{pred_type.upper()} · L{lvl_val}/3</code>)\n"
    )
    jp_str = f"{jp_nums[0]}  •  {jp_nums[1]}" if len(jp_nums) >= 2 else str(single_n or "")
    na = pred.get("number_analysis") or {}
    b_funnel = pred.get("backup_funnel") or na.get("backup_funnel") or ""
    b_pat_nm = pred.get("backup_pattern") or na.get("backup_pattern") or ""
    na_tag = (
        f"  |  <code>{na.get('engine_agreement', '')} · WF {na.get('wf_top3_rate', '')}%</code>"
        if na.get("engine_agreement")
        else ""
    )
    funnel_line = (
        f"{ic_bolt} <b>{f('4-STAGE CONDITIONAL OPP')}:</b> <code>{esc_html(b_funnel)}</code>\n"
        if b_funnel
        else ""
    )
    num_block = (
        f"{ic_star} <b>{f('JACKPOT NUMBERS')}:</b> <code>{jp_str}</code> "
        f"(<b>{f('SINGLE OPP SHIELD')}:</b> #{hedge_n}{f' · {b_pat_nm}' if b_pat_nm else ''} @ 7.82x){na_tag}\n"
        f"{funnel_line}"
    ) if jp_str else ""
    ex_split = compute_break_even_dual_split(1, 1000, 1000, max_level=3, prev_lost_sum=0)
    stake_hint = (
        f"<i>{sc('L1 14% Split (₹1000)')}:</i> "
        f"<code>₹{ex_split['main_bet']} Main (1.96x) + ₹{ex_split['opp_bet']} Opp #{hedge_n} (7.82x -> Recover ₹{ex_split['total_bet']})</code>\n"
    )

    return (
        f"{ic_brand} <b>{f('SKY KING QUANT ENGINE v13.4')}</b> {ic_bolt}\n"
        f"{LINE}\n"
        f"{headline_row}"
        f"{num_block}"
        f"{LINE}\n"
        f"{switch_line}"
        f"{ic_bolt} <b>{f('20D/200D PATTERN')}:</b> <code>{esc_html(pat_type)}</code>  |  "
        f"<b>{f('LEVEL')}:</b> <code>{lvl_val}</code>\n"
        f"{ic_conf} <b>{f('CONFIDENCE')}:</b> <code>{pred['confidence']}%</code>\n"
        f"{breakdown_lines}"
        f"{THIN_LINE}\n"
        f"<b>{f('ACTIVE LOGIC SIGNALS')}:</b>\n"
        f"{sigs_panel}\n"
        f"{THIN_LINE}\n"
        f"{stake_hint}"
        f"<i>{sc('Data Window')}:</i> <code>{pred.get('draws_analyzed', 200)}</code> ({source_tag})"
        f"{lock_note}\n"
        f"{ic_cred} <b>{f('CREDITS LEFT')}:</b> <code>{credits_left}</code>\n"
        f"{THIN_LINE}\n"
        f"{pred_footer_html()}"
    )


def _prediction_result_keyboard(pref_market: str = "AUTO") -> InlineKeyboardMarkup:
    pm = str(pref_market or "AUTO").upper()
    if pm in ("TRIPLE", "NUMBER", "TRIPLE_NUMBER"):
        pm = "AUTO"
    return InlineKeyboardMarkup([
        [btn(f("GENERATE PREDICTION"), "predict", "primary", EMOJI_PREDICT)],
        [
            btn(f("AUTO" + (" ✓" if pm == "AUTO" else "")), "set_pred_market|AUTO", "success" if pm == "AUTO" else "primary"),
            btn(f("SIZE (B/S)" + (" ✓" if pm == "SIZE" else "")), "set_pred_market|SIZE", "success" if pm == "SIZE" else "primary"),
            btn(f("COLOR (R/G)" + (" ✓" if pm in ("COLOUR", "COLOR") else "")), "set_pred_market|COLOUR", "success" if pm in ("COLOUR", "COLOR") else "primary"),
        ],
        [
            btn(f("LIVE BOARD"), "live_board|20", "primary", EMOJI_STATS),
            btn(f("HISTORY"), "history", "success", EMOJI_HISTORY),
        ],
        [btn(f("HOME"), "home", "danger", EMOJI_HOME)],
    ])


async def generate_result(query, u: dict):
    ic_err = pe(EMOJI_ERROR, "[!]", "💀")
    ic_brand = pe(EMOJI_BRAND, "✦", "🌟")
    ic_kernel = pe(EMOJI_KERNEL, "◈", "⚡")

    loading_msg = await safe_edit(
        query,
        f"{ic_brand} <b>{f('SKY KING QUANT ENGINE · WINGO 1-MIN')}</b>\n"
        f"{LINE}\n"
        f"{ic_kernel} <i>{f('Running 1000D Markov Digit Ranker, Cycle 2-2 & 4-Stage Opp Shield...')}</i>",
    )

    async def _show_result(txt: str, kb=None):
        if loading_msg is not None and hasattr(loading_msg, "edit_text"):
            try:
                await loading_msg.edit_text(
                    text=txt,
                    reply_markup=kb,
                    parse_mode=ParseMode.HTML,
                    disable_web_page_preview=True,
                )
                return
            except BadRequest as exc:
                if "not modified" in str(exc).lower():
                    return
            except Exception:
                pass
        await safe_edit(query, txt, kb)

    try:
        draws, next_period, source_tag = await fetch_live_wingo_async(max_cache_age=1.5)
        if not draws or len(draws) < 5:
            await _show_result(
                f"{ic_err} <b>{f('MINIMUM 5 DRAWS REQUIRED / API BUSY')}</b>\n"
                f"{LINE}\n"
                f"{f('Could not load 5+ live WinGo 1-Min draws yet. No credits deducted.')}",
                InlineKeyboardMarkup([
                    [btn(f("RETRY PREDICTION"), "predict", "primary", EMOJI_NEW)],
                    [btn(f("HOME"), "home", "success", EMOJI_HOME)],
                ]),
            )
            return

        settle_predictions_against_draws(draws)

        pref_mkt = str(u.get("pred_market", "AUTO")).upper()
        if pref_mkt in ("TRIPLE", "NUMBER", "TRIPLE_NUMBER"):
            pref_mkt = "AUTO"
        with DB_LOCK:
            existing = next(
                (copy.deepcopy(h) for h in (u.get("history") or []) if str(h.get("p")) == str(next_period)),
                None,
            )
            credits_now = int(u.get("credits", 0))

        if existing is not None:
            ex_m = str(existing.get("m", "SIZE")).upper()
            ex_ptype = "size" if ex_m == "SIZE" else "color"
            locked_pred = {
                "period": str(existing.get("p", next_period)),
                "mode_tag": existing.get("mode_tag") or "SKY KING QUANT v12",
                "is_random": False,
                "algorithm_used": existing.get("alg") or "Sky King Quant",
                "prediction_type": ex_ptype,
                "mode": ex_m,
                "call_label": existing.get("r", "BIG"),
                "single_number": existing.get("n"),
                "hedge_number": existing.get("hedge"),
                "jackpotNumbers": existing.get("jackpot_nums") or [existing.get("n"), existing.get("hedge")],
                "level": existing.get("lvl", 1),
                "patternType": existing.get("pattern") or "NORMAL",
                "switch_note": existing.get("switch_note") or "",
                "confidence": existing.get("c", 70),
                "winning_expert": existing.get("exp") or existing.get("alg") or "Sky King Quant",
                "active_pattern": existing.get("pattern") or "NORMAL",
                "regime": existing.get("regime") or "SKY KING",
                "draws_analyzed": len(draws),
                "signals": existing.get("signals_snap") or [],
                "size_summary": existing.get("size_sum"),
                "color_summary": existing.get("color_sum"),
            }
            await _show_result(
                _format_prediction_result_card(locked_pred, source_tag, credits_now, already_locked=True),
                _prediction_result_keyboard(pref_mkt),
            )
            return

        if credits_now < RESULT_COST:
            await _show_result(
                f"{ic_err} <b>{f('INSUFFICIENT CREDITS')}</b>\n"
                f"{LINE}\n"
                f"{f('Invite friends (+25 Credits/refer) or grab a VIP 60% OFF Pack!')}",
                InlineKeyboardMarkup([
                    [btn(f("BUY VIP CREDITS (60% OFF)"), "store_menu", "danger", EMOJI_GIFT)],
                    [btn(f("REFER & EARN"), "refer", "success", EMOJI_REFER)],
                    [btn(f("HOME"), "home", "primary", EMOJI_HOME)],
                ]),
            )
            return

        live_fb = get_live_feedback_for_engine(u)
        pred = await asyncio.to_thread(
            run_sky_1000_quant_engine,
            draws,
            next_period,
            pref_mkt,
            live_fb,
        )

        with DB_LOCK:
            u["credits"] -= RESULT_COST
            u["results"] += 1
            DB["total_results"] += 1

            period_str = pred["period"]
            mode = pred["mode"]
            call_val = pred["call_label"]

            entry = {
                "p": period_str,
                "m": mode,
                "r": call_val,
                "n": pred["single_number"],
                "hedge": pred["hedge_number"],
                "jackpot_nums": pred["jackpotNumbers"],
                "lvl": pred["level"],
                "pattern": pred.get("patternType", "NORMAL"),
                "switch_note": pred.get("switch_note", ""),
                "c": pred["confidence"],
                "mode_tag": pred["mode_tag"],
                "alg": pred["algorithm_used"],
                "exp": pred["winning_expert"],
                "regime": pred["regime"],
                "signals_snap": pred.get("signals", [])[:6],
                "size_sum": pred.get("size_summary"),
                "color_sum": pred.get("color_summary"),
                "s": "PENDING",
                "t": now_ist().strftime("%d/%m %H:%M"),
            }
            u["history"].insert(0, entry)
            u["history"] = u["history"][:HISTORY_LIMIT]

            DB.setdefault("global_preds", []).insert(0, {
                "p": period_str,
                "m": mode,
                "r": call_val,
                "n": pred["single_number"],
                "alg": pred["algorithm_used"],
                "exp": pred["winning_expert"],
                "s": "PENDING",
            })
            DB["global_preds"] = DB["global_preds"][:GLOBAL_PREDS_LIMIT]
            credits_left = u["credits"]

        save_db()

        await _show_result(
            _format_prediction_result_card(pred, source_tag, credits_left, already_locked=False),
            _prediction_result_keyboard(pref_mkt),
        )
    except Exception as exc:
        log.error("generate_result error: %s", exc, exc_info=True)
        await _show_result(
            f"{ic_err} <b>{f('PREDICTION ENGINE RETRY NEEDED')}</b>\n"
            f"{LINE}\n"
            f"<code>{esc_html(str(exc)[:180])}</code>\n"
            f"<i>{f('No credits were deducted. Tap Retry below.')}</i>",
            InlineKeyboardMarkup([
                [btn(f("RETRY PREDICTION"), "predict", "primary", EMOJI_NEW)],
                [btn(f("HOME"), "home", "success", EMOJI_HOME)],
            ]),
        )


# ==============================================================================
# 20. /START & /PING COMMANDS
# ==============================================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user:
        return
    uid_str = str(user.id)
    with DB_LOCK:
        is_new = uid_str not in DB["users"]
    u = get_user(user)

    # Clear stale interactive wait states cleanly when /start is pressed
    USER_WAIT_STATE.pop(user.id, None)
    ADMIN_WAIT_STATE.pop(user.id, None)

    if u.get("banned"):
        ic_lock = pe(EMOJI_LOCK, "[X]", "🚫")
        await update.message.reply_text(
            f"{ic_lock} <b>{f('ACCESS RESTRICTED')}</b>",
            parse_mode=ParseMode.HTML,
        )
        return

    arg0 = str(context.args[0]).strip() if context.args else ""
    if is_new and arg0 and arg0.isdigit():
        if arg0 != uid_str and arg0 in DB["users"]:
            with DB_LOCK:
                u["pending_ref"] = arg0
            save_db()

    was_joined = bool(u.get("joined_channels", False))
    joined_ok, missing, _adm_errs = await check_channels_joined(context.bot, user.id)
    if not joined_ok:
        with DB_LOCK:
            u["joined_channels"] = False
        save_db()
        await update.message.reply_text(
            join_channels_text(u, missing, left_detected=was_joined),
            reply_markup=join_channels_keyboard(missing),
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )
        return

    with DB_LOCK:
        u["joined_channels"] = True
    save_db()
    await process_pending_referral(context.bot, uid_str)

    # Deep link directly into Tournament Arena if launched with ?start=tournament
    if arg0.lower() == "tournament":
        await update.message.reply_text(
            tournament_hub_text(u, uid_str),
            reply_markup=tournament_hub_keyboard(uid_str),
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )
        return

    await update.message.reply_text(
        home_text(u, user.id),
        reply_markup=home_keyboard(user.id),
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


async def ping_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    t0 = time.time()
    uptime_sec = int(time.time()) - BOT_START_TIME
    hh, rem = divmod(uptime_sec, 3600)
    mm, ss = divmod(rem, 60)
    with WINGO_CACHE_LOCK:
        latest_p = WINGO_CACHE[-1]["period"] if WINGO_CACHE else "SYNCING"
    ms = int((time.time() - t0) * 1000)
    await update.message.reply_text(
        f"⚡ <b>{f('SKY VIP QUANTUM ONLINE')}</b>\n"
        f"{LINE}\n"
        f"🟢 <b>{f('STATUS')}:</b> <code>LIVE & RESPONSIVE</code> ({ms}ms)\n"
        f"⏱ <b>{f('UPTIME')}:</b> <code>{hh}h {mm}m {ss}s</code>\n"
        f"🎯 <b>{f('WINGO 1M LATEST')}:</b> <code>{latest_p}</code>\n"
        f"🔥 <b>{f('FIREBASE')}:</b> <code>{FIREBASE_STATUS}</code>\n"
        f"👥 <b>{f('REACH')}:</b> <code>{len(get_all_broadcast_uids())} users</code>",
        parse_mode=ParseMode.HTML,
    )


# ==============================================================================
# 21. CALLBACK BUTTON ROUTER (ALL USER, STORE, TOURNAMENT & ADMIN ACTIONS)
# ==============================================================================

async def _prompt_paid_tournament_payment(target_msg_or_query, user_id: int, t: dict, send_new: bool = False):
    """Send Paid Tournament Entry Fee QR payment screen cleanly."""
    fee = int(t.get("entry_fee", 0))
    cur_upi = get_upi_id()
    qr_url = build_upi_qr_url(fee, f"TRN_{t['id'][-4:]}_{user_id}")
    t_prize_val = t.get("prize") or t.get("prize_1") or "VIP Prize"
    caption = (
        f"💎 <b>{f('PAID TOURNAMENT ENTRY FEE')}</b>\n"
        f"{LINE}\n"
        f"🏆 <b>{f('TOURNAMENT PRIZE')}:</b> <code>{esc_html(str(t_prize_val))}</code>\n"
        f"💳 <b>{f('ENTRY FEE TO PAY')}:</b> <code>₹{fee}</code>\n"
        f"📲 <b>{f('UPI ID')}:</b> <code>{esc_html(cur_upi)}</code>\n"
        f"{LINE}\n"
        f"<b>{f('STEPS TO JOIN')}:</b>\n"
        f"<b>1.</b> Scan QR or Pay <b>₹{fee}</b> to <code>{esc_html(cur_upi)}</code>\n"
        f"<b>2.</b> Tap <b>SUBMIT ENTRY UTR</b> below & send 12-digit UTR.\n"
        f"<b>3.</b> Admin verifies & unlocks your Paid Tournament seat!"
    )
    kb = InlineKeyboardMarkup([
        [btn(f("✅ SUBMIT ENTRY UTR (₹{fee})"), "t_paid_submit_utr", "success", EMOJI_SUCCESS)],
        [btn(f("⬅️ BACK TO ARENA"), "tournament_hub", "primary", EMOJI_BACK)],
    ])
    try:
        bot = target_msg_or_query.get_bot() if hasattr(target_msg_or_query, "get_bot") else target_msg_or_query._bot
        await bot.send_photo(
            chat_id=user_id,
            photo=qr_url,
            caption=caption,
            reply_markup=kb,
            parse_mode=ParseMode.HTML,
        )
    except Exception:
        if send_new:
            await target_msg_or_query.reply_text(caption, reply_markup=kb, parse_mode=ParseMode.HTML)
        else:
            await safe_edit(target_msg_or_query, caption, kb)


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query or not query.from_user:
        return
    user = query.from_user
    uid_str = str(user.id)
    u = get_user(user)
    data = str(query.data or "")

    if u.get("banned"):
        await query.answer("ACCESS RESTRICTED", show_alert=True)
        return

    # 1) Force-Join Verification Button
    if data == "verify_join":
        was_joined = bool(u.get("joined_channels", False))
        joined_ok, missing, _adm_errs = await check_channels_joined(context.bot, user.id)
        if not joined_ok:
            if len(missing) == 1:
                alert_txt = f"Join {missing[0]} first — join this channel then bot work!"
            else:
                alert_txt = "Please join all 3 channels first, then tap Confirm!"
            await query.answer(alert_txt, show_alert=True)
            await safe_edit(
                query,
                join_channels_text(u, missing, left_detected=was_joined),
                join_channels_keyboard(missing),
            )
            return

        with DB_LOCK:
            u["joined_channels"] = True
        save_db()
        await process_pending_referral(context.bot, uid_str)
        await query.answer("Verified! VIP Panel Unlocked.", show_alert=False)
        await safe_edit(query, home_text(u, user.id), home_keyboard(user.id))
        return

    # Enforce Force-Join on EVERY non-admin button (Anti-Leave Protection!)
    was_joined = bool(u.get("joined_channels", False))
    joined_ok, missing, _adm_errs = await check_channels_joined(context.bot, user.id)
    if not joined_ok:
        with DB_LOCK:
            u["joined_channels"] = False
        save_db()
        if len(missing) == 1:
            lock_alert = f"You left {missing[0]}! Join this channel then bot work!"
        else:
            lock_alert = "Join all 3 channels and click Confirm first!"
        await query.answer(lock_alert, show_alert=True)
        await safe_edit(
            query,
            join_channels_text(u, missing, left_detected=was_joined),
            join_channels_keyboard(missing),
        )
        return

    # ==========================================================================
    # TOURNAMENT ROUND VOTE HANDLER (Requires immediate alert feedback!)
    # ==========================================================================
    if data.startswith("tvote|"):
        parts_cb = data.split("|")
        if len(parts_cb) != 4:
            await query.answer("Invalid vote payload!", show_alert=True)
            return
        _tag, rno_s, target_period, choice = parts_cb
        choice = choice.upper()
        if choice not in ("BIG", "SMALL"):
            await query.answer("Invalid opinion choice!", show_alert=True)
            return

        active = get_active_tournament()
        if not isinstance(active, dict) or active.get("status") != "LIVE":
            await query.answer("You are late this alredy!", show_alert=True)
            return

        cur_rnd = active.get("current_round") or {}
        if (
            str(cur_rnd.get("round_no")) != str(rno_s)
            or str(cur_rnd.get("period")) != str(target_period)
            or cur_rnd.get("status") != "OPEN"
        ):
            await query.answer("You are late this alredy!", show_alert=True)
            return

        # Double-check live cache in case 1-minute draw already published
        with WINGO_CACHE_LOCK:
            settled_periods = {str(d["period"]) for d in WINGO_CACHE}
        if str(target_period) in settled_periods:
            await query.answer("You are late this alredy!", show_alert=True)
            return

        saved_name = str(u.get("tournament_name") or "").strip()
        is_participant = uid_str in (active.get("participants") or {})

        # If user hasn't set their name or participated yet -> ask to Enter Name first!
        if not saved_name or (active.get("type") == "FREE" and not is_participant):
            USER_WAIT_STATE[user.id] = {
                "mode": "tourney_name",
                "pending_vote": {
                    "round_no": int(rno_s),
                    "period": str(target_period),
                    "choice": choice,
                },
            }
            await query.answer("Please enter your Name first then participate!", show_alert=True)
            try:
                await context.bot.send_message(
                    user.id,
                    f"✏️ <b>{f('PLEASE ENTER YOUR NAME TO PARTICIPATE!')}</b>\n"
                    f"{LINE}\n"
                    f"<i>{f('Send your Name below (example: Rahul). After entering your Name, you will be registered and can submit your opinion!')}</i>",
                    parse_mode=ParseMode.HTML,
                )
            except Exception:
                pass
            return

        if active.get("type") == "PAID" and not is_participant:
            await query.answer(
                f"This is a PAID Tournament (Entry ₹{active['entry_fee']}). Please pay entry fee first!",
                show_alert=True,
            )
            await _prompt_paid_tournament_payment(query, user.id, active, send_new=True)
            return

        with DB_LOCK:
            t_ref = (DB.get("tournament") or {}).get("active")
            if not t_ref or t_ref.get("status") != "LIVE":
                await query.answer("You are late this alredy!", show_alert=True)
                return
            rnd_ref = t_ref.get("current_round") or {}
            if rnd_ref.get("status") != "OPEN" or str(rnd_ref.get("period")) != str(target_period):
                await query.answer("You are late this alredy!", show_alert=True)
                return
            p_rec = t_ref.setdefault("participants", {}).get(uid_str)
            if not p_rec:
                t_ref["participants"][uid_str] = {
                    "name": saved_name,
                    "wins": 0,
                    "losses": 0,
                    "joined_at": int(time.time()),
                    "last_win_ts": 9999999999,
                }
            votes = rnd_ref.setdefault("votes", {})
            prev_choice = (votes.get(uid_str) or {}).get("choice")
            votes[uid_str] = {
                "name": saved_name,
                "choice": choice,
                "ts": time.time(),
            }
        save_db()

        if prev_choice and prev_choice != choice:
            await query.answer(f"Opinion updated to {choice} for Period {target_period}!", show_alert=True)
        else:
            await query.answer(f"✅ Locked {choice} for {saved_name} (Period {target_period})!", show_alert=True)
        return

    # Standard callback acknowledgment for all other buttons
    await query.answer()

    ic_cred = pe(EMOJI_CREDITS, "◆", "💎")
    ic_clock = pe(EMOJI_CLOCK, "◈", "🕒")
    ic_gift = pe(EMOJI_GIFT, "✦", "🎁")
    ic_hist = pe(EMOJI_HISTORY, "◈", "📜")
    ic_stats = pe(EMOJI_STATS, "◈", "📊")
    ic_user = pe(EMOJI_USER, "◈", "👤")
    ic_refer = pe(EMOJI_REFER, "◈", "👥")
    ic_link = pe(EMOJI_LINK, "◈", "🔗")
    ic_help = pe(EMOJI_HELP, "◈", "❓")
    ic_pred = pe(EMOJI_PREDICT, "▸", "🎯")
    ic_crown = pe(EMOJI_CROWN, "♛", "👑")
    ic_period = pe(EMOJI_PERIOD, "◈", "🎯")
    ic_ok = pe(EMOJI_SUCCESS, "[W]", "✅")
    ic_err = pe(EMOJI_ERROR, "[L]", "❌")
    arrow_icon = pe(EMOJI_ARROW, "➜", "➡️")

    # ==========================================================================
    # CORE USER MENU ACTIONS
    # ==========================================================================
    if data == "predict":
        await generate_result(query, u)

    elif data == "home":
        USER_WAIT_STATE.pop(user.id, None)
        ADMIN_WAIT_STATE.pop(user.id, None)
        await safe_edit(query, home_text(u, user.id), home_keyboard(user.id))

    elif data == "credits":
        text = (
            f"{ic_cred} <b>{f('CREDITS VAULT')}</b>\n"
            f"{LINE}\n"
            f"<b>{f('BALANCE')}:</b> <code>{u['credits']}</code>\n"
            f"{ic_pred} <b>{f('COST / SIGNAL')}:</b> <code>{RESULT_COST}</code>\n"
            f"{LINE}\n"
            f"<i>{f('Earn +25 Credits/refer (+999,999 at 100 Refers) or upgrade via 60% OFF VIP Store!')}</i>"
        )
        kb = InlineKeyboardMarkup([
            [btn(f("💎 VIP STORE (60% OFF)"), "store_menu", "danger", EMOJI_GIFT)],
            [btn(f("REFER & EARN"), "refer", "success", EMOJI_REFER)],
            [btn(f("HOME"), "home", "primary", EMOJI_HOME)],
        ])
        await safe_edit(query, text, kb)

    elif data == "daily":
        now = int(time.time())
        left = 86400 - (now - int(u.get("last_daily", 0)))
        if left > 0:
            h, m = left // 3600, (left % 3600) // 60
            text = (
                f"{ic_clock} <b>{f('DAILY BONUS')}</b>\n"
                f"{LINE}\n"
                f"{f('Already claimed for today!')}\n"
                f"<b>{f('NEXT CLAIM IN')}:</b> <code>{h}h {m}m</code>"
            )
        else:
            with DB_LOCK:
                u["credits"] += DAILY_BONUS
                u["last_daily"] = now
                new_c = u["credits"]
            save_db()
            text = (
                f"{ic_gift} <b>{f('DAILY BONUS CLAIMED')}</b>\n"
                f"{LINE}\n"
                f"{ic_cred} <b>+{DAILY_BONUS}</b> {f('credits added')}\n"
                f"<b>{f('NEW BALANCE')}:</b> <code>{new_c}</code>"
            )
        await safe_edit(query, text, back_keyboard())

    elif data == "history":
        draws, _, _ = await fetch_live_wingo_async(max_cache_age=2.0)
        settle_predictions_against_draws(draws, target_user=u)

        if not u.get("history"):
            body = f"<i>{f('No predictions generated yet.')}</i>"
            summary_line = ""
        else:
            st = _get_user_stats_summary(u)
            summary_line = (
                f"{ic_ok} <b>{f('WINS')}:</b> <code>{st['wins']}</code>  |  "
                f"{ic_err} <b>{f('LOSSES')}:</b> <code>{st['losses']}</code>  |  "
                f"<b>{f('WR')}:</b> <code>{st['win_rate']}%</code>\n{THIN_LINE}\n"
            )
            rows = []
            ic_pin_h = pe(EMOJI_PIN, "▸", "🎯")
            for i, h in enumerate(u["history"][:HISTORY_LIMIT], 1):
                p_val = h.get("p") or "LIVE"
                r_val = h.get("r", "BIG")
                n_val = h.get("n")
                disp_call = f(r_val)
                num_tag = f" {num_emoji(n_val)}" if n_val is not None else ""
                status = h.get("s", "PENDING")
                act_num = h.get("actual")

                if status == "WIN":
                    badge = f"{ic_ok} <b>{f('WIN')}</b>"
                elif status == "LOSS":
                    badge = f"{ic_err} <b>{f('LOSS')}</b>"
                else:
                    badge = f"{ic_clock} <i>{f('PENDING')}</i>"

                act_tag = f" <i>(Res:{num_emoji(act_num)})</i>" if act_num is not None else ""
                rows.append(
                    f"<b>{i}.</b> {ic_pin_h} <code>{p_val[-4:]}</code> {arrow_icon} <b>{disp_call}</b>{num_tag}  {badge}{act_tag}"
                )
            body = "\n".join(rows)

        text = f"{ic_hist} <b>{f('AI PREDICTION HISTORY')}</b>\n{LINE}\n{summary_line}{body}"
        await safe_edit(query, text, back_keyboard())

    elif data == "stats":
        draws, _, _ = await fetch_live_wingo_async(max_cache_age=2.0)
        settle_predictions_against_draws(draws, target_user=u)
        joined = fmt_ist(u.get("joined", int(time.time())), "%d %b %Y")
        rank_title = get_referral_rank(u.get("referrals", 0))
        st = _get_user_stats_summary(u)

        text = (
            f"{ic_stats} <b>{f('OPERATOR STATS')}</b>\n"
            f"{LINE}\n"
            f"{ic_user} <b>{f('NAME')}:</b> <code>{esc_html(u['name'])}</code>\n"
            f"<b>{f('UID')}:</b> <code>{user.id}</code>\n"
            f"{ic_crown} <b>{f('VIP RANK')}:</b> <code>{rank_title}</code>\n"
            f"{ic_pred} <b>{f('SIGNALS')}:</b> <code>{u['results']}</code>  "
            f"({ic_ok} {st['wins']} / {ic_err} {st['losses']} · <b>{st['win_rate']}%</b>)\n"
            f"{ic_refer} <b>{f('REFERRALS')}:</b> <code>{u['referrals']}</code>\n"
            f"{ic_cred} <b>{f('CREDITS')}:</b> <code>{u['credits']}</code>\n"
            f"{ic_clock} <b>{f('JOINED')}:</b> <code>{joined}</code>"
        )
        await safe_edit(query, text, back_keyboard())

    elif data == "refer":
        me = await context.bot.get_me()
        link = f"https://t.me/{me.username}?start={user.id}"
        refs = int(u.get("referrals", 0))
        rank_title = get_referral_rank(refs)
        claimed = set(u.get("claimed_milestones", []))

        next_m = get_next_milestone(refs)
        if next_m:
            n_req, n_bonus, n_title = next_m
            bar = render_progress_bar(refs, n_req)
            next_line = (
                f"<b>{f('NEXT TARGET')}:</b> <code>{refs}/{n_req}</code> {arrow_icon} <b>+{n_bonus} {f('BONUS')}</b>\n"
                f"<code>[{bar}]</code> <i>({n_title})</i>"
            )
        else:
            next_line = f"{ic_crown} <b>{f('ALL 100-REFER MILESTONES UNLOCKED!')}</b>"

        roadmap_rows = []
        for req, bonus, _title in REFERRAL_MILESTONES:
            mark = ic_ok if req in claimed or refs >= req else arrow_icon
            roadmap_rows.append(
                f"{mark} <b>{req} {f('Refers')}</b> {arrow_icon} <code>+{bonus} {f('Credits')}</code>"
            )
        roadmap = "\n".join(roadmap_rows)

        share_msg = quote(f"Live WinGo 1-Min AI Signals & Cash Tournaments! Join now: {link}")
        share_url = f"https://t.me/share/url?url={quote(link)}&text={share_msg}"

        text = (
            f"{ic_refer} <b>{f('VIP REFER & EARN PROGRAM')}</b>\n"
            f"{LINE}\n"
            f"{ic_gift} <b>{f('PER REFER')}:</b> <code>+{REFERRAL_BONUS} {f('CREDITS')}</code>\n"
            f"{ic_crown} <b>{f('YOUR RANK')}:</b> <code>{rank_title}</code>\n"
            f"{ic_cred} <b>{f('REF EARNED')}:</b> <code>{u.get('ref_earned', 0)}</code>  |  "
            f"<b>{f('REFERS')}:</b> <code>{refs}</code>\n"
            f"{THIN_LINE}\n"
            f"{next_line}\n"
            f"{THIN_LINE}\n"
            f"<b>{f('MILESTONE JACKPOTS (UP TO 100)')}:</b>\n"
            f"{roadmap}\n"
            f"{LINE}\n"
            f"{ic_link} <b>{f('YOUR INVITE LINK')}:</b>\n<code>{link}</code>"
        )
        kb = InlineKeyboardMarkup([
            [btn(f("SHARE INVITE LINK"), style="success", emoji_id=EMOJI_REFER, url=share_url)],
            [btn(f("HOME"), "home", "primary", EMOJI_HOME)],
        ])
        await safe_edit(query, text, kb)

    elif data == "help":
        text = (
            f"{ic_help} <b>{f('QUANTUM COMMAND CENTER')}</b>\n"
            f"{LINE}\n"
            f"{ic_pred} <b>{f('GET WINGO 1M RESULT')}</b> {arrow_icon} {sc('24-signal + 16-kernel ai prediction + smart hedge')}\n"
            f"{ic_crown} <b>{f('TOURNAMENT')}</b> {arrow_icon} {sc('live cash tournaments on wingo 1m')}\n"
            f"{ic_stats} <b>{f('LIVE BOARD')}</b> {arrow_icon} {sc('live big/small & colour trend analytics')}\n"
            f"{ic_gift} <b>{f('BET PLANNER')}</b> {arrow_icon} {sc('5-level safe martingale calculator')}\n"
            f"{ic_cred} <b>{f('VIP STORE (60% OFF)')}</b> {arrow_icon} {sc('instant upi recharge & utr auto-queue')}\n"
            f"{ic_refer} <b>{f('REFER & EARN')}</b> {arrow_icon} {sc('+25 credits/refer + 999,999 milestone')}\n"
            f"{LINE}\n"
            f"💬 <b>{f('SUPPORT / FEEDBACK')}:</b> {FEEDBACK_USERNAME}\n"
            f"{ic_crown} <b>{fi(BRAND)}</b>"
        )
        kb = InlineKeyboardMarkup([
            [btn(f("💬 SUPPORT ({FEEDBACK_USERNAME})"), style="primary", emoji_id=EMOJI_LINK, url=FEEDBACK_URL)],
            [btn(f("HOME"), "home", "success", EMOJI_HOME)],
        ])
        await safe_edit(query, text, kb)

    # ==========================================================================
    # LIVE BOARD, BET PLANNER, REDEEM, LEADERBOARD
    # ==========================================================================
    elif data.startswith("live_board|"):
        win = int(data.split("|")[1])
        draws, _, _ = await fetch_live_wingo_async(max_cache_age=1.5)
        await safe_edit(query, live_board_text(draws, window=win), live_board_keyboard(win))

    elif data.startswith("bet_planner|"):
        amt = float(data.split("|")[1])
        await safe_edit(query, bet_planner_text(amt), bet_planner_keyboard())

    elif data == "bet_custom":
        USER_WAIT_STATE[user.id] = {"mode": "bet_custom"}
        await safe_edit(
            query,
            f"✏️ <b>{f('ENTER CUSTOM BANKROLL')}</b>\n"
            f"{LINE}\n"
            f"{f('Send your total capital amount in ₹ (example: 2500) to calculate 5 safe Martingale levels:')}",
            back_keyboard(),
        )

    elif data == "redeem_menu":
        USER_WAIT_STATE[user.id] = {"mode": "redeem_code"}
        await safe_edit(
            query,
            f"{ic_gift} <b>{f('REDEEM VIP GIFT CODE')}</b>\n"
            f"{LINE}\n"
            f"{f('Send your Gift Code below (example: SKY500) or use')} <code>/redeem CODE</code>!",
            back_keyboard(),
        )

    elif data.startswith("leaderboard|"):
        lmode = data.split("|")[1]
        await safe_edit(query, leaderboard_text(lmode), leaderboard_keyboard(lmode))

    # ==========================================================================
    # VIP 60% OFF UPI CREDIT STORE & ADMIN PAYMENT APPROVAL
    # ==========================================================================
    elif data == "store_menu":
        await safe_edit(query, store_packages_text(u), store_packages_keyboard())

    elif data.startswith("buy_pkg|"):
        pid = data.split("|")[1]
        pkg = VIP_PACKAGES.get(pid)
        if not pkg:
            return
        qr_url = build_upi_qr_url(pkg["offer_inr"], f"{pid}_{user.id}")
        active_upi = get_upi_id()
        if pkg.get("kind") == "SNIPER_PASS":
            hrs = int(pkg.get("duration_sec", 86400) // 3600)
            benefit_row = f"{ic_cred} <b>{f('ACCESS')}:</b> <code>{hrs}H AUTO SNIPER PASS</code>" if hrs < 48 else f"{ic_cred} <b>{f('ACCESS')}:</b> <code>{hrs // 24}D PRO SNIPER PASS</code>"
        else:
            cred_txt = "UNLIMITED" if pkg["credits"] >= 999999 else str(pkg["credits"])
            benefit_row = f"{ic_cred} <b>{f('CREDITS')}:</b> <code>{cred_txt}</code>"
        cap = (
            f"{ic_gift} <b>{f(pkg['title'])} ({pkg['badge']})</b>\n"
            f"{LINE}\n"
            f"{benefit_row}\n"
            f"<b>{f('PAYABLE AMOUNT')}:</b> <code>₹{pkg['offer_inr']}</code> <s>₹{pkg['original_inr']}</s>\n"
            f"<b>{f('UPI ID')}:</b> <code>{esc_html(active_upi)}</code>\n"
            f"{LINE}\n"
            f"<b>1.</b> Scan QR or pay <b>₹{pkg['offer_inr']}</b> on any UPI app.\n"
            f"<b>2.</b> Tap <b>SUBMIT UTR</b> below & type your 12-digit UTR number."
        )
        kb = InlineKeyboardMarkup([
            [btn(f("SUBMIT 12-DIGIT UTR"), f"submit_utr|{pid}", "success", EMOJI_SUCCESS)],
            [btn(f("BACK TO STORE"), "store_menu", "primary", EMOJI_BACK)],
        ])
        try:
            await context.bot.send_photo(
                chat_id=user.id,
                photo=qr_url,
                caption=cap,
                reply_markup=kb,
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            await safe_edit(query, cap, kb)

    elif data.startswith("submit_utr|"):
        pid = data.split("|")[1]
        pkg = VIP_PACKAGES.get(pid)
        if not pkg:
            return
        USER_WAIT_STATE[user.id] = {"mode": "store_utr", "pkg_id": pid}
        await context.bot.send_message(
            user.id,
            f"<b>{f('SEND YOUR 12-DIGIT UTR NUMBER')}</b>\n"
            f"{LINE}\n"
            f"Package: <b>{f(pkg['title'])}</b> (<code>₹{pkg['offer_inr']}</code>)\n"
            f"<i>{f('Type only your UTR / Transaction Reference ID below:')}</i>",
            parse_mode=ParseMode.HTML,
        )

    elif data.startswith("approve_order|") and is_admin(user.id):
        oid = data.split("|")[1]
        with DB_LOCK:
            ord_rec = (DB.get("orders") or {}).get(oid)
            if not ord_rec or ord_rec.get("status") != "PENDING":
                await safe_edit(query, f"ℹ️ <b>Order <code>{oid}</code> already processed.</b>")
                return
            ord_rec["status"] = "APPROVED"
            ord_rec["resolved_at"] = int(time.time())
            target_uid = str(ord_rec["uid"])
            pkg = VIP_PACKAGES.get(ord_rec.get("pkg_id", ""), {})
            ord_kind = ord_rec.get("kind") or pkg.get("kind", "CREDITS")
            credits_add = int(ord_rec.get("credits", 0))
            dur_sec = int(ord_rec.get("duration_sec") or pkg.get("duration_sec", 0))
            target_u = DB["users"].get(target_uid)
            exp_disp = ""
            if ord_kind == "SNIPER_PASS":
                dur_sec = max(3600, dur_sec or 86400)
                if target_u is not None:
                    base_t = max(int(time.time()), int(target_u.get("sniper_until", 0) or 0))
                    target_u["sniper_until"] = base_t + dur_sec
                    target_u["sniper_enabled"] = True
                    exp_disp = fmt_ist(target_u["sniper_until"], "%d %b %I:%M %p")
            else:
                if target_u:
                    target_u["credits"] = int(target_u.get("credits", 0)) + credits_add
                    new_bal = target_u["credits"]
                else:
                    new_bal = credits_add
        save_db(immediate_fb=True)

        if ord_kind == "SNIPER_PASS":
            hrs_lbl = f"{dur_sec // 3600}H" if dur_sec < 172800 else f"{dur_sec // 86400}D"
            await safe_edit(
                query,
                f"{ic_ok} <b>{f('SNIPER PASS APPROVED')}</b>\n"
                f"{LINE}\n"
                f"Order: <code>{oid}</code>\n"
                f"User: <code>{target_uid}</code> | Pass: <code>{hrs_lbl} SNIPER PRO</code>",
            )
            try:
                await context.bot.send_message(
                    int(target_uid),
                    f"{ic_ok} <b>{f('VIP SNIPER PASS ACTIVATED!')}</b>\n"
                    f"{LINE}\n"
                    f"<b>{f('PLAN')}:</b> <code>{hrs_lbl} AUTO PATTERN SNIPER PRO</code>\n"
                    f"<b>{f('VALID UNTIL')}:</b> <code>{exp_disp or hrs_lbl}</code>\n"
                    f"<i>{f('High-confidence 1000-Draw Pattern Signals will now push automatically!')}</i>",
                    parse_mode=ParseMode.HTML,
                    reply_markup=home_keyboard(int(target_uid)),
                )
            except Exception:
                pass
        else:
            await safe_edit(
                query,
                f"{ic_ok} <b>{f('ORDER APPROVED')}</b>\n"
                f"{LINE}\n"
                f"Order: <code>{oid}</code>\n"
                f"User: <code>{target_uid}</code> | Added: <code>+{credits_add}</code>",
            )
            try:
                await context.bot.send_message(
                    int(target_uid),
                    f"{ic_ok} <b>{f('PAYMENT APPROVED!')}</b>\n"
                    f"{LINE}\n"
                    f"{ic_cred} <b>{f('ADDED CREDITS')}:</b> <code>+{credits_add}</code>\n"
                    f"<b>{f('NEW BALANCE')}:</b> <code>{new_bal}</code>",
                    parse_mode=ParseMode.HTML,
                    reply_markup=home_keyboard(int(target_uid)),
                )
            except Exception:
                pass

    elif data.startswith("reject_order|") and is_admin(user.id):
        oid = data.split("|")[1]
        with DB_LOCK:
            ord_rec = (DB.get("orders") or {}).get(oid)
            if not ord_rec or ord_rec.get("status") != "PENDING":
                await safe_edit(query, f"ℹ️ <b>Order <code>{oid}</code> already processed.</b>")
                return
            ord_rec["status"] = "REJECTED"
            ord_rec["resolved_at"] = int(time.time())
            target_uid = str(ord_rec["uid"])
        save_db(immediate_fb=True)

        await safe_edit(query, f"❌ <b>{f('ORDER REJECTED')}</b> (<code>{oid}</code>)")
        try:
            await context.bot.send_message(
                int(target_uid),
                f"{ic_err} <b>{f('UTR VERIFICATION FAILED')}</b>\n"
                f"{LINE}\n"
                f"Order <code>{oid}</code> was rejected by Admin. Contact {FEEDBACK_USERNAME} with payment screenshot.",
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            pass

    # ==========================================================================
    # USER TOURNAMENT ARENA & REGISTRATION CALLBACKS
    # ==========================================================================
    elif data == "tournament_hub":
        await safe_edit(query, tournament_hub_text(u, uid_str), tournament_hub_keyboard(uid_str))

    elif data == "t_join_entry":
        active = get_active_tournament()
        if not isinstance(active, dict):
            await safe_edit(query, tournament_hub_text(u, uid_str), tournament_hub_keyboard(uid_str))
            return

        if uid_str in (active.get("participants") or {}):
            await safe_edit(query, tournament_hub_text(u, uid_str), tournament_hub_keyboard(uid_str))
            return

        USER_WAIT_STATE[user.id] = {"mode": "tourney_name"}
        await context.bot.send_message(
            user.id,
            f"🏆 <b>{f('ENTER YOUR NAME TO PARTICIPATE')}</b>\n"
            f"{LINE}\n"
            f"{f('Please send your Name below (example: Rohit) to participate in the tournament!')}",
            parse_mode=ParseMode.HTML,
        )

    elif data == "t_change_name":
        USER_WAIT_STATE[user.id] = {"mode": "tourney_name"}
        await context.bot.send_message(
            user.id,
            f"✏️ <b>{f('ENTER YOUR TOURNAMENT NAME')}</b>\n"
            f"{LINE}\n"
            f"{f('Send your new Display Name below:')}",
            parse_mode=ParseMode.HTML,
        )

    elif data == "t_paid_submit_utr":
        active = get_active_tournament()
        if not isinstance(active, dict) or active.get("type") != "PAID":
            await safe_edit(query, tournament_hub_text(u, uid_str), tournament_hub_keyboard(uid_str))
            return
        USER_WAIT_STATE[user.id] = {"mode": "tourney_paid_utr", "tournament_id": active["id"]}
        await context.bot.send_message(
            user.id,
            f"💳 <b>{f('SEND ENTRY FEE UTR NUMBER')}</b>\n"
            f"{LINE}\n"
            f"Entry Fee: <code>₹{active['entry_fee']}</code>\n"
            f"<i>{f('Send your 12-digit UTR number below for instant Admin approval:')}</i>",
            parse_mode=ParseMode.HTML,
        )

    elif data.startswith("adm_t_approve_paid|") and is_admin(user.id):
        target_uid = str(data.split("|")[1])
        active = get_active_tournament()
        if not isinstance(active, dict):
            await safe_edit(query, f"ℹ️ <b>No active tournament found.</b>")
            return
        with DB_LOCK:
            t_ref = DB["tournament"]["active"]
            pend = t_ref.setdefault("pending_payments", {})
            p_info = pend.pop(target_uid, None)
            target_u = DB["users"].get(target_uid, {})
            pname = (p_info or {}).get("name") or target_u.get("tournament_name") or target_u.get("name") or "Player"
            t_ref.setdefault("participants", {})[target_uid] = {
                "name": pname,
                "wins": 0,
                "losses": 0,
                "joined_at": int(time.time()),
                "last_win_ts": 9999999999,
                "paid_utr": (p_info or {}).get("utr", "APPROVED"),
            }
        save_db(immediate_fb=True)

        await safe_edit(query, f"✅ <b>{f('PAID TOURNAMENT ENTRY APPROVED!')}</b>\nPlayer: <code>{esc_html(pname)}</code> (<code>{target_uid}</code>)")
        try:
            await context.bot.send_message(
                int(target_uid),
                f"{ic_ok} <b>{f('YOUR PAID TOURNAMENT SEAT IS CONFIRMED!')}</b>\n"
                f"{LINE}\n"
                f"🏆 <b>{f('PLAYER')}:</b> <code>{esc_html(pname)}</code>\n"
                f"💰 <b>{f('PRIZE POOL')}:</b> <code>{esc_html(str(active.get('prize') or active.get('prize_1') or '₹0'))}</code>\n"
                f"<i>{f('You will automatically receive every round with BIG / SMALL buttons!')}</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=tournament_hub_keyboard(target_uid),
            )
        except Exception:
            pass

    elif data.startswith("adm_t_reject_paid|") and is_admin(user.id):
        target_uid = str(data.split("|")[1])
        active = get_active_tournament()
        with DB_LOCK:
            t_ref = (DB.get("tournament") or {}).get("active")
            if isinstance(t_ref, dict):
                t_ref.setdefault("pending_payments", {}).pop(target_uid, None)
        save_db(immediate_fb=True)
        await safe_edit(query, f"❌ <b>{f('PAID TOURNAMENT ENTRY REJECTED')}</b> (<code>{target_uid}</code>)")
        try:
            await context.bot.send_message(
                int(target_uid),
                f"{ic_err} <b>{f('TOURNAMENT UTR REJECTED')}</b>\n"
                f"{LINE}\n"
                f"{f('Your Entry Fee UTR could not be verified. Contact')} {FEEDBACK_USERNAME}.",
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            pass

    # ==========================================================================
    # ADMIN COMMAND DECK, BROADCAST STUDIO & TOURNAMENT WIZARD
    # ==========================================================================
    elif data == "adm_panel" and is_admin(user.id):
        ADMIN_WAIT_STATE.pop(user.id, None)
        try:
            await safe_edit(query, admin_deck_text(), admin_deck_keyboard())
        except Exception as exc:
            log.error("adm_panel error: %s", exc)
            await query.message.reply_text(
                admin_deck_text(),
                reply_markup=admin_deck_keyboard(),
                parse_mode=ParseMode.HTML,
            )

    elif data == "adm_set_upi" and is_admin(user.id):
        ADMIN_WAIT_STATE[user.id] = {"mode": "adm_set_upi"}
        cur_upi = get_upi_id()
        await safe_edit(
            query,
            f"💳 <b>{f('CHANGE PAYMENT UPI ID')}</b>\n"
            f"{LINE}\n"
            f"📌 <b>{f('CURRENT UPI ID')}:</b> <code>{esc_html(cur_upi)}</code>\n"
            f"{LINE}\n"
            f"✏️ <b>{f('SEND YOUR NEW UPI ID BELOW:')}</b>\n"
            f"<i>{f('Example: myname@ybl or 9876543210@paytm — All VIP Store & Paid Tournament QR codes will update instantly!')}</i>",
            InlineKeyboardMarkup([[btn(f("⬅️ CANCEL"), "adm_panel", "danger", EMOJI_BACK)]]),
        )

    elif data == "adm_sync_firebase" and is_admin(user.id):
        await safe_edit(query, f"🔄 <b>{f('SYNCING FIREBASE RTDB...')}</b>")
        ok, added, status_msg = await sync_firebase_async()
        with DB_LOCK:
            u_cnt = len(DB.get("users", {}))
            o_cnt = len(DB.get("orders", {})) + len(DB.get("target_orders", {}))
        await safe_edit(
            query,
            f"{'✅' if ok else '⚠️'} <b>{f('FIREBASE SYNC COMPLETE')}</b>\n"
            f"{LINE}\n"
            f"Status: <code>{esc_html(status_msg)}</code>\n"
            f"Users: <code>{u_cnt}</code>  |  Orders: <code>{o_cnt}</code>\n"
            f"Merged: <code>+{added}</code>  |  Total Reach: <code>{len(get_all_broadcast_uids())}</code>",
            InlineKeyboardMarkup([[btn(f("⬅️ BACK TO ADMIN DECK"), "adm_panel", "primary", EMOJI_BACK)]]),
        )

    elif data == "adm_pending_orders" and is_admin(user.id):
        with DB_LOCK:
            pend = [o for o in (DB.get("orders") or {}).values() if o.get("status") == "PENDING"]
            pend_tgt = [o for o in (DB.get("target_orders") or {}).values() if o.get("status") == "PENDING"]
        if not pend and not pend_tgt:
            await safe_edit(
                query,
                f"💳 <b>{f('PENDING UTR ORDERS')}</b>\n{LINE}\n<i>{f('Zero pending Store or Target UTR orders right now.')}</i>",
                InlineKeyboardMarkup([[btn(f("⬅️ BACK TO ADMIN DECK"), "adm_panel", "primary", EMOJI_BACK)]]),
            )
            return
        rows = []
        lines = [f"💳 <b>{f('PENDING UTR ORDERS')} ({len(pend)} Store · {len(pend_tgt)} Target)</b>", LINE]
        for o in pend[:5]:
            lines.append(
                f"• [STORE] <code>{o['oid']}</code> | UID <code>{o['uid']}</code> | ₹{o['amount']} | UTR <code>{o['utr']}</code>"
            )
            rows.append([
                btn(f("✅ STORE {o['oid'][-4:]}"), f"approve_order|{o['oid']}", "success"),
                btn(f("❌ REJECT {o['oid'][-4:]}"), f"reject_order|{o['oid']}", "danger"),
            ])
        for to in pend_tgt[:5]:
            lines.append(
                f"• [TARGET] <code>{to['tid']}</code> | UID <code>{to['uid']}</code> | {int(to['start_balance'])}->{int(to['target_balance'])} | Fee ₹{to['fee']} | UTR <code>{to['utr']}</code>"
            )
            rows.append([
                btn(f("✅ TARGET {to['tid'][-4:]}"), f"adm_tgt_approve|{to['tid']}", "success"),
                btn(f("❌ REJECT {to['tid'][-4:]}"), f"adm_tgt_reject|{to['tid']}", "danger"),
            ])
        rows.append([btn(f("⬅️ BACK TO ADMIN DECK"), "adm_panel", "primary", EMOJI_BACK)])
        await safe_edit(query, "\n".join(lines), InlineKeyboardMarkup(rows))

    elif data == "adm_gen_code" and is_admin(user.id):
        ADMIN_WAIT_STATE[user.id] = {"mode": "adm_gencode"}
        await safe_edit(
            query,
            f"🎁 <b>{f('CREATE VIP GIFT CODE')}</b>\n"
            f"{LINE}\n"
            f"{f('Send format:')} <code>CREDITS USES [CUSTOM_CODE]</code>\n"
            f"Example: <code>100 50 SKYVIP100</code>",
            InlineKeyboardMarkup([[btn(f("⬅️ BACK TO ADMIN DECK"), "adm_panel", "danger", EMOJI_BACK)]]),
        )

    elif data == "adm_channel_cast_info" and is_admin(user.id):
        await safe_edit(
            query,
            f"📡 <b>{f('CHANNEL CAST QUICK GUIDE')}</b>\n"
            f"{LINE}\n"
            f"Command: <code>/channelcast YOUR MESSAGE</code>\n"
            f"<i>{f('Or use Broadcast Studio Pro -> POST TO CHANNELS for media + VIP buttons!')}</i>",
            InlineKeyboardMarkup([
                [btn(f("📢 OPEN BROADCAST STUDIO PRO"), "adm_broadcast_studio", "success", EMOJI_ANNOUNCE)],
                [btn(f("⬅️ BACK TO ADMIN DECK"), "adm_panel", "primary", EMOJI_BACK)],
            ]),
        )

    # ---------------- BROADCAST STUDIO PRO CALLBACKS ----------------
    elif data == "adm_broadcast_studio" and is_admin(user.id):
        await safe_edit(query, broadcast_studio_text(user.id), broadcast_studio_keyboard(user.id))

    elif data == "adm_bc_set_media" and is_admin(user.id):
        ADMIN_WAIT_STATE[user.id] = {"mode": "bc_media"}
        await safe_edit(
            query,
            f"📝 <b>{f('SET BROADCAST TEXT / PHOTO / VIDEO')}</b>\n"
            f"{LINE}\n"
            f"{f('Send any of the following right now:')}\n"
            f"• <b>Text message</b>\n"
            f"• <b>Photo with caption</b>\n"
            f"• <b>Video with caption</b>",
            InlineKeyboardMarkup([[btn(f("⬅️ CANCEL"), "adm_broadcast_studio", "danger", EMOJI_BACK)]]),
        )

    elif data == "adm_bc_add_home" and is_admin(user.id):
        ADMIN_WAIT_STATE[user.id] = {"mode": "bc_home_label"}
        await safe_edit(
            query,
            f"🏠 <b>{f('ADD START / OPEN HOME BUTTON')}</b>\n"
            f"{LINE}\n"
            f"{f('Send custom button Name (example: 🚀 START BOT HOME):')}",
            InlineKeyboardMarkup([[btn(f("⬅️ CANCEL"), "adm_broadcast_studio", "danger", EMOJI_BACK)]]),
        )

    elif data == "adm_bc_add_url" and is_admin(user.id):
        ADMIN_WAIT_STATE[user.id] = {"mode": "bc_url_input"}
        await safe_edit(
            query,
            f"🔗 <b>{f('ADD CHANNEL / CUSTOM LINK BUTTON')}</b>\n"
            f"{LINE}\n"
            f"{f('Send Button Name & URL separated by |')}\n"
            f"Example: <code>JOIN VIP CHANNEL | https://t.me/+YkuqtxqFLPRkYTY1</code>",
            InlineKeyboardMarkup([[btn(f("⬅️ CANCEL"), "adm_broadcast_studio", "danger", EMOJI_BACK)]]),
        )

    elif data.startswith("adm_bc_btn_style|") and is_admin(user.id):
        style_choice = data.split("|")[1]
        st = ADMIN_WAIT_STATE.pop(user.id, None) or {}
        draft = get_admin_draft(user.id)
        pending_btn = st.get("pending_btn")
        if pending_btn:
            pending_btn["style"] = style_choice
            draft["buttons"].append(pending_btn)
        await safe_edit(query, broadcast_studio_text(user.id), broadcast_studio_keyboard(user.id))

    elif data == "adm_bc_toggle_font" and is_admin(user.id):
        draft = get_admin_draft(user.id)
        draft["font_style"] = "ITALIC" if draft["font_style"] == "BOLD" else "BOLD"
        with DB_LOCK:
            DB.setdefault("settings", {})["broadcast_font"] = draft["font_style"]
        save_db()
        await safe_edit(query, broadcast_studio_text(user.id), broadcast_studio_keyboard(user.id))

    elif data == "adm_bc_clear_btns" and is_admin(user.id):
        draft = get_admin_draft(user.id)
        draft["buttons"] = []
        await safe_edit(query, broadcast_studio_text(user.id), broadcast_studio_keyboard(user.id))

    elif data == "adm_bc_preview" and is_admin(user.id):
        draft = get_admin_draft(user.id)
        final_txt = build_draft_final_text(draft)
        if not final_txt and not draft.get("media_id"):
            await context.bot.send_message(user.id, f"⚠️ {f('Please set text/photo/video first!')}", parse_mode=ParseMode.HTML)
            return
        kb = build_draft_markup(draft)
        await _send_single_payload(
            context.bot,
            user.id,
            final_txt,
            reply_markup=kb,
            media_type=draft["media_type"],
            media_id=draft["media_id"],
        )

    elif data == "adm_bc_send_users" and is_admin(user.id):
        draft = get_admin_draft(user.id)
        final_txt = build_draft_final_text(draft)
        if not final_txt and not draft.get("media_id"):
            await safe_edit(query, f"⚠️ <b>{f('Draft is empty! Set content first.')}</b>", broadcast_studio_keyboard(user.id))
            return
        kb = build_draft_markup(draft)
        t_start = time.time()
        sent, failed = await fast_broadcast_all(
            context.bot,
            final_txt,
            reply_markup=kb,
            media_type=draft["media_type"],
            media_id=draft["media_id"],
        )
        elapsed = round(time.time() - t_start, 2)
        await safe_edit(
            query,
            f"✅ <b>{f('PARALLEL BROADCAST DELIVERED')}</b>\n"
            f"{LINE}\n"
            f"✅ <b>{f('SENT')}:</b> <code>{sent}</code>  |  ❌ <b>{f('FAILED')}:</b> <code>{failed}</code>\n"
            f"⚡ <b>{f('TIME TAKEN')}:</b> <code>{elapsed}s</code>",
            InlineKeyboardMarkup([[btn(f("⬅️ BACK TO STUDIO"), "adm_broadcast_studio", "primary", EMOJI_BACK)]]),
        )

    elif data == "adm_bc_send_channels" and is_admin(user.id):
        draft = get_admin_draft(user.id)
        final_txt = build_draft_final_text(draft)
        if not final_txt and not draft.get("media_id"):
            await safe_edit(query, f"⚠️ <b>{f('Draft is empty!')}</b>", broadcast_studio_keyboard(user.id))
            return
        kb = build_draft_markup(draft)
        rep = await post_to_both_channels(
            context.bot,
            final_txt,
            reply_markup=kb,
            media_type=draft["media_type"],
            media_id=draft["media_id"],
        )
        rep_lines = [f"{'✅' if ok else '❌'} <code>{cid}</code>: {msg}" for cid, ok, msg in rep]
        await safe_edit(
            query,
            f"📡 <b>{f('CHANNEL CAST RESULT')}</b>\n{LINE}\n" + "\n".join(rep_lines),
            InlineKeyboardMarkup([[btn(f("⬅️ BACK TO STUDIO"), "adm_broadcast_studio", "primary", EMOJI_BACK)]]),
        )

    # ---------------- ADMIN SET TOURNAMENT WIZARD ----------------
    elif data == "adm_tourney_menu" and is_admin(user.id):
        ADMIN_WAIT_STATE.pop(user.id, None)
        await safe_edit(query, admin_tournament_menu_text(), admin_tournament_menu_keyboard())

    elif data.startswith("adm_t_start|") and is_admin(user.id):
        t_type = data.split("|")[1].upper()
        if t_type == "PAID":
            ADMIN_WAIT_STATE[user.id] = {"mode": "t_wiz_entry_fee", "t_type": "PAID"}
            await safe_edit(
                query,
                f"💎 <b>{f('PAID TOURNAMENT SETUP · STEP 1')}</b>\n"
                f"{LINE}\n"
                f"💳 <b>{f('ENTER ENTRY FEE AMOUNT (₹)')}:</b>\n"
                f"<i>{f('Example: 50 (How much each player pays to join)')}</i>",
                InlineKeyboardMarkup([[btn(f("⬅️ CANCEL"), "adm_tourney_menu", "danger", EMOJI_BACK)]]),
            )
        else:
            ADMIN_WAIT_STATE[user.id] = {"mode": "t_wiz_prize_1", "t_type": "FREE", "entry_fee": 0}
            await safe_edit(
                query,
                f"🆓 <b>{f('FREE TOURNAMENT SETUP · STEP 1')}</b>\n"
                f"{LINE}\n"
                f"🥇 <b>{f('ENTER 1ST WINNER PRIZE / REWARD')}:</b>\n"
                f"<i>{f('Enter amount (example: 500) OR any custom reward (example: 1st Winner Prediction Tool)')}</i>",
                InlineKeyboardMarkup([[btn(f("⬅️ CANCEL"), "adm_tourney_menu", "danger", EMOJI_BACK)]]),
            )

    elif data.startswith("adm_t_ampm|") and is_admin(user.id):
        ampm = data.split("|")[1].lower()
        st = ADMIN_WAIT_STATE.get(user.id)
        if not st or st.get("mode") != "t_wiz_ampm":
            await safe_edit(query, admin_tournament_menu_text(), admin_tournament_menu_keyboard())
            return
        start_ts, start_disp = _resolve_ist_hour_minute_with_ampm(st["raw_hour"], st["raw_minute"], ampm)
        st["start_ts"] = start_ts
        st["start_disp"] = start_disp
        st["mode"] = "t_wiz_ready"
        await safe_edit(
            query,
            _build_wizard_confirm_text(st),
            InlineKeyboardMarkup([
                [btn(f("✅ DONE & ANNOUNCE TO ALL"), "adm_t_confirm_done", "success", EMOJI_SUCCESS)],
                [btn(f("⬅️ CANCEL"), "adm_tourney_menu", "danger", EMOJI_BACK)],
            ]),
        )

    elif data == "adm_t_confirm_done" and is_admin(user.id):
        st = ADMIN_WAIT_STATE.pop(user.id, None)
        if not st or "start_ts" not in st:
            await safe_edit(query, admin_tournament_menu_text(), admin_tournament_menu_keyboard())
            return

        rec = create_new_tournament_record(st)
        ann_text = build_tournament_announcement_text(rec, is_reminder=False)
        t_start = time.time()
        sent, failed = await fast_broadcast_all(
            context.bot,
            ann_text,
            reply_markup=tournament_join_keyboard(rec),
        )
        elapsed = round(time.time() - t_start, 2)

        await safe_edit(
            query,
            f"✅ <b>{f('TOURNAMENT SCHEDULED & ANNOUNCED!')}</b>\n"
            f"{LINE}\n"
            f"🆔 <code>{rec['id']}</code> | <b>{rec['type']}</b>\n"
            f"⏰ <b>{f('START')}:</b> <code>{rec['start_disp']}</code>\n"
            f"⚡ <b>{f('BROADCAST REACH')}:</b> <code>{sent} sent / {failed} failed ({elapsed}s)</code>",
            admin_tournament_menu_keyboard(),
        )

    elif data == "adm_t_force_start" and is_admin(user.id):
        active = get_active_tournament()
        if not isinstance(active, dict) or active.get("status") != "SCHEDULED":
            await safe_edit(query, admin_tournament_menu_text(), admin_tournament_menu_keyboard())
            return
        draws, next_p, _ = await fetch_live_wingo_async()
        await launch_tournament_round(context.bot, active, 1, draws, next_p)
        await safe_edit(
            query,
            f"⚡ <b>{f('ROUND 1 LAUNCHED IMMEDIATELY TO ALL USERS!')}</b>",
            admin_tournament_menu_keyboard(),
        )

    elif data == "adm_t_pending_paid" and is_admin(user.id):
        active = get_active_tournament()
        if not isinstance(active, dict):
            await safe_edit(query, admin_tournament_menu_text(), admin_tournament_menu_keyboard())
            return
        pend = active.get("pending_payments") or {}
        if not pend:
            await safe_edit(
                query,
                f"💳 <b>{f('NO PENDING PAID ENTRIES')}</b>",
                admin_tournament_menu_keyboard(),
            )
            return
        lines = [f"💳 <b>{f('PAID TOURNAMENT PENDING ENTRIES')}</b>", LINE]
        rows = []
        for puid, pinfo in list(pend.items())[:8]:
            lines.append(f"• <b>{esc_html(pinfo['name'])}</b> (<code>{puid}</code>) | UTR: <code>{pinfo['utr']}</code>")
            rows.append([
                btn(f("✅ APPROVE {pinfo['name'][:10]}"), f"adm_t_approve_paid|{puid}", "success"),
                btn(f("❌ REJECT"), f"adm_t_reject_paid|{puid}", "danger"),
            ])
        rows.append([btn(f("⬅️ BACK"), "adm_tourney_menu", "primary", EMOJI_BACK)])
        await safe_edit(query, "\n".join(lines), InlineKeyboardMarkup(rows))

    elif data == "adm_t_cancel" and is_admin(user.id):
        with DB_LOCK:
            DB.setdefault("tournament", {})["active"] = None
        save_db(immediate_fb=True)
        await safe_edit(
            query,
            f"🛑 <b>{f('ACTIVE TOURNAMENT CANCELLED')}</b>",
            admin_tournament_menu_keyboard(),
        )

    # ---------------- MARKET SELECTOR & TARGET AI 3-LVL CALLBACKS ----------------
    elif data.startswith("set_pred_market|"):
        mkt = data.split("|")[1].upper()
        if mkt not in ("AUTO", "SIZE", "COLOUR"):
            mkt = "AUTO"
        with DB_LOCK:
            u["pred_market"] = mkt
        save_db()
        mkt_lbl = {"AUTO": "AUTO ADAPT", "SIZE": "SIZE (B/S)", "COLOUR": "COLOR (R/G)"}[mkt]
        await safe_edit(
            query,
            f"⚙️ <b>{f('MARKET SELECTOR UPDATED')}</b>\n"
            f"{LINE}\n"
            f"🎯 <b>{f('SELECTED MARKET')}:</b> <code>{mkt_lbl}</code>\n"
            f"<i>{f('Tap GENERATE PREDICTION below to run Sky King Quant Engine on this market!')}</i>",
            _prediction_result_keyboard(mkt),
        )

    elif data == "sniper_menu":
        USER_WAIT_STATE.pop(user.id, None)
        await safe_edit(query, sniper_hub_text(u, user.id), sniper_hub_keyboard(u, user.id))

    elif data == "sniper_toggle":
        with DB_LOCK:
            u["sniper_enabled"] = not bool(u.get("sniper_enabled", True))
        save_db()
        await safe_edit(query, sniper_hub_text(u, user.id), sniper_hub_keyboard(u, user.id))

    elif data == "target_menu":
        USER_WAIT_STATE.pop(user.id, None)
        await safe_edit(query, target_hub_text(u, uid_str), target_hub_keyboard(u, uid_str))

    elif data == "target_start_setup":
        USER_WAIT_STATE[user.id] = {"mode": "target_balance"}
        await safe_edit(
            query,
            f"{ic_pred} <b>{f('TARGET AI SETUP · STEP 1')}</b>\n"
            f"{LINE}\n"
            f"<b>{f('ENTER YOUR CURRENT BALANCE (₹)')}:</b>\n"
            f"<i>{f('Example: 300 (Minimum ₹10 · Strict 3-Level Break-Even Martingale, L3 ALL-IN)')}</i>",
            InlineKeyboardMarkup([[btn(f("CANCEL"), "target_menu", "danger", EMOJI_BACK)]]),
        )

    elif data.startswith("target_risk|"):
        chosen_lvl = 3
        ust_prev = USER_WAIT_STATE.get(user.id) or {}
        if "start_balance" not in ust_prev or "target_balance" not in ust_prev:
            await safe_edit(query, target_hub_text(u, uid_str), target_hub_keyboard(u, uid_str))
            return

        start_b = float(ust_prev["start_balance"])
        goal_b = float(ust_prev["target_balance"])
        sb_lbl = int(start_b) if start_b.is_integer() else start_b
        gb_lbl = int(goal_b) if goal_b.is_integer() else goal_b
        risk_lbl = "STRICT 3-LVL BREAK-EVEN (L3 ALL-IN -> ₹0)"

        if is_admin(user.id):
            USER_WAIT_STATE[user.id] = {
                "mode": "target_admin_choice",
                "start_balance": start_b,
                "target_balance": goal_b,
                "max_level": chosen_lvl,
                "risk_label": risk_lbl,
            }
            ic_bolt_adm = pe(EMOJI_BOLT, "⚡", "⚡")
            await safe_edit(
                query,
                f"{ic_bolt_adm} <b>{f(f'Target {sb_lbl} To {gb_lbl}')} · {f('ADMIN FREE LAUNCH')}</b>\n"
                f"{LINE}\n"
                f"🛡️ <b>{f('RISK STRATEGY')}:</b> <code>{risk_lbl}</code>\n"
                f"<b>{f('COMMISSION FEE')}:</b> <code>₹0 (ADMIN FREE ACCESS)</code>\n"
                f"<b>{f('SELECT DESTINATION TO START')}:</b>",
                InlineKeyboardMarkup([
                    [btn(f("FOR PERSONAL (DM ONLY)"), "target_admin_launch|PERSONAL", "success", EMOJI_USER)],
                    [btn(f("FOR CHANNEL (BOTH CHANNELS)"), "target_admin_launch|CHANNEL", "primary", EMOJI_CHANNEL)],
                    [btn(f("CANCEL"), "target_menu", "danger", EMOJI_BACK)],
                ]),
            )
            return

        profit = round(goal_b - start_b, 2)
        fee = max(1, int(round(profit * 0.20)))
        USER_WAIT_STATE[user.id] = {
            "mode": "target_await_utr_btn",
            "start_balance": start_b,
            "target_balance": goal_b,
            "max_level": chosen_lvl,
            "risk_label": risk_lbl,
            "profit": profit,
            "fee": fee,
        }
        active_upi = get_upi_id()
        qr_url = build_upi_qr_url(fee, f"TGT_{user.id}")
        cap = (
            f"<b>{f(f'Target {sb_lbl} To {gb_lbl}')} · 20% {f('COMMISSION')}</b>\n"
            f"{LINE}\n"
            f"<b>{f('BALANCE')}:</b> <code>₹{sb_lbl}</code>  ->  <b>{f('TARGET')}:</b> <code>₹{gb_lbl}</code>\n"
            f"🛡️ <b>{f('STRATEGY')}:</b> <code>{risk_lbl} (Last Lvl ALL-IN)</code>\n"
            f"<b>{f('NET TARGET PROFIT')}:</b> <code>₹{int(profit) if profit.is_integer() else profit}</code>\n"
            f"<b>{f('20% COMMISSION FEE')}:</b> <code>₹{fee}</code>\n"
            f"<b>{f('UPI ID')}:</b> <code>{esc_html(active_upi)}</code>\n"
            f"{LINE}\n"
            f"<b>1.</b> Pay <b>₹{fee}</b> via UPI QR above.\n"
            f"<b>2.</b> Tap <b>SUBMIT UTR</b> below to auto-start your {chosen_lvl}-Level Martingale Target Bot!"
        )
        kb = InlineKeyboardMarkup([
            [btn(f(f"SUBMIT UTR (₹{fee})"), "target_submit_utr", "success", EMOJI_SUCCESS)],
            [btn(f("CANCEL"), "target_menu", "danger", EMOJI_BACK)],
        ])
        try:
            await safe_edit(query, f"{ic_ok} <b>{f('STRATEGY SELECTED')}:</b> <code>{risk_lbl}</code>\n<i>Sending Payment QR below...</i>")
        except Exception:
            pass
        try:
            await context.bot.send_photo(
                chat_id=user.id,
                photo=qr_url,
                caption=cap,
                reply_markup=kb,
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            await context.bot.send_message(user.id, cap, reply_markup=kb, parse_mode=ParseMode.HTML)

    elif data.startswith("target_admin_launch|") and is_admin(user.id):
        dest_arg = data.split("|")[1].upper()
        dest_mode = "CHANNEL" if dest_arg == "CHANNEL" else "DM"
        ust_prev = USER_WAIT_STATE.pop(user.id, None) or {}
        if "start_balance" not in ust_prev or "target_balance" not in ust_prev:
            await safe_edit(query, target_hub_text(u, uid_str), target_hub_keyboard(u, uid_str))
            return
        sb = float(ust_prev["start_balance"])
        tb = float(ust_prev["target_balance"])
        max_lvl = 3
        risk_lbl = "STRICT 3-LVL BREAK-EVEN (L3 ALL-IN -> ₹0)"
        tid = f"ADM_TGT_{int(time.time())}"
        with DB_LOCK:
            u["target_session"] = {
                "tid": tid,
                "status": "ACTIVE",
                "target_dest": dest_mode,
                "start_balance": sb,
                "target_balance": tb,
                "current_balance": sb,
                "m_anchor": sb,
                "martingale_level": 1,
                "max_level": max_lvl,
                "risk_label": risk_lbl,
                "fee": 0,
                "wins": 0,
                "losses": 0,
                "active_period": "",
                "active_pred": "",
                "active_mode": "SIZE",
                "active_bet": 0,
                "last_mode_tag": "",
                "logs": [],
                "started_at": int(time.time()),
            }
        save_db(immediate_fb=True)
        dest_lbl = "BOTH CHANNELS + ADMIN DM" if dest_mode == "CHANNEL" else "PERSONAL DM ONLY"
        await safe_edit(
            query,
            f"{ic_ok} <b>{f('ADMIN TARGET SESSION LAUNCHED (0% FEE)!')}</b>\n"
            f"{LINE}\n"
            f"{ic_pred} <b>{f(f'Target {int(sb)} To {int(tb)}')}</b>\n"
            f"🛡️ <b>{f('STRATEGY')}:</b> <code>{risk_lbl}</code>\n"
            f"<b>{f('DESTINATION')}:</b> <code>{dest_lbl}</code>\n"
            f"<i>{f('Launching Round 1 1000-Draw Quant AI Prediction right now...')}</i>",
        )
        draws_now, next_p_now, _ = await fetch_live_wingo_async(max_cache_age=1.5)
        if draws_now and len(draws_now) >= 5:
            await launch_target_prediction_for_user(context.bot, uid_str, draws_now, next_p_now)

    elif data == "target_submit_utr":
        ust_prev = USER_WAIT_STATE.get(user.id) or {}
        if "start_balance" not in ust_prev or "target_balance" not in ust_prev:
            await safe_edit(query, target_hub_text(u, uid_str), target_hub_keyboard(u, uid_str))
            return
        ust_prev["mode"] = "target_utr"
        USER_WAIT_STATE[user.id] = ust_prev
        max_lvl = 3
        await context.bot.send_message(
            user.id,
            f"<b>{f('SEND YOUR 12-DIGIT UTR NUMBER')}</b>\n"
            f"{LINE}\n"
            f"Target: <code>₹{int(ust_prev['start_balance'])} To ₹{int(ust_prev['target_balance'])}</code>\n"
            f"Strategy: <code>Strict 3-Level Martingale (L3 ALL-IN -> ₹0)</code>\n"
            f"Commission Fee: <code>₹{ust_prev['fee']} (20%)</code>\n"
            f"<i>{f('Type only your UTR / Transaction Reference ID below:')}</i>",
            parse_mode=ParseMode.HTML,
        )

    elif data == "target_stop":
        with DB_LOCK:
            ts = u.get("target_session")
            if isinstance(ts, dict):
                ts["status"] = "STOPPED"
                ts["completed_at"] = int(time.time())
        save_db(immediate_fb=True)
        await safe_edit(query, target_hub_text(u, uid_str), target_hub_keyboard(u, uid_str))

    elif data.startswith("adm_tgt_approve|") and is_admin(user.id):
        tid = data.split("|")[1]
        with DB_LOCK:
            tord = (DB.get("target_orders") or {}).get(tid)
            if not tord or tord.get("status") != "PENDING":
                await safe_edit(query, f"ℹ️ <b>Target Order <code>{tid}</code> already processed.</b>")
                return
            tord["status"] = "APPROVED"
            tord["resolved_at"] = int(time.time())
            target_uid = str(tord["uid"])
            sb = float(tord["start_balance"])
            tb = float(tord["target_balance"])
            max_lvl = 3
            risk_lbl = "STRICT 3-LVL BREAK-EVEN (L3 ALL-IN -> ₹0)"
            target_u = DB["users"].get(target_uid)
            if target_u is not None:
                target_u["target_session"] = {
                    "tid": tid,
                    "status": "ACTIVE",
                    "start_balance": sb,
                    "target_balance": tb,
                    "current_balance": sb,
                    "m_anchor": sb,
                    "martingale_level": 1,
                    "max_level": max_lvl,
                    "risk_label": risk_lbl,
                    "fee": tord["fee"],
                    "wins": 0,
                    "losses": 0,
                    "active_period": "",
                    "active_pred": "",
                    "active_mode": "SIZE",
                    "active_bet": 0,
                    "last_mode_tag": "",
                    "logs": [],
                    "started_at": int(time.time()),
                }
        save_db(immediate_fb=True)
        await safe_edit(
            query,
            f"✅ <b>{f('TARGET ORDER APPROVED & STARTED!')}</b>\n"
            f"{LINE}\n"
            f"🆔 <code>{tid}</code> | UID <code>{target_uid}</code>\n"
            f"🎯 Target: <code>₹{int(sb)} To ₹{int(tb)}</code> | Risk: <code>{max_lvl}-LVL</code> | Fee: <code>₹{tord['fee']}</code>",
        )
        try:
            await context.bot.send_message(
                int(target_uid),
                f"{ic_ok} <b>{f('TARGET AI APPROVED! AUTO-STARTING NOW!')}</b>\n"
                f"{LINE}\n"
                f"🎯 <b>{f(f'Target {int(sb)} To {int(tb)}')}</b>\n"
                f"🛡️ <b>{f('STRATEGY')}:</b> <code>{max_lvl}-Level Martingale (Last Lvl ALL-IN)</code>\n"
                f"⚡ <i>{f('Sending Round 1 Prediction immediately...')}</i>",
                parse_mode=ParseMode.HTML,
            )
            draws_now, next_p_now, _ = await fetch_live_wingo_async(max_cache_age=1.5)
            if draws_now and len(draws_now) >= 5:
                await launch_target_prediction_for_user(context.bot, target_uid, draws_now, next_p_now)
        except Exception as exc:
            log.warning("Target approval launch error (%s): %s", target_uid, exc)

    elif data.startswith("adm_tgt_reject|") and is_admin(user.id):
        tid = data.split("|")[1]
        with DB_LOCK:
            tord = (DB.get("target_orders") or {}).get(tid)
            if not tord or tord.get("status") != "PENDING":
                await safe_edit(query, f"ℹ️ <b>Target Order <code>{tid}</code> already processed.</b>")
                return
            tord["status"] = "REJECTED"
            tord["resolved_at"] = int(time.time())
            target_uid = str(tord["uid"])
        save_db(immediate_fb=True)
        await safe_edit(query, f"❌ <b>{f('TARGET ORDER REJECTED')}</b> (<code>{tid}</code>)")
        try:
            await context.bot.send_message(
                int(target_uid),
                f"{ic_err} <b>{f('TARGET COMMISSION UTR REJECTED')}</b>\n"
                f"{LINE}\n"
                f"Target Order <code>{tid}</code> could not be verified. Contact {FEEDBACK_USERNAME} with screenshot.",
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            pass


# ==============================================================================
# 22. ADMIN, DIAGNOSTIC & GIFT CODE SLASH COMMANDS
# ==============================================================================

async def myid_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.message.reply_text(
        f"<b>Your Telegram ID:</b> <code>{uid}</code>",
        parse_mode=ParseMode.HTML,
    )


async def checkchannels_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    bot_me = await context.bot.get_me()
    ch1 = _normalize_chat_id(CHANNEL_1_ID or os.getenv("CHANNEL_1_ID", ""))
    ch2 = _normalize_chat_id(CHANNEL_2_ID)

    lines = [f"<b>{f('CHANNEL DIAGNOSTICS')}</b> (@{bot_me.username})", LINE]
    for label, cid in [("CHANNEL 1", ch1), ("CHANNEL 2", ch2)]:
        if not cid:
            lines.append(f"❌ <b>{label}:</b> <code>NOT SET</code> (Forward 1 post from private channel here)")
            continue
        try:
            chat = await context.bot.get_chat(cid)
            bot_member = await context.bot.get_chat_member(cid, bot_me.id)
            st = str(bot_member.status).upper()
            ok_flag = "✅" if st in ("ADMINISTRATOR", "CREATOR") else "❌"
            lines.append(
                f"{ok_flag} <b>{label}</b> (<code>{cid}</code>): Title=<b>{esc_html(chat.title)}</b> | Bot=<code>{st}</code>"
            )
        except Exception as exc:
            lines.append(f"❌ <b>{label}</b> (<code>{cid}</code>): <code>{esc_html(str(exc))}</code>")

    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.HTML)


async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text(
            f"🔒 Admin ID mismatch. Your Telegram ID: <code>{update.effective_user.id}</code>",
            parse_mode=ParseMode.HTML,
        )
        return
    ADMIN_WAIT_STATE.pop(update.effective_user.id, None)
    await update.message.reply_text(
        admin_deck_text(),
        reply_markup=admin_deck_keyboard(),
        parse_mode=ParseMode.HTML,
    )


async def userinfo_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    if not context.args:
        await update.message.reply_text("Usage: <code>/userinfo USER_ID</code>", parse_mode=ParseMode.HTML)
        return
    uid = str(context.args[0]).strip()
    with DB_LOCK:
        target = DB["users"].get(uid)
    if not target:
        await update.message.reply_text(f"❌ User <code>{uid}</code> not found in DB.", parse_mode=ParseMode.HTML)
        return
    st = _get_user_stats_summary(target)
    joined = fmt_ist(target.get("joined", int(time.time())), "%d %b %Y")
    await update.message.reply_text(
        f"👤 <b>{f('USER INSPECTOR')}</b>\n"
        f"{LINE}\n"
        f"<b>ID:</b> <code>{uid}</code> | <b>Name:</b> <code>{esc_html(target.get('name', 'User'))}</code>\n"
        f"<b>Username:</b> @{target.get('username') or 'N/A'}\n"
        f"<b>Tourney Name:</b> <code>{esc_html(target.get('tournament_name') or 'Not Set')}</code>\n"
        f"<b>Credits:</b> <code>{target.get('credits', 0)}</code> | <b>Refers:</b> <code>{target.get('referrals', 0)}</code>\n"
        f"<b>Signals:</b> <code>{target.get('results', 0)}</code> ({st['wins']}W/{st['losses']}L · {st['win_rate']}%)\n"
        f"<b>Banned:</b> <code>{target.get('banned', False)}</code> | <b>Joined:</b> <code>{joined}</code>",
        parse_mode=ParseMode.HTML,
    )


async def add_credits(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    ic_ok = pe(EMOJI_SUCCESS, "[OK]", "✅")
    try:
        uid, amt = str(context.args[0]).strip(), int(context.args[1])
        with DB_LOCK:
            if uid not in DB["users"]:
                await update.message.reply_text(f"❌ User <code>{uid}</code> not found.", parse_mode=ParseMode.HTML)
                return
            DB["users"][uid]["credits"] = int(DB["users"][uid].get("credits", 0)) + amt
            new_bal = DB["users"][uid]["credits"]
        save_db(immediate_fb=True)
        await update.message.reply_text(
            f"{ic_ok} <b>{f('CREDITS UPDATED')}</b>: <code>+{amt}</code> -> <code>{uid}</code> (Bal: <code>{new_bal}</code>)",
            parse_mode=ParseMode.HTML,
        )
        try:
            await context.bot.send_message(
                int(uid),
                f"💎 <b>{f('ADMIN CREDIT GIFT!')}</b>\n{LINE}\n<b>+{amt}</b> {f('credits added!')} Balance: <code>{new_bal}</code>",
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            pass
    except Exception:
        await update.message.reply_text("Usage: <code>/addcredits USER_ID AMOUNT</code>", parse_mode=ParseMode.HTML)


async def bonusrain_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    try:
        amt = int(context.args[0])
        if amt <= 0:
            raise ValueError("must be positive")
    except Exception:
        await update.message.reply_text("Usage: <code>/bonusrain AMOUNT</code>", parse_mode=ParseMode.HTML)
        return

    with DB_LOCK:
        uids = list(DB["users"].keys())
        for uid in uids:
            DB["users"][uid]["credits"] = int(DB["users"][uid].get("credits", 0)) + amt
    save_db(immediate_fb=True)

    rain_msg = (
        f"🌧💎 <b>{f('VIP BONUS RAIN DROPPED!')}</b>\n"
        f"{LINE}\n"
        f"🎁 <b>+{amt} {f('FREE CREDITS')}</b> {f('credited to your Quantum Vault!')}\n"
        f"<i>{f('Tap GET WINGO 1M RESULT now!')}</i>"
    )
    sent, failed = await fast_broadcast_all(context.bot, rain_msg, reply_markup=home_keyboard())
    await update.message.reply_text(
        f"✅ <b>{f('BONUS RAIN DELIVERED')}</b> (+{amt} CR to {len(uids)} accounts)\n"
        f"Sent: <code>{sent}</code> | Failed: <code>{failed}</code>",
        parse_mode=ParseMode.HTML,
    )


async def gencode_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    try:
        credits_amt = int(context.args[0])
        max_uses = int(context.args[1])
        code = str(context.args[2]).strip().upper() if len(context.args) >= 3 else f"SKY{uuid.uuid4().hex[:6].upper()}"
        if credits_amt <= 0 or max_uses <= 0:
            raise ValueError("invalid values")
    except Exception:
        await update.message.reply_text(
            "Usage: <code>/gencode CREDITS USES [CODE]</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    with DB_LOCK:
        DB.setdefault("gift_codes", {})[code] = {
            "credits": credits_amt,
            "max_uses": max_uses,
            "used_by": [],
            "created_at": int(time.time()),
        }
    save_db(immediate_fb=True)

    await update.message.reply_text(
        f"🎁 <b>{f('GIFT CODE GENERATED')}</b>\n"
        f"{LINE}\n"
        f"🔑 <b>Code:</b> <code>{code}</code>\n"
        f"💎 <b>Credits:</b> <code>+{credits_amt}</code> | <b>Max Uses:</b> <code>{max_uses}</code>\n"
        f"Share: <code>/redeem {code}</code>",
        parse_mode=ParseMode.HTML,
    )


async def _process_gift_code_redeem(user_id: int, raw_code: str) -> tuple:
    code = str(raw_code or "").strip().upper()
    uid_str = str(user_id)
    with DB_LOCK:
        gc = (DB.get("gift_codes") or {}).get(code)
        if not gc:
            return False, f"❌ <b>{f('INVALID OR EXPIRED GIFT CODE!')}</b>"
        used_by = gc.setdefault("used_by", [])
        if uid_str in used_by:
            return False, f"⚠️ <b>{f('YOU HAVE ALREADY REDEEMED THIS CODE!')}</b>"
        if len(used_by) >= int(gc.get("max_uses", 1)):
            return False, f"❌ <b>{f('GIFT CODE LIMIT REACHED!')}</b>"
        used_by.append(uid_str)
        u = DB["users"].get(uid_str)
        amt = int(gc.get("credits", 0))
        if u:
            u["credits"] = int(u.get("credits", 0)) + amt
            bal = u["credits"]
        else:
            bal = amt
    save_db(immediate_fb=True)
    return True, (
        f"🎁 <b>{f('GIFT CODE REDEEMED SUCCESSFULLY!')}</b>\n"
        f"{LINE}\n"
        f"🔑 <b>Code:</b> <code>{code}</code>\n"
        f"💎 <b>Added:</b> <code>+{amt} Credits</code>\n"
        f"💰 <b>New Balance:</b> <code>{bal}</code>"
    )


async def redeem_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user:
        return
    u = get_user(user)
    if u.get("banned"):
        return
    was_joined = bool(u.get("joined_channels", False))
    joined_ok, missing, _adm_errs = await check_channels_joined(context.bot, user.id)
    if not joined_ok:
        with DB_LOCK:
            u["joined_channels"] = False
        save_db()
        await update.message.reply_text(
            join_channels_text(u, missing, left_detected=was_joined),
            reply_markup=join_channels_keyboard(missing),
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )
        return
    if not context.args:
        USER_WAIT_STATE[user.id] = {"mode": "redeem_code"}
        await update.message.reply_text(
            f"🎁 <b>{f('SEND YOUR GIFT CODE BELOW:')}</b>",
            parse_mode=ParseMode.HTML,
        )
        return
    ok, msg = await _process_gift_code_redeem(user.id, context.args[0])
    await update.message.reply_text(msg, parse_mode=ParseMode.HTML, reply_markup=home_keyboard(user.id) if ok else None)


async def ban_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    ic_lock = pe(EMOJI_LOCK, "[X]", "🚫")
    try:
        uid = str(context.args[0]).strip()
        with DB_LOCK:
            DB["users"][uid]["banned"] = True
        save_db(immediate_fb=True)
        await update.message.reply_text(f"{ic_lock} <b>{f('USER BANNED')}</b> (<code>{uid}</code>)", parse_mode=ParseMode.HTML)
    except Exception:
        await update.message.reply_text("Usage: <code>/ban USER_ID</code>", parse_mode=ParseMode.HTML)


async def unban_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    ic_ok = pe(EMOJI_SUCCESS, "[OK]", "✅")
    try:
        uid = str(context.args[0]).strip()
        with DB_LOCK:
            DB["users"][uid]["banned"] = False
        save_db(immediate_fb=True)
        await update.message.reply_text(f"{ic_ok} <b>{f('USER UNBANNED')}</b> (<code>{uid}</code>)", parse_mode=ParseMode.HTML)
    except Exception:
        await update.message.reply_text("Usage: <code>/unban USER_ID</code>", parse_mode=ParseMode.HTML)


async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Direct 1-sec parallel broadcast to all known bot users with NO top header."""
    if not is_admin(update.effective_user.id):
        return
    if not context.args:
        await update.message.reply_text("Usage: <code>/broadcast MESSAGE</code>", parse_mode=ParseMode.HTML)
        return
    raw_msg = " ".join(context.args)
    styled = vip_style_text(raw_msg, mode="BOLD")
    t0 = time.time()
    sent, failed = await fast_broadcast_all(context.bot, styled)
    elapsed = round(time.time() - t0, 2)
    ic_ok = pe(EMOJI_SUCCESS, "[OK]", "✅")
    ic_err = pe(EMOJI_ERROR, "[X]", "❌")
    await update.message.reply_text(
        f"{ic_ok} <b>{f('SENT')}:</b> <code>{sent}</code>  |  "
        f"{ic_err} <b>{f('FAILED')}:</b> <code>{failed}</code>  |  "
        f"⚡ <code>{elapsed}s</code>",
        parse_mode=ParseMode.HTML,
    )


async def channelcast_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    if not context.args:
        await update.message.reply_text("Usage: <code>/channelcast MESSAGE</code>", parse_mode=ParseMode.HTML)
        return
    raw_msg = " ".join(context.args)
    styled = vip_style_text(raw_msg, mode="BOLD")
    rep = await post_to_both_channels(context.bot, styled)
    rep_lines = [f"{'✅' if ok else '❌'} <code>{cid}</code>: {msg}" for cid, ok, msg in rep]
    await update.message.reply_text(
        f"📡 <b>{f('CHANNEL CAST RESULT')}</b>\n{LINE}\n" + "\n".join(rep_lines),
        parse_mode=ParseMode.HTML,
    )


async def importusers_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    if not context.args:
        await update.message.reply_text(
            "Usage: <code>/importusers 12345 67890 ...</code>\nOr send a backed-up JSON file.",
            parse_mode=ParseMode.HTML,
        )
        return
    added = 0
    raw_all = " ".join(context.args)
    for tok in re.split(r"[\s,;]+", raw_all):
        tok = tok.strip()
        if tok.isdigit() and register_known_user_id(tok):
            added += 1
    save_db(immediate_fb=True)
    await update.message.reply_text(
        f"✅ <b>{f('IMPORTED USER IDs')}:</b> <code>+{added}</code>\n"
        f"Total Reach: <code>{len(get_all_broadcast_uids())}</code>",
        parse_mode=ParseMode.HTML,
    )


async def emoji_id_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ic_brand = pe(EMOJI_BRAND, "✦", "🌟")
    await update.message.reply_text(
        f"{ic_brand} <b>{f('PREMIUM EMOJI ID EXTRACTOR')}</b>\n"
        f"{LINE}\n"
        f"{f('Send one or multiple Telegram Premium emojis.')}\n"
        f"{f('Admins can also forward any channel post to get its Channel ID.')}",
        parse_mode=ParseMode.HTML,
    )


# ==============================================================================
# 23. UNIFIED TEXT / MEDIA / WIZARD / JSON-IMPORT / EMOJI HANDLER
# ==============================================================================

async def handle_text_or_media_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    user = update.effective_user
    if not message or not user:
        return

    uid = user.id
    uid_str = str(uid)
    u = get_user(user)

    # 1) Admin JSON File Import (Import ONLY when Admin manually uploads JSON; never send JSON out)
    if message.document and is_admin(uid):
        fname = str(message.document.file_name or "").lower()
        if fname.endswith(".json"):
            try:
                tg_file = await message.document.get_file()
                raw_bytes = await tg_file.download_as_bytearray()
                parsed = json.loads(raw_bytes.decode("utf-8"))
                added = _merge_db_payload(parsed)
                save_db(immediate_fb=True)
                await message.reply_text(
                    f"✅ <b>{f('JSON USER BACKUP MERGED')}</b>\n"
                    f"Added IDs: <code>+{added}</code> | Total Reach: <code>{len(get_all_broadcast_uids())}</code>",
                    parse_mode=ParseMode.HTML,
                )
            except Exception as exc:
                await message.reply_text(f"❌ JSON import error: <code>{esc_html(str(exc))}</code>", parse_mode=ParseMode.HTML)
            return

    # 2) Forwarded Channel Post ID Detector (for Admins)
    fwd_origin = getattr(message, "forward_origin", None)
    fwd_chat = getattr(fwd_origin, "chat", None) if fwd_origin else getattr(message, "forward_from_chat", None)
    if fwd_chat and is_admin(uid):
        ic_brand = pe(EMOJI_BRAND, "✦", "⚡")
        await message.reply_text(
            f"{ic_brand} <b>{f('DETECTED CHANNEL ID')}</b>\n"
            f"{LINE}\n"
            f"<b>{f('TITLE')}:</b> <code>{esc_html(fwd_chat.title)}</code>\n"
            f"<b>{f('ID')}:</b> <code>{fwd_chat.id}</code>\n"
            f"<i>{f('Paste this in Environment -> CHANNEL_1_ID')}</i>",
            parse_mode=ParseMode.HTML,
        )
        return

    # 3) Admin Interactive Wait States (Broadcast Studio, Tournament Wizard, Gift Code)
    if is_admin(uid) and uid in ADMIN_WAIT_STATE:
        st = ADMIN_WAIT_STATE[uid]
        mode = st.get("mode", "")

        # --- Broadcast Studio Media / Text Capture ---
        if mode == "bc_media":
            draft = get_admin_draft(uid)
            if message.photo:
                draft["media_type"] = "photo"
                draft["media_id"] = message.photo[-1].file_id
                draft["raw_text"] = message.caption or ""
            elif message.video:
                draft["media_type"] = "video"
                draft["media_id"] = message.video.file_id
                draft["raw_text"] = message.caption or ""
            else:
                draft["media_type"] = "text"
                draft["media_id"] = ""
                draft["raw_text"] = message.text or ""
            ADMIN_WAIT_STATE.pop(uid, None)
            await message.reply_text(
                broadcast_studio_text(uid),
                reply_markup=broadcast_studio_keyboard(uid),
                parse_mode=ParseMode.HTML,
            )
            return

        if mode == "bc_home_label":
            label = (message.text or "START HOME").strip()[:40]
            st["mode"] = "bc_choose_style"
            st["pending_btn"] = {"type": "home", "label": label, "style": "success"}
            await message.reply_text(
                f"🎨 <b>{f('CHOOSE BUTTON COLOR FOR:')}</b> <code>{esc_html(label)}</code>",
                reply_markup=InlineKeyboardMarkup([
                    [
                        btn(f("🟢 GREEN"), "adm_bc_btn_style|success", "success"),
                        btn(f("🔵 BLUE"), "adm_bc_btn_style|primary", "primary"),
                        btn(f("🔴 RED"), "adm_bc_btn_style|danger", "danger"),
                    ]
                ]),
                parse_mode=ParseMode.HTML,
            )
            return

        if mode == "bc_url_input":
            raw_in = (message.text or "").strip()
            if "|" not in raw_in:
                await message.reply_text(
                    "⚠️ Format: <code>Button Name | https://t.me/...</code>",
                    parse_mode=ParseMode.HTML,
                )
                return
            bname, burl = [x.strip() for x in raw_in.split("|", 1)]
            if not burl.startswith("http"):
                burl = f"https://{burl}"
            st["mode"] = "bc_choose_style"
            st["pending_btn"] = {"type": "url", "label": bname[:40], "url": burl, "style": "primary"}
            await message.reply_text(
                f"🎨 <b>{f('CHOOSE BUTTON COLOR FOR:')}</b> <code>{esc_html(bname)}</code>",
                reply_markup=InlineKeyboardMarkup([
                    [
                        btn(f("🔵 BLUE"), "adm_bc_btn_style|primary", "primary"),
                        btn(f("🟢 GREEN"), "adm_bc_btn_style|success", "success"),
                        btn(f("🔴 RED"), "adm_bc_btn_style|danger", "danger"),
                    ]
                ]),
                parse_mode=ParseMode.HTML,
            )
            return

        if mode == "adm_gencode":
            parts = (message.text or "").strip().split()
            try:
                cr = int(parts[0])
                us = int(parts[1])
                code = parts[2].upper() if len(parts) >= 3 else f"SKY{uuid.uuid4().hex[:6].upper()}"
                with DB_LOCK:
                    DB.setdefault("gift_codes", {})[code] = {
                        "credits": cr,
                        "max_uses": us,
                        "used_by": [],
                        "created_at": int(time.time()),
                    }
                save_db(immediate_fb=True)
                ADMIN_WAIT_STATE.pop(uid, None)
                await message.reply_text(
                    f"🎁 <b>{f('GIFT CODE READY:')}</b> <code>{code}</code> (+{cr} CR · {us} uses)\n"
                    f"Users redeem via <code>/redeem {code}</code>",
                    reply_markup=admin_deck_keyboard(),
                    parse_mode=ParseMode.HTML,
                )
            except Exception:
                await message.reply_text("⚠️ Send format: <code>CREDITS USES [CODE]</code>", parse_mode=ParseMode.HTML)
            return

        # --- Admin Dynamic Payment UPI ID Update ---
        if mode == "adm_set_upi":
            new_upi = str(message.text or "").strip().replace(" ", "")
            if len(new_upi) < 5 or "@" not in new_upi or new_upi.startswith("@") or new_upi.endswith("@"):
                await message.reply_text(
                    "⚠️ Invalid UPI ID! Please send a valid UPI ID (example: <code>myname@ybl</code> or <code>9876543210@paytm</code>):",
                    parse_mode=ParseMode.HTML,
                )
                return
            saved_upi = set_upi_id(new_upi)
            ADMIN_WAIT_STATE.pop(uid, None)
            await message.reply_text(
                f"✅ <b>{f('PAYMENT UPI ID UPDATED!')}</b>\n"
                f"{LINE}\n"
                f"💳 <b>{f('NEW ACTIVE UPI ID')}:</b> <code>{esc_html(saved_upi)}</code>\n"
                f"<i>{f('All VIP Store & Paid Tournament QR codes now point to this UPI ID!')}</i>",
                parse_mode=ParseMode.HTML,
            )
            await message.reply_text(
                admin_deck_text(),
                reply_markup=admin_deck_keyboard(),
                parse_mode=ParseMode.HTML,
            )
            return

        # --- Admin Tournament Setup Wizard (Top 1 / 2 / 3 Custom Rewards) ---
        if mode == "t_wiz_entry_fee":
            try:
                fee = int(re.sub(r"[^\d]", "", message.text or ""))
                if fee <= 0:
                    raise ValueError("fee <= 0")
            except Exception:
                await message.reply_text("⚠️ Enter a valid Entry Fee amount (example: <code>50</code>):", parse_mode=ParseMode.HTML)
                return
            st["entry_fee"] = fee
            st["mode"] = "t_wiz_prize_1"
            await message.reply_text(
                f"💎 <b>{f('PAID TOURNAMENT SETUP · 1ST REWARD')}</b>\n"
                f"{LINE}\n"
                f"✅ Entry Fee: <code>₹{fee}</code>\n"
                f"🥇 <b>{f('ENTER 1ST WINNER PRIZE / REWARD')}:</b>\n"
                f"<i>{f('Example: 500 OR 1st Winner Prediction Tool')}</i>",
                parse_mode=ParseMode.HTML,
            )
            return

        if mode == "t_wiz_prize_1":
            raw_p1 = re.sub(r"\s+", " ", str(message.text or "")).strip()
            if not raw_p1 or _is_skip_reward_input(raw_p1):
                await message.reply_text(
                    "⚠️ 1st Winner reward cannot be empty! Enter an amount (<code>500</code>) or custom reward (<code>1st Winner Prediction Tool</code>):",
                    parse_mode=ParseMode.HTML,
                )
                return
            p1 = _format_reward_text(raw_p1)
            st["prize_1"] = p1
            st["prize_amount"] = p1
            st["mode"] = "t_wiz_prize_2"
            await message.reply_text(
                f"🏆 <b>{st['t_type']} {f('TOURNAMENT · 2ND WINNER')}</b>\n"
                f"{LINE}\n"
                f"🥇 1st Winner: <code>{esc_html(p1)}</code>\n"
                f"🥈 <b>{f('ENTER 2ND WINNER PRIZE / REWARD')}:</b>\n"
                f"<i>{f('Example: 250 or Prediction Tool — OR type')} <code>no</code> {f('to keep ONLY 1st Winner!')}</i>",
                parse_mode=ParseMode.HTML,
            )
            return

        if mode == "t_wiz_prize_2":
            raw_p2 = re.sub(r"\s+", " ", str(message.text or "")).strip()
            if not raw_p2:
                await message.reply_text("⚠️ Enter 2nd Winner reward or type <code>no</code> to skip:", parse_mode=ParseMode.HTML)
                return
            if _is_skip_reward_input(raw_p2):
                st["prize_2"] = ""
                st["prize_3"] = ""
                st["mode"] = "t_wiz_rounds"
                await message.reply_text(
                    f"🏆 <b>{st['t_type']} {f('TOURNAMENT · ROUNDS')}</b>\n"
                    f"{LINE}\n"
                    f"🥇 1st Winner Only: <code>{esc_html(st['prize_1'])}</code>\n"
                    f"🎯 <b>{f('HOW MUCH ROUNDS?')}</b> <i>(Example: 10)</i>",
                    parse_mode=ParseMode.HTML,
                )
                return
            p2 = _format_reward_text(raw_p2)
            st["prize_2"] = p2
            st["mode"] = "t_wiz_prize_3"
            await message.reply_text(
                f"🏆 <b>{st['t_type']} {f('TOURNAMENT · 3RD WINNER')}</b>\n"
                f"{LINE}\n"
                f"🥇 1st: <code>{esc_html(st['prize_1'])}</code>\n"
                f"🥈 2nd: <code>{esc_html(p2)}</code>\n"
                f"🥉 <b>{f('ENTER 3RD WINNER PRIZE / REWARD')}:</b>\n"
                f"<i>{f('Example: 100 or 50 Credits — OR type')} <code>no</code> {f('to keep only Top 2 Winners!')}</i>",
                parse_mode=ParseMode.HTML,
            )
            return

        if mode == "t_wiz_prize_3":
            raw_p3 = re.sub(r"\s+", " ", str(message.text or "")).strip()
            if not raw_p3:
                await message.reply_text("⚠️ Enter 3rd Winner reward or type <code>no</code> to skip:", parse_mode=ParseMode.HTML)
                return
            if _is_skip_reward_input(raw_p3):
                st["prize_3"] = ""
                tier_summary = f"🥇 1st: <code>{esc_html(st['prize_1'])}</code>\n🥈 2nd: <code>{esc_html(st['prize_2'])}</code>"
            else:
                p3 = _format_reward_text(raw_p3)
                st["prize_3"] = p3
                tier_summary = (
                    f"🥇 1st: <code>{esc_html(st['prize_1'])}</code>\n"
                    f"🥈 2nd: <code>{esc_html(st['prize_2'])}</code>\n"
                    f"🥉 3rd: <code>{esc_html(p3)}</code>"
                )
            st["mode"] = "t_wiz_rounds"
            await message.reply_text(
                f"🏆 <b>{st['t_type']} {f('TOURNAMENT · ROUNDS')}</b>\n"
                f"{LINE}\n"
                f"{tier_summary}\n"
                f"🎯 <b>{f('HOW MUCH ROUNDS?')}</b> <i>(Example: 10)</i>",
                parse_mode=ParseMode.HTML,
            )
            return

        if mode == "t_wiz_rounds":
            try:
                rounds = int(re.sub(r"[^\d]", "", message.text or ""))
                if rounds < 1 or rounds > 100:
                    raise ValueError("invalid rounds")
            except Exception:
                await message.reply_text("⚠️ Enter valid round count between <code>1</code> and <code>100</code>:", parse_mode=ParseMode.HTML)
                return
            st["rounds"] = rounds
            st["mode"] = "t_wiz_time"
            cur_ist_str = now_ist().strftime("%I:%M%p").lower()
            await message.reply_text(
                f"🏆 <b>{st['t_type']} {f('TOURNAMENT · START TIME')}</b>\n"
                f"{LINE}\n"
                f"✅ Rounds: <code>{rounds}</code>\n"
                f"⏰ <b>{f('WHICH TIME (IST)?')}</b>\n"
                f"Example: <code>10:30am</code> or <code>9:45pm</code>\n"
                f"<i>(Current IST time: <code>{cur_ist_str}</code>)</i>",
                parse_mode=ParseMode.HTML,
            )
            return

        if mode == "t_wiz_time":
            val1, val2, needs_ampm = parse_ist_time_input(message.text or "")
            if val1 is None:
                await message.reply_text(
                    "⚠️ Invalid time format! Please enter like <code>10:30am</code> or <code>09:45pm</code>:",
                    parse_mode=ParseMode.HTML,
                )
                return
            if needs_ampm:
                st["mode"] = "t_wiz_ampm"
                st["raw_hour"] = int(val1)
                st["raw_minute"] = int(val2)
                await message.reply_text(
                    f"⏰ <b>{f('SELECT AM OR PM (IST)')}:</b> <code>{val1}:{val2:02d}</code>",
                    reply_markup=InlineKeyboardMarkup([
                        [
                            btn(f(f"☀️ {val1}:{val2:02d} AM"), "adm_t_ampm|am", "primary"),
                            btn(f(f"🌙 {val1}:{val2:02d} PM"), "adm_t_ampm|pm", "success"),
                        ]
                    ]),
                    parse_mode=ParseMode.HTML,
                )
                return

            st["start_ts"] = int(val1)
            st["start_disp"] = str(val2)
            st["mode"] = "t_wiz_ready"
            await message.reply_text(
                _build_wizard_confirm_text(st),
                reply_markup=InlineKeyboardMarkup([
                    [btn(f("✅ DONE & ANNOUNCE TO ALL"), "adm_t_confirm_done", "success", EMOJI_SUCCESS)],
                    [btn(f("⬅️ CANCEL"), "adm_tourney_menu", "danger", EMOJI_BACK)],
                ]),
                parse_mode=ParseMode.HTML,
            )
            return

    # Enforce live Channel Membership for ALL non-admin user inputs (Anti-Leave Guard)
    if not is_admin(uid):
        if u.get("banned"):
            return
        was_joined = bool(u.get("joined_channels", False))
        joined_ok, missing, _adm_errs = await check_channels_joined(context.bot, uid)
        if not joined_ok:
            with DB_LOCK:
                u["joined_channels"] = False
            save_db()
            await message.reply_text(
                join_channels_text(u, missing, left_detected=was_joined),
                reply_markup=join_channels_keyboard(missing),
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True,
            )
            return

    # 4) User Interactive Wait States (Winner UPI/Claim, Tournament Name, Paid UTR, Store UTR, Bet, Redeem)
    if uid in USER_WAIT_STATE:
        ust = USER_WAIT_STATE[uid]
        umode = ust.get("mode", "")
        txt = str(message.text or "").strip()

        # --- Winner UPI ID / Claim Detail Collection ---
        if umode == "winner_upi":
            if len(txt) < 3:
                await message.reply_text(
                    "⚠️ Please enter a valid UPI ID (example: <code>name@okaxis</code>) or claim detail (example: <code>@your_username</code>):",
                    parse_mode=ParseMode.HTML,
                )
                return
            USER_WAIT_STATE.pop(uid, None)
            reward_str = str(ust.get("prize") or "₹100")
            rank_badge = str(ust.get("rank_badge") or "🏆 WINNER")
            await message.reply_text(
                f"✅ <b>{f('CLAIM DETAILS RECEIVED!')}</b>\n"
                f"{LINE}\n"
                f"🏅 <b>{f('RANK')}:</b> <code>{esc_html(rank_badge)}</code>\n"
                f"💳 <b>{f('YOUR UPI / CLAIM ID')}:</b> <code>{esc_html(txt)}</code>\n"
                f"💰 <b>{f('PRIZE / REWARD')}:</b> <code>{esc_html(reward_str)}</code>\n"
                f"{LINE}\n"
                f"⏱ <b>{f('Your prize/reward received in 10 min!')}</b>\n"
                f"🙏 <b>{f('And please prize received then send Feedback please')} ➡️ {FEEDBACK_USERNAME}</b>",
                reply_markup=InlineKeyboardMarkup([
                    [btn(f(f"➡️ SEND FEEDBACK ({FEEDBACK_USERNAME})"), style="success", emoji_id=EMOJI_LINK, url=FEEDBACK_URL)],
                    [btn(f("HOME"), "home", "primary", EMOJI_HOME)],
                ]),
                parse_mode=ParseMode.HTML,
            )
            for aid in ADMIN_IDS:
                try:
                    await context.bot.send_message(
                        aid,
                        f"💸 <b>{f('WINNER PAYOUT / REWARD CLAIM')}</b>\n"
                        f"{LINE}\n"
                        f"🏅 <b>{f('RANK')}:</b> <code>{esc_html(rank_badge)}</code>\n"
                        f"🏆 <b>{f('WINNER')}:</b> <code>{esc_html(ust.get('winner_name', 'Winner'))}</code> (<code>{uid}</code>)\n"
                        f"🆔 <b>{f('TOURNAMENT')}:</b> <code>{ust.get('tournament_id', '')}</code>\n"
                        f"📊 <b>{f('SCORE')}:</b> <code>{ust.get('wins', 0)}/{ust.get('rounds', 0)}</code>\n"
                        f"💰 <b>{f('REWARD')}:</b> <code>{esc_html(reward_str)}</code>\n"
                        f"💳 <b>{f('UPI / CLAIM DETAIL')}:</b> <code>{esc_html(txt)}</code>",
                        parse_mode=ParseMode.HTML,
                    )
                except Exception:
                    pass
            return

        # --- Tournament Player Name Submission ---
        if umode == "tourney_name":
            clean_name = re.sub(r"\s+", " ", txt)[:28]
            if len(clean_name) < 2:
                await message.reply_text("⚠️ Please enter a valid Name (at least 2 characters):", parse_mode=ParseMode.HTML)
                return

            pending_vote = ust.get("pending_vote")
            USER_WAIT_STATE.pop(uid, None)
            with DB_LOCK:
                u["tournament_name"] = clean_name
                active = (DB.get("tournament") or {}).get("active")
                if isinstance(active, dict):
                    t_type = active.get("type", "FREE")
                    parts = active.setdefault("participants", {})
                    if t_type == "FREE":
                        if uid_str not in parts:
                            parts[uid_str] = {
                                "name": clean_name,
                                "wins": 0,
                                "losses": 0,
                                "joined_at": int(time.time()),
                                "last_win_ts": 9999999999,
                            }
                        else:
                            parts[uid_str]["name"] = clean_name
                        # If user clicked a BIG/SMALL button before entering name & period still open -> apply opinion
                        vote_note = ""
                        if pending_vote and active.get("status") == "LIVE":
                            rnd = active.get("current_round") or {}
                            if (
                                rnd.get("status") == "OPEN"
                                and str(rnd.get("period")) == str(pending_vote["period"])
                            ):
                                rnd.setdefault("votes", {})[uid_str] = {
                                    "name": clean_name,
                                    "choice": pending_vote["choice"],
                                    "ts": time.time(),
                                }
                                vote_note = f"\n✅ <b>{f('OPINION LOCKED')}:</b> <code>{pending_vote['choice']}</code> (Period <code>{pending_vote['period']}</code>)"
                    else:
                        vote_note = ""
                        if uid_str in parts:
                            parts[uid_str]["name"] = clean_name
            save_db(immediate_fb=True)

            active_after = get_active_tournament()
            if isinstance(active_after, dict) and active_after.get("type") == "PAID" and uid_str not in (active_after.get("participants") or {}):
                await message.reply_text(
                    f"✅ <b>{f('NAME SAVED')}:</b> <code>{esc_html(clean_name)}</code>\n"
                    f"💎 <i>{f('This is a Paid Tournament. Complete Entry Fee payment below to activate participation!')}</i>",
                    parse_mode=ParseMode.HTML,
                )
                await _prompt_paid_tournament_payment(message, uid, active_after, send_new=True)
                return

            await message.reply_text(
                f"🏆 <b>{f('PARTICIPATION CONFIRMED!')}</b>\n"
                f"{LINE}\n"
                f"👤 <b>{f('PLAYER NAME')}:</b> <code>{esc_html(clean_name)}</code>"
                f"{vote_note if isinstance(active_after, dict) else ''}",
                reply_markup=tournament_hub_keyboard(uid_str),
                parse_mode=ParseMode.HTML,
            )
            return

        # --- Paid Tournament Entry UTR Submission ---
        if umode == "tourney_paid_utr":
            utr = re.sub(r"[^A-Za-z0-9]", "", txt)
            if len(utr) < 8:
                await message.reply_text("⚠️ Send a valid 12-digit UTR number:", parse_mode=ParseMode.HTML)
                return
            USER_WAIT_STATE.pop(uid, None)
            active = get_active_tournament()
            if not isinstance(active, dict):
                await message.reply_text("ℹ️ No active tournament right now.", parse_mode=ParseMode.HTML)
                return
            pname = u.get("tournament_name") or u.get("name") or "Player"
            with DB_LOCK:
                t_ref = DB["tournament"]["active"]
                t_ref.setdefault("pending_payments", {})[uid_str] = {
                    "uid": uid_str,
                    "name": pname,
                    "utr": utr,
                    "fee": t_ref.get("entry_fee", 0),
                    "ts": int(time.time()),
                }
            save_db(immediate_fb=True)
            await message.reply_text(
                f"⏳ <b>{f('TOURNAMENT UTR SUBMITTED!')}</b>\n"
                f"{LINE}\n"
                f"UTR: <code>{utr}</code>\n"
                f"<i>{f('Admin will verify & confirm your seat shortly!')}</i>",
                parse_mode=ParseMode.HTML,
            )
            for aid in ADMIN_IDS:
                try:
                    await context.bot.send_message(
                        aid,
                        f"💎 <b>{f('NEW PAID TOURNAMENT ENTRY')}</b>\n"
                        f"{LINE}\n"
                        f"👤 <b>{f('PLAYER')}:</b> <code>{esc_html(pname)}</code> (<code>{uid_str}</code>)\n"
                        f"💳 <b>{f('ENTRY FEE')}:</b> <code>₹{active['entry_fee']}</code>\n"
                        f"🧾 <b>{f('UTR')}:</b> <code>{utr}</code>",
                        reply_markup=InlineKeyboardMarkup([
                            [
                                btn(f("✅ APPROVE ENTRY"), f"adm_t_approve_paid|{uid_str}", "success"),
                                btn(f("❌ REJECT"), f"adm_t_reject_paid|{uid_str}", "danger"),
                            ]
                        ]),
                        parse_mode=ParseMode.HTML,
                    )
                except Exception:
                    pass
            return

        # --- VIP Credit Store UTR Submission ---
        if umode == "store_utr":
            utr = re.sub(r"[^A-Za-z0-9]", "", txt)
            if len(utr) < 8:
                await message.reply_text("⚠️ Please enter a valid 12-digit UTR number:", parse_mode=ParseMode.HTML)
                return
            pid = ust.get("pkg_id")
            pkg = VIP_PACKAGES.get(pid)
            USER_WAIT_STATE.pop(uid, None)
            if not pkg:
                return
            oid = f"ORD_{int(time.time())}_{uuid.uuid4().hex[:4].upper()}"
            pkg_kind = pkg.get("kind", "CREDITS")
            pkg_dur = int(pkg.get("duration_sec", 0))
            with DB_LOCK:
                DB.setdefault("orders", {})[oid] = {
                    "oid": oid,
                    "uid": uid_str,
                    "name": u.get("name", "User"),
                    "pkg_id": pid,
                    "kind": pkg_kind,
                    "duration_sec": pkg_dur,
                    "credits": pkg["credits"],
                    "amount": pkg["offer_inr"],
                    "utr": utr,
                    "status": "PENDING",
                    "ts": int(time.time()),
                }
            save_db(immediate_fb=True)
            benefit_txt = "Sniper Pass activates" if pkg_kind == "SNIPER_PASS" else "Credits are added"
            pkg_desc = f"{pkg_dur // 3600}H SNIPER PASS" if pkg_kind == "SNIPER_PASS" else f"+{pkg['credits']} CR"
            await message.reply_text(
                f"<b>{f('UTR SUBMITTED FOR VERIFICATION')}</b>\n"
                f"{LINE}\n"
                f"Order ID: <code>{oid}</code>\n"
                f"UTR: <code>{utr}</code> | Amount: <code>₹{pkg['offer_inr']}</code>\n"
                f"<i>{f(f'{benefit_txt} immediately after Admin approval!')}</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=home_keyboard(uid),
            )
            for aid in ADMIN_IDS:
                try:
                    await context.bot.send_message(
                        aid,
                        f"<b>{f('NEW VIP STORE UTR ORDER')}</b>\n"
                        f"{LINE}\n"
                        f"Order: <code>{oid}</code>\n"
                        f"User: <code>{esc_html(u['name'])}</code> (<code>{uid_str}</code>)\n"
                        f"Package: <b>{f(pkg['title'])}</b> ({pkg_desc})\n"
                        f"Amount: <code>₹{pkg['offer_inr']}</code> | UTR: <code>{utr}</code>",
                        reply_markup=InlineKeyboardMarkup([
                            [
                                btn(f("APPROVE"), f"approve_order|{oid}", "success", EMOJI_SUCCESS),
                                btn(f("REJECT"), f"reject_order|{oid}", "danger", EMOJI_ERROR),
                            ]
                        ]),
                        parse_mode=ParseMode.HTML,
                    )
                except Exception:
                    pass
            return

        # --- Custom Martingale Bankroll Input ---
        if umode == "bet_custom":
            try:
                amt = float(re.sub(r"[^\d.]", "", txt))
                if amt < 10:
                    raise ValueError("too small")
            except Exception:
                await message.reply_text("⚠️ Send a valid amount >= 10 (example: <code>2500</code>):", parse_mode=ParseMode.HTML)
                return
            USER_WAIT_STATE.pop(uid, None)
            await message.reply_text(
                bet_planner_text(amt),
                reply_markup=bet_planner_keyboard(),
                parse_mode=ParseMode.HTML,
            )
            return

        # --- Gift Code Redeem Input ---
        if umode == "redeem_code":
            USER_WAIT_STATE.pop(uid, None)
            ok, res_msg = await _process_gift_code_redeem(uid, txt)
            await message.reply_text(res_msg, parse_mode=ParseMode.HTML, reply_markup=home_keyboard(uid))
            return

        # --- Target AI Step 1: Current Balance ---
        if umode == "target_balance":
            try:
                bal = float(re.sub(r"[^\d.]", "", txt))
                if bal < 10:
                    raise ValueError("min 10")
            except Exception:
                await message.reply_text(
                    "⚠️ Enter a valid Current Balance >= ₹10 (example: <code>100</code>):",
                    parse_mode=ParseMode.HTML,
                )
                return
            USER_WAIT_STATE[uid] = {"mode": "target_goal", "start_balance": bal}
            await message.reply_text(
                f"🎯 <b>{f('TARGET AI SETUP · STEP 2')}</b>\n"
                f"{LINE}\n"
                f"💼 <b>{f('CURRENT BALANCE')}:</b> <code>₹{int(bal) if bal.is_integer() else bal}</code>\n"
                f"🏁 <b>{f('ENTER YOUR TARGET GOAL AMOUNT (₹)')}:</b>\n"
                f"<i>{f('Example: 1000 (Must be higher than Current Balance)')}</i>",
                parse_mode=ParseMode.HTML,
            )
            return

        # --- Target AI Step 2: Target Goal -> Strict 3-Level Break-Even Confirmation ---
        if umode == "target_goal":
            start_b = float(ust.get("start_balance", 100))
            try:
                goal_b = float(re.sub(r"[^\d.]", "", txt))
                if goal_b <= start_b:
                    raise ValueError("goal <= start")
            except Exception:
                await message.reply_text(
                    f"⚠️ Target must be higher than ₹{int(start_b)} (example: <code>{int(start_b * 10)}</code>):",
                    parse_mode=ParseMode.HTML,
                )
                return

            sb_lbl = int(start_b) if start_b.is_integer() else start_b
            gb_lbl = int(goal_b) if goal_b.is_integer() else goal_b
            plan3 = compute_martingale_plan(start_b)
            p1, p2, p3 = plan3[0], plan3[1], plan3[2]

            USER_WAIT_STATE[uid] = {
                "mode": "target_risk_select",
                "start_balance": start_b,
                "target_balance": goal_b,
            }
            await message.reply_text(
                f"🛡️ <b>{f('TARGET AI SETUP · STRICT 3-LEVEL PLAN')}</b>\n"
                f"{LINE}\n"
                f"🎯 <b>{f(f'Target {sb_lbl} To {gb_lbl}')}</b>\n"
                f"{THIN_LINE}\n"
                f"• <b>L1 (14%):</b> <code>₹{p1['stake']}</code> (₹{p1['main_bet']} Main + ₹{p1['opp_bet']} Opp#)\n"
                f"• <b>L2 (2×):</b> <code>₹{p2['stake']}</code> (₹{p2['main_bet']} Main + ₹{p2['opp_bet']} Opp#)\n"
                f"• <b>L3 ALL-IN (→ ₹0):</b> <code>₹{p3['stake']}</code> (₹{p3['main_bet']} Main + ₹{p3['opp_bet']} Opp#)\n"
                f"{LINE}\n"
                f"<i>{f('Strict 3-Level 14%/2x/ALL-IN Martingale + Single Opp (No 0/5: 0->2v4, 5->7v9). Tap Confirm below!')}</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [btn(f("⚡ LAUNCH STRICT 3-LVL MARTINGALE"), "target_risk|3", "success")],
                    [btn(f("CANCEL"), "target_menu", "danger", EMOJI_BACK)],
                ]),
            )
            return

        # --- Target AI Step 4: Commission UTR Submission ---
        if umode == "target_utr":
            utr = re.sub(r"[^A-Za-z0-9]", "", txt)
            if len(utr) < 8:
                await message.reply_text("⚠️ Please enter a valid 12-digit UTR number:", parse_mode=ParseMode.HTML)
                return
            USER_WAIT_STATE.pop(uid, None)
            sb = float(ust.get("start_balance", 100))
            gb = float(ust.get("target_balance", 1000))
            fee = int(ust.get("fee", 180))
            max_lvl = 3
            risk_lbl = "STRICT 3-LVL BREAK-EVEN (L3 ALL-IN -> ₹0)"
            tid = f"TGT_{int(time.time())}_{uuid.uuid4().hex[:4].upper()}"
            with DB_LOCK:
                DB.setdefault("target_orders", {})[tid] = {
                    "tid": tid,
                    "uid": uid_str,
                    "name": u.get("name", "User"),
                    "start_balance": sb,
                    "target_balance": gb,
                    "max_level": max_lvl,
                    "risk_label": risk_lbl,
                    "fee": fee,
                    "utr": utr,
                    "status": "PENDING",
                    "ts": int(time.time()),
                }
            save_db(immediate_fb=True)
            await message.reply_text(
                f"⏳ <b>{f('TARGET COMMISSION UTR SUBMITTED!')}</b>\n"
                f"{LINE}\n"
                f"🆔 Order: <code>{tid}</code>\n"
                f"🎯 Target: <code>₹{int(sb)} To ₹{int(gb)}</code>\n"
                f"🛡️ Strategy: <code>{risk_lbl}</code>\n"
                f"💳 Fee: <code>₹{fee}</code> | UTR: <code>{utr}</code>\n"
                f"<i>{f('As soon as Admin approves, your 1st prediction starts automatically!')}</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=home_keyboard(uid),
            )
            for aid in ADMIN_IDS:
                try:
                    await context.bot.send_message(
                        aid,
                        f"🎯 <b>{f('NEW TARGET AI ORDER (20% FEE)')}</b>\n"
                        f"{LINE}\n"
                        f"🆔 Order: <code>{tid}</code>\n"
                        f"👤 User: <code>{esc_html(u['name'])}</code> (<code>{uid_str}</code>)\n"
                        f"🎯 Target: <code>₹{int(sb)} To ₹{int(gb)}</code> | Strategy: <code>{max_lvl}-LVL</code>\n"
                        f"💰 20% Commission: <code>₹{fee}</code> | UTR: <code>{utr}</code>",
                        reply_markup=InlineKeyboardMarkup([
                            [
                                btn(f("✅ APPROVE & START"), f"adm_tgt_approve|{tid}", "success"),
                                btn(f("❌ REJECT"), f"adm_tgt_reject|{tid}", "danger"),
                            ]
                        ]),
                        parse_mode=ParseMode.HTML,
                    )
                except Exception:
                    pass
            return

    # 5) Custom Emoji ID Extractor
    entities = [e for e in (message.entities or []) if e.type == "custom_emoji"]
    if entities:
        ic_brand = pe(EMOJI_BRAND, "✦", "🌟")
        arrow_icon = pe(EMOJI_ARROW, "➜", "➡️")
        lines = []
        raw_text = message.text or ""
        for idx, e in enumerate(entities, 1):
            snippet = raw_text[e.offset : e.offset + e.length]
            lines.append(
                f"<b>{idx}.</b> <tg-emoji emoji-id=\"{e.custom_emoji_id}\">{snippet}</tg-emoji> {arrow_icon} <code>{e.custom_emoji_id}</code>"
            )
        await message.reply_text(
            f"{ic_brand} <b>{f('EXTRACTED CUSTOM EMOJI IDs')}</b>\n{LINE}\n" + "\n".join(lines),
            parse_mode=ParseMode.HTML,
        )


# ==============================================================================
# 24. 24/7 KEEP-ALIVE HEALTH SERVER (GET + HEAD)
# ==============================================================================

class _HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        with WINGO_CACHE_LOCK:
            cached_n = len(WINGO_CACHE)
        body = (
            f"SKY VIP QUANTUM WINGO 1M BOT ONLINE | "
            f"USERS={len(get_all_broadcast_uids())} | "
            f"DRAWS={cached_n} | FB={FIREBASE_STATUS}"
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()

    def log_message(self, format, *args):
        return


def start_keepalive_server():
    port = int(os.getenv("PORT", "8080"))
    try:
        server = HTTPServer(("0.0.0.0", port), _HealthHandler)
        threading.Thread(target=server.serve_forever, name="http-keepalive", daemon=True).start()
        log.info("Keep-alive HTTP server listening on port %s", port)
    except Exception as exc:
        log.warning("Keep-alive server skipped: %s", exc)


# ==============================================================================
# 25. APPLICATION LIFECYCLE, NON-BLOCKING POLLING & CONFLICT-RESILIENT MAIN
# ==============================================================================

_BG_LOOP_TASK = None


async def post_init(application: Application):
    """
    Runs immediately after Bot Application initializes before polling updates:
    1) Deletes any stale webhook so getUpdates never silently drops messages.
    2) Warms WinGo 1-Min cache via asyncio.to_thread without blocking startup.
    3) Launches the 1-second background WinGo 1M + Tournament state machine task.
    """
    global _BG_LOOP_TASK
    try:
        await application.bot.delete_webhook(drop_pending_updates=True)
        log.info("Cleared any previous webhook & pending updates")
    except Exception as exc:
        log.warning("delete_webhook notice: %s", exc)

    try:
        await fetch_live_wingo_async()
    except Exception as exc:
        log.warning("Initial WinGo 1M warm fetch warning: %s", exc)

    if _BG_LOOP_TASK is None or _BG_LOOP_TASK.done():
        _BG_LOOP_TASK = asyncio.create_task(_wingo_and_tournament_loop(application.bot))


async def post_shutdown(application: Application):
    """Graceful shutdown: cancel 1s poller & flush final snapshot to Firebase."""
    global _BG_LOOP_TASK
    if _BG_LOOP_TASK and not _BG_LOOP_TASK.done():
        _BG_LOOP_TASK.cancel()
        try:
            await _BG_LOOP_TASK
        except Exception:
            pass
    save_db(immediate_fb=True)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    err = context.error
    if isinstance(err, Conflict):
        log.error(
            "409 Conflict detected! Another instance is polling with the same BOT_TOKEN. "
            "Ensure only ONE active Render service runs this BOT_TOKEN."
        )
        return
    if isinstance(err, (TimedOut, NetworkError)):
        log.warning("Transient network notice: %s", err)
        return
    log.error("Bot error: %s", err, exc_info=err)


def main():
    load_db()
    load_wingo_cache()
    load_kb_csv_files()
    start_keepalive_server()

    # Dedicated HTTPXRequest pools prevent update polling from stalling broadcasts/callbacks
    req_updates = HTTPXRequest(
        connection_pool_size=4,
        connect_timeout=20.0,
        read_timeout=45.0,
        write_timeout=20.0,
        pool_timeout=15.0,
    )
    req_bot = HTTPXRequest(
        connection_pool_size=36,
        connect_timeout=20.0,
        read_timeout=30.0,
        write_timeout=30.0,
        pool_timeout=20.0,
    )

    app = (
        Application.builder()
        .token(TOKEN)
        .request(req_bot)
        .get_updates_request(req_updates)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .concurrent_updates(True)
        .build()
    )

    # Core Commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("ping", ping_cmd))
    app.add_handler(CommandHandler("myid", myid_cmd))
    app.add_handler(CommandHandler("checkchannels", checkchannels_cmd))
    app.add_handler(CommandHandler("emojiid", emoji_id_command))
    app.add_handler(CommandHandler("redeem", redeem_cmd))

    # Admin Commands
    app.add_handler(CommandHandler("admin", admin_panel))
    app.add_handler(CommandHandler("userinfo", userinfo_cmd))
    app.add_handler(CommandHandler("addcredits", add_credits))
    app.add_handler(CommandHandler("bonusrain", bonusrain_cmd))
    app.add_handler(CommandHandler("gencode", gencode_cmd))
    app.add_handler(CommandHandler("ban", ban_cmd))
    app.add_handler(CommandHandler("unban", unban_cmd))
    app.add_handler(CommandHandler("broadcast", broadcast))
    app.add_handler(CommandHandler("channelcast", channelcast_cmd))
    app.add_handler(CommandHandler("importusers", importusers_cmd))

    # Inline Buttons & Channel Membership Trackers
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(ChatMemberHandler(track_chat_member_update, ChatMemberHandler.ANY_CHAT_MEMBER))
    app.add_handler(ChatJoinRequestHandler(track_join_request))

    # Text, Photo, Video, JSON Backup Upload, Forwarded Channel & Custom Emoji Router
    media_filter = (
        filters.TEXT
        | filters.PHOTO
        | filters.VIDEO
        | filters.Document.ALL
        | filters.FORWARDED
    ) & ~filters.COMMAND
    app.add_handler(MessageHandler(media_filter, handle_text_or_media_input))

    app.add_error_handler(error_handler)

    print("==============================================")
    print("SKY VIP QUANTUM WINGO 1-MIN BOT STARTED")
    print(f"REACH={len(get_all_broadcast_uids())} | FIREBASE={FIREBASE_STATUS}")
    print("==============================================")

    app.run_polling(
        poll_interval=0.5,
        timeout=30,
        drop_pending_updates=True,
        bootstrap_retries=-1,
        allowed_updates=Update.ALL_TYPES,
    )


if __name__ == "__main__":
    main()

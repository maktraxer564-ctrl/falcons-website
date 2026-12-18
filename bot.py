import io
import base64
import os
import json
import re
import asyncio
import logging
import shutil
import sqlite3
import time
import datetime
import unicodedata
from pathlib import Path
from html import unescape

import aiohttp
from aiohttp import web as aiohttp_web
import discord
from discord.ext import commands, tasks
from discord import app_commands
from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(ENV_PATH, override=True)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
log = logging.getLogger("paradox")

TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
BOT_ACTIVITY = os.getenv("BOT_ACTIVITY", "PARADOX.").strip() or "PARADOX."
GUILD_ID = int(os.getenv("GUILD_ID", "0") or 0)
CLAN_ROLE_ID = int(os.getenv("CLAN_ROLE_ID", "0") or 0)
OWNER_ID = int(os.getenv("OWNER_ID", "0") or 0)
LEGACY_TICKET_STAFF_ROLE_ID = 1507860009630040245
_ticket_role_env = os.getenv("TICKET_STAFF_ROLE_ID", "").strip()
TICKET_STAFF_ROLE_ID = int(_ticket_role_env) if _ticket_role_env.isdigit() else LEGACY_TICKET_STAFF_ROLE_ID
_dep_env = os.getenv("DEP_LEADER_ROLE_ID", "").strip()
DEP_LEADER_ROLE_ID = int(_dep_env) if _dep_env.isdigit() else 0
_log_env = os.getenv("STAFF_LOG_CHANNEL_ID", "").strip()
STAFF_LOG_CHANNEL_ID = int(_log_env) if _log_env.isdigit() else 0
VOICE_CATEGORY_NAME = os.getenv("VOICE_CATEGORY_NAME", "").strip()
CATEGORY_NAME = os.getenv("STATS_CATEGORY_NAME", "▪・ꜱᴇʀᴠᴇʀ ꜱᴛᴀᴛꜱ").strip()
TICKET_CATEGORY_NAME = os.getenv("TICKET_CATEGORY_NAME", "PRDX TICKETS").strip()
LEGACY_TICKET_CATEGORY_NAME = "FLCN TICKETS"
TICKET_TOPIC_TAGS = ("PRDX_TICKET", "FLCN_TICKET")
UPDATE_SECONDS = max(60, int(os.getenv("UPDATE_SECONDS", "60") or 60))
VOICE_UPDATE_SECONDS = max(60, int(os.getenv("VOICE_UPDATE_SECONDS", "420") or 420))
CHUNK_TIMEOUT_SECONDS = max(5, int(os.getenv("CHUNK_TIMEOUT_SECONDS", "90") or 90))
_stats_env = os.getenv("STATS_GUILD_IDS", "").strip()
STATS_GUILD_IDS = {int(x) for x in _stats_env.split(",") if x.strip().isdigit()}
WEBSITE_URL = os.getenv("WEBSITE_URL", "https://falcons-panel.onrender.com").strip().rstrip("/")
API_SECRET_KEY = os.getenv("API_SECRET_KEY", "").strip()
API_SECRET_HEADER = "X-Paradox-Secret"
LEGACY_API_SECRET_HEADER = "X-Falcons-Secret"

def api_auth_headers():
    """Send the new header and the legacy one so updated/old services interoperate."""
    return {API_SECRET_HEADER: API_SECRET_KEY, LEGACY_API_SECRET_HEADER: API_SECRET_KEY}

def api_secret_matches(request):
    provided = (request.headers.get(API_SECRET_HEADER)
                or request.headers.get(LEGACY_API_SECRET_HEADER) or "")
    return provided == API_SECRET_KEY
BOT_HTTP_PORT = int(os.getenv("BOT_HTTP_PORT", os.getenv("SERVER_PORT", "8080")) or 8080)
BOT_HTTP_HOST = os.getenv("BOT_HTTP_HOST", "0.0.0.0").strip()
NEWCOMER_ROLE_ID = int(os.getenv("NEWCOMER_ROLE_ID", "0") or 0)
MAIN_ROLE_ID = int(os.getenv("MAIN_ROLE_ID", "0") or 0)
REWARD_ROLE_10 = int(os.getenv("REWARD_ROLE_10", "0") or 0)
WIPE_IMAGE_URL = os.getenv("WIPE_IMAGE_URL", f"{WEBSITE_URL}/wipe.png?v=3").strip() or None
REWARD_ROLE_25 = int(os.getenv("REWARD_ROLE_25", "0") or 0)
REWARD_ROLE_50 = int(os.getenv("REWARD_ROLE_50", "0") or 0)
REWARD_ROLE_100 = int(os.getenv("REWARD_ROLE_100", "0") or 0)
INVITE_REWARDS = ((10, REWARD_ROLE_10), (25, REWARD_ROLE_25), (50, REWARD_ROLE_50), (100, REWARD_ROLE_100))
INVITE_FAKE_SECONDS = 600
TEAM_GUILD_ID = 1560405533360525392
TEAM_MAIN_ROLE_ID = 1560405533372977242
PLAYERS_CHANNEL_ID = int(os.getenv("PLAYERS_CHANNEL_ID", "1567733336925937795") or 1567733336925937795)
PLAYERS_ROSTER_MESSAGE_KEY = "players_roster_message_id"

TRANSCRIPT_CHANNEL_ID = int(os.getenv("TRANSCRIPT_CHANNEL_ID", "0") or 0)
MEETING_CHANNEL_ID = int(os.getenv("MEETING_CHANNEL_ID", "1560429785119723590") or 1560429785119723590)
TICKET_REMINDER_MINUTES = int(os.getenv("TICKET_REMINDER_MINUTES", "30") or 30)
RUST_MIN_HOURS = int(os.getenv("RUST_MIN_HOURS", "3000") or 3000)
STEAM_API_KEY = os.getenv("STEAM_API_KEY", "").strip()
STEAM_CACHE_TTL = 180
PLAYER_COOLDOWN_SECONDS = 5
WARN_TIMEOUT_COUNT = int(os.getenv("WARN_TIMEOUT_COUNT", "3") or 3)
WARN_TIMEOUT_MINUTES = int(os.getenv("WARN_TIMEOUT_MINUTES", "60") or 60)
WARN_KICK_COUNT = int(os.getenv("WARN_KICK_COUNT", "5") or 5)
WELCOME_CHANNEL_ID = int(os.getenv("WELCOME_CHANNEL_ID", "0") or 0)
WELCOME_TEXT = os.getenv("WELCOME_TEXT", "Добро пожаловать на сервер PARADOX, {mention}!").strip()
GOODBYE_CHANNEL_ID = int(os.getenv("GOODBYE_CHANNEL_ID", "0") or 0)
GOODBYE_ENABLED = os.getenv("GOODBYE_ENABLED", "1").strip().lower() not in ("0", "false", "no", "off")
GOODBYE_TEXT = os.getenv("GOODBYE_TEXT", "{name} покинул сервер PARADOX.").strip()
SELF_ROLES = os.getenv("SELF_ROLES", "").strip()
AUTO_ANNOUNCE = os.getenv("AUTO_ANNOUNCE", "").strip()

SPAM_WINDOW_SECONDS = 3.0
SPAM_MESSAGE_LIMIT = 5
SPAM_TIMEOUT_MINUTES = 10

DB_PATH = str(Path(__file__).resolve().parent / "paradox.db")
LEGACY_DB_PATH = str(Path(__file__).resolve().parent / "falcons.db")
if not Path(DB_PATH).exists() and Path(LEGACY_DB_PATH).exists():
    try:
        shutil.copy2(LEGACY_DB_PATH, DB_PATH)
        log.info("DB migration: falcons.db -> paradox.db (copy, original kept)")
    except Exception:
        log.exception("DB migration failed: falcons.db -> paradox.db")

if "TICKET_STAFF_ROLE_ID" not in os.environ:
    log.warning("TICKET_STAFF_ROLE_ID не в .env, используется fallback %s", LEGACY_TICKET_STAFF_ROLE_ID)

NAMES = {"members": "👥・ᴍᴇᴍʙᴇʀs", "online": "🟢・ᴏɴʟɪɴᴇ", "clan": "🛡️・ᴄʟᴀɴ"}

CATEGORY_QUESTIONS = {
    "clan": [
        "О себе - Онлайн , Имя , Часы",
        "Steam — ссылка (через запятую)",
        "Есть клан опыт? - В каких кланах был",
        "Характеристики ПК - CPU , GPU , RAM",
    ],
    "partner": ["Реклама с @everyone или без?", "Твой текст для рекламы", "На какой срок размещается реклама?"],
    "question": ["Тема вопроса", "Подробности вопроса"],
    "report": ["Ник и ID игрока, на которого жалуешься", "Что произошло? Укажи дату и подробности", "Ссылка или описание доказательств"],
    "other": ["Тема обращения", "Подробно опиши, чем мы можем помочь"],
}
CATEGORY_LABELS = {"clan": "Набор в клан", "partner": "Партнёрство", "question": "Вопрос по клану", "report": "Жалоба на игрока", "other": "Другое обращение"}

CLAN_APPLY_ROLES = (
    "Коллер", "Тикет стафф", "Комбатёр", "Фермер", "Электрик",
    "Пилот", "Крафтер", "Билдер", "Сап. Билдер", "Сап. Пилот",
)

def _db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with _db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS tickets (
            channel_id TEXT PRIMARY KEY,
            guild_id TEXT NOT NULL,
            number INTEGER NOT NULL,
            category TEXT NOT NULL,
            owner_id TEXT NOT NULL,
            owner_name TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'open',
            decided_by INTEGER,
            decided_at INTEGER,
            decision TEXT,
            reason TEXT,
            claimed_by TEXT,
            reminded INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_tickets_owner ON tickets(guild_id, owner_id);
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts INTEGER NOT NULL,
            guild_id TEXT,
            action TEXT NOT NULL,
            actor_id TEXT,
            actor_name TEXT,
            target_id TEXT,
            target_name TEXT,
            details TEXT
        );
        CREATE TABLE IF NOT EXISTS counters (
            guild_id INTEGER PRIMARY KEY,
            ticket_number INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS ticket_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            position INTEGER NOT NULL,
            text TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS joins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            ts INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_joins_ts ON joins(guild_id, ts);
        CREATE TABLE IF NOT EXISTS punishments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            user_name TEXT NOT NULL,
            mod_id TEXT,
            mod_name TEXT,
            action TEXT NOT NULL,
            reason TEXT,
            duration INTEGER,
            ts INTEGER NOT NULL,
            expires_at INTEGER
        );
        CREATE TABLE IF NOT EXISTS invites_cache (
            guild_id TEXT NOT NULL,
            code TEXT NOT NULL,
            uses INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (guild_id, code)
        );
        CREATE TABLE IF NOT EXISTS invites (
            guild_id TEXT NOT NULL,
            inviter_id TEXT NOT NULL,
            invited_id TEXT NOT NULL,
            code TEXT NOT NULL,
            joined_at INTEGER NOT NULL,
            left_at INTEGER
        );
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS member_profiles (
            user_id TEXT PRIMARY KEY,
            steam_nick TEXT NOT NULL DEFAULT '',
            real_name TEXT NOT NULL DEFAULT '',
            updated_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS nick_state (
            guild_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            steam TEXT NOT NULL DEFAULT '',
            updated_at INTEGER NOT NULL,
            PRIMARY KEY (guild_id, user_id)
        );
        CREATE TABLE IF NOT EXISTS guild_config (
            guild_id TEXT NOT NULL,
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            PRIMARY KEY (guild_id, key)
        );
        CREATE TABLE IF NOT EXISTS wipe_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id TEXT NOT NULL,
            channel_id TEXT NOT NULL,
            message_id TEXT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            wipe_at INTEGER NOT NULL,
            server_name TEXT NOT NULL DEFAULT '',
            ask_for_reason INTEGER NOT NULL DEFAULT 0,
            created_by TEXT,
            created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS wipe_responses (
            event_id INTEGER NOT NULL,
            user_id TEXT NOT NULL,
            status TEXT NOT NULL,
            reason TEXT NOT NULL DEFAULT '',
            PRIMARY KEY (event_id, user_id)
        );
        CREATE TABLE IF NOT EXISTS wipe_dm_failures (
            event_id INTEGER NOT NULL,
            user_id TEXT NOT NULL,
            reason TEXT NOT NULL DEFAULT '',
            created_at INTEGER NOT NULL,
            PRIMARY KEY (event_id, user_id)
        );
        CREATE TABLE IF NOT EXISTS steam_players (
            steam_id TEXT PRIMARY KEY,
            persona_name TEXT NOT NULL DEFAULT '',
            avatar_url TEXT NOT NULL DEFAULT '',
            first_seen INTEGER NOT NULL,
            updated_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS steam_name_history (
            steam_id TEXT NOT NULL,
            name TEXT NOT NULL,
            first_seen INTEGER NOT NULL,
            last_seen INTEGER NOT NULL,
            PRIMARY KEY (steam_id, name)
        );
        CREATE INDEX IF NOT EXISTS idx_invites_invited ON invites(guild_id, invited_id);
        """)
        ticket_cols = {row[1] for row in conn.execute("PRAGMA table_info(tickets)").fetchall()}
        if "claimed_by" not in ticket_cols:
            conn.execute("ALTER TABLE tickets ADD COLUMN claimed_by TEXT")
        if "reminded" not in ticket_cols:
            conn.execute("ALTER TABLE tickets ADD COLUMN reminded INTEGER NOT NULL DEFAULT 0")
        wipe_cols = {row[1] for row in conn.execute("PRAGMA table_info(wipe_events)").fetchall()}
        if "image_url" not in wipe_cols:
            conn.execute("ALTER TABLE wipe_events ADD COLUMN image_url TEXT")
        if "mention_mode" not in wipe_cols:
            conn.execute("ALTER TABLE wipe_events ADD COLUMN mention_mode TEXT")
        if "reminder_at" not in wipe_cols:
            conn.execute("ALTER TABLE wipe_events ADD COLUMN reminder_at INTEGER")
        if "reminder_sent" not in wipe_cols:
            conn.execute("ALTER TABLE wipe_events ADD COLUMN reminder_sent INTEGER NOT NULL DEFAULT 0")
        profile_cols = {row[1] for row in conn.execute("PRAGMA table_info(member_profiles)").fetchall()}
        if "steam_id" not in profile_cols:
            conn.execute("ALTER TABLE member_profiles ADD COLUMN steam_id TEXT NOT NULL DEFAULT ''")

def next_ticket_number(guild_id):
    with _db() as conn:
        row = conn.execute("SELECT ticket_number FROM counters WHERE guild_id=?", (guild_id,)).fetchone()
        current = row["ticket_number"] if row else 0
        new = current + 1
        if row:
            conn.execute("UPDATE counters SET ticket_number=? WHERE guild_id=?", (new, guild_id))
        else:
            conn.execute("INSERT INTO counters(guild_id, ticket_number) VALUES(?,?)", (guild_id, new))
        return new

def log_action(guild_id, action, actor=None, target=None, details=""):
    with _db() as conn:
        conn.execute(
            "INSERT INTO logs(ts, guild_id, action, actor_id, actor_name, target_id, target_name, details) VALUES(?,?,?,?,?,?,?,?)",
            (int(time.time()), str(guild_id), action,
             str(actor.id) if actor else None, str(actor) if actor else None,
             str(target.id) if target else None, str(target) if target else None, details))

def record_ticket_open(guild_id, number, category, owner, channel_id):
    with _db() as conn:
        conn.execute(
            "INSERT INTO tickets(channel_id, guild_id, number, category, owner_id, owner_name, created_at, updated_at, status) VALUES(?,?,?,?,?,?,?,?, 'open')",
            (str(channel_id), str(guild_id), number, category, str(owner.id), str(owner), int(time.time()), int(time.time())))

def record_ticket_decision(channel_id, decision, actor, reason=None):
    with _db() as conn:
        conn.execute(
            "UPDATE tickets SET status='closed', decided_by=?, decided_at=?, decision=?, reason=? WHERE channel_id=?",
            (actor.id if actor else None, int(time.time()), decision, reason, str(channel_id)))

def get_ticket_by_channel(channel_id):
    with _db() as conn:
        row = conn.execute("SELECT * FROM tickets WHERE channel_id=?", (str(channel_id),)).fetchone()
        return dict(row) if row else None

def claim_ticket(channel_id, actor):
    with _db() as conn:
        conn.execute("UPDATE tickets SET claimed_by=? WHERE channel_id=?",
                     (str(actor.id), str(channel_id)))

def get_stale_tickets(guild_id, older_than_seconds):
    cutoff = int(time.time()) - int(older_than_seconds)
    with _db() as conn:
        rows = conn.execute(
            "SELECT channel_id, number, category, owner_id, owner_name, created_at, claimed_by FROM tickets"
            " WHERE guild_id=? AND status='open' AND reminded=0 AND created_at<=?",
            (str(guild_id), cutoff)).fetchall()
    return [dict(r) for r in rows]

def mark_reminded(channel_id):
    with _db() as conn:
        conn.execute("UPDATE tickets SET reminded=1 WHERE channel_id=?", (str(channel_id),))

def count_warns(guild_id, user_id):
    with _db() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS c FROM punishments WHERE guild_id=? AND user_id=? AND action='warn'",
            (str(guild_id), str(user_id))).fetchone()
    return row["c"] if row else 0

def get_setting(key, default=None):
    with _db() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key=?", (str(key),)).fetchone()
    return row["value"] if row else default

def set_setting(key, value):
    with _db() as conn:
        conn.execute(
            "INSERT INTO settings(key, value) VALUES(?,?)"
            " ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (str(key), str(value)))

def setting_bool(key, default):
    raw = get_setting(key)
    if raw is None:
        return default
    return raw == "1"

def save_member_profile(user_id, steam_nick, real_name, steam_id=None):
    with _db() as conn:
        conn.execute(
            "INSERT INTO member_profiles(user_id, steam_nick, real_name, steam_id, updated_at) VALUES(?,?,?,?,?)"
            " ON CONFLICT(user_id) DO UPDATE SET steam_nick=excluded.steam_nick,"
            " real_name=excluded.real_name,"
            " steam_id=CASE WHEN excluded.steam_id<>'' THEN excluded.steam_id ELSE member_profiles.steam_id END,"
            " updated_at=excluded.updated_at",
            (str(user_id), str(steam_nick or ""), str(real_name or ""), str(steam_id or ""), int(time.time())))

def get_member_profile(user_id):
    with _db() as conn:
        row = conn.execute("SELECT * FROM member_profiles WHERE user_id=?", (str(user_id),)).fetchone()
    return dict(row) if row else None

def get_nick_steam(guild_id, user_id):
    with _db() as conn:
        row = conn.execute("SELECT steam FROM nick_state WHERE guild_id=? AND user_id=?",
                           (str(guild_id), str(user_id))).fetchone()
    return clean_nick_part(row["steam"]) if row else ""

def save_nick_steam(guild_id, user_id, steam):
    with _db() as conn:
        conn.execute(
            "INSERT INTO nick_state(guild_id, user_id, steam, updated_at) VALUES(?,?,?,?)"
            " ON CONFLICT(guild_id, user_id) DO UPDATE SET steam=excluded.steam,"
            " updated_at=excluded.updated_at",
            (str(guild_id), str(user_id), clean_nick_part(steam), int(time.time())))

def get_guild_config(guild_id, key):
    with _db() as conn:
        row = conn.execute("SELECT value FROM guild_config WHERE guild_id=? AND key=?",
                           (str(guild_id), str(key))).fetchone()
    return row["value"] if row else None

def set_guild_config(guild_id, key, value):
    with _db() as conn:
        if value:
            conn.execute(
                "INSERT INTO guild_config(guild_id, key, value) VALUES(?,?,?)"
                " ON CONFLICT(guild_id, key) DO UPDATE SET value=excluded.value",
                (str(guild_id), str(key), str(value)))
        else:
            conn.execute("DELETE FROM guild_config WHERE guild_id=? AND key=?",
                         (str(guild_id), str(key)))

def _config_id(guild, key, env_value):
    value = get_guild_config(guild.id, key)
    if value is not None and value.isdigit():
        return int(value)
    if not GUILD_ID or guild.id == GUILD_ID:
        return env_value
    return 0

def _config_mention(guild, key, env_value, getter):
    value = _config_id(guild, key, env_value)
    obj = getter(value) if value else None
    return obj.mention if obj is not None else None

def _current_guild_config(guild):
    staff = get_staff_role(guild)
    clan_id = _config_id(guild, "clan_role", CLAN_ROLE_ID)
    clan = guild.get_role(clan_id) if clan_id else None
    if clan is None:
        clan = discord.utils.find(lambda r: r.name.casefold() == "clan", guild.roles)
    return {
        "staff_role": staff.mention if staff is not None else None,
        "clan_role": clan.mention if clan is not None else None,
        "welcome_channel": _config_mention(guild, "welcome_channel", WELCOME_CHANNEL_ID, guild.get_channel),
        "goodbye_channel": _config_mention(guild, "goodbye_channel", GOODBYE_CHANNEL_ID, guild.get_channel),
        "transcript_channel": _config_mention(guild, "transcript_channel", TRANSCRIPT_CHANNEL_ID, guild.get_channel),
        "log_channel": _config_mention(guild, "log_channel", STAFF_LOG_CHANNEL_ID, guild.get_channel),
        "meeting_channel": _config_mention(guild, "meeting_channel", MEETING_CHANNEL_ID, guild.get_channel),
        "newcomer_role": _config_mention(guild, "newcomer_role", NEWCOMER_ROLE_ID, guild.get_role),
        "main_role": _config_mention(guild, "main_role", MAIN_ROLE_ID, guild.get_role),
    }

def get_previous_tickets(guild_id, owner_id, limit=5):
    with _db() as conn:
        rows = conn.execute(
            "SELECT number, category, created_at, status, decision, reason FROM tickets WHERE guild_id=? AND owner_id=? ORDER BY created_at DESC LIMIT ?",
            (str(guild_id), str(owner_id), limit)).fetchall()
        return [dict(r) for r in rows]

def load_questions(category):
    with _db() as conn:
        rows = conn.execute("SELECT text FROM ticket_questions WHERE category=? ORDER BY position ASC", (category,)).fetchall()
    if rows:
        return [r["text"] for r in rows]
    return CATEGORY_QUESTIONS.get(category, CATEGORY_QUESTIONS["other"]).copy()

def save_questions(category, questions):
    with _db() as conn:
        conn.execute("DELETE FROM ticket_questions WHERE category=?", (category,))
        for i, q in enumerate(questions):
            conn.execute("INSERT INTO ticket_questions(category, position, text) VALUES(?,?,?)", (category, i, q))

def get_joins_last_7_days(guild_id):
    """Сколько человек зашло на сервер в каждый из последних 7 дней.
    Возвращает [6-дней-назад, ..., сегодня]."""
    now = datetime.datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    result = []
    with _db() as conn:
        for day_offset in range(6, -1, -1):
            start = int((today_start - datetime.timedelta(days=day_offset)).timestamp())
            end = start + 86400
            row = conn.execute(
                "SELECT COUNT(*) AS c FROM joins WHERE guild_id=? AND ts>=? AND ts<?",
                (str(guild_id), start, end)).fetchone()
            result.append(row["c"] if row else 0)
    return result

init_db()
class ParadoxBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.guilds = True
        intents.members = True
        intents.presences = True
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        state = self._connection
        _orig_proc = state.process_chunk_requests

        def _log_chunk_requests(guild_id, nonce, members, complete):
            print(f"[CHUNK-RAW] guild={guild_id} nonce={nonce} members={len(members)} complete={complete}", flush=True)
            guild = bot.get_guild(guild_id)
            if guild is not None:
                for member in members:
                    existing = guild.get_member(member.id)
                    if existing is None or existing.joined_at is None:
                        guild._add_member(member)
                if complete:
                    waiter = _chunk_waiters.get(guild_id)
                    if waiter is not None and not waiter.is_set():
                        waiter.set()
            return _orig_proc(guild_id, nonce, members, complete)

        state.process_chunk_requests = _log_chunk_requests
        saved_globals = list(self.tree.get_commands())
        self.tree.clear_commands(guild=None)
        try:
            await self.tree.sync()
            log.info("глобальные слэш-команды очищены (остаются только серверные копии)")
        except Exception:
            log.exception("не удалось очистить глобальные команды")
        for cmd in saved_globals:
            self.tree.add_command(cmd)
        try:
            remote_global = await self.tree.fetch_commands()
            log.info("VERIFY global: %s", [c.name for c in remote_global])
        except Exception:
            log.exception("VERIFY global failed")
        if GUILD_ID:
            guild_obj = discord.Object(id=GUILD_ID)
            try:
                self.tree.copy_global_to(guild=guild_obj)
                await self.tree.sync(guild=guild_obj)
                log.info("commands synced for guild %s", GUILD_ID)
                remote = await self.tree.fetch_commands(guild=guild_obj)
                log.info("VERIFY guild %s: %s", GUILD_ID, [c.name for c in remote])
            except Exception:
                log.exception("sync failed for guild %s", GUILD_ID)
        self.add_view(TicketActionsView())
        self.add_view(CloseTicketView())
        self.add_view(TicketPanelView())
        # Legacy flcn:* components on already-sent messages must keep working.
        self.add_view(with_legacy_custom_ids(TicketActionsView(), {
            "prdx:claim": "flcn:claim", "prdx:accept": "flcn:accept",
            "prdx:call": "flcn:call", "prdx:reject": "flcn:reject"}))
        self.add_view(with_legacy_custom_ids(CloseTicketView(), {"prdx:close_ticket": "flcn:close_ticket"}))
        self.add_view(with_legacy_custom_ids(TicketPanelView(), {"prdx:category_select": "flcn:category_select"}))
        with _db() as conn:
            wipe_ids = [row[0] for row in conn.execute("SELECT id FROM wipe_events WHERE message_id IS NOT NULL")]
        for wipe_id in wipe_ids:
            self.add_view(WipeResponseView(wipe_id))
            self.add_view(WipeResponseView(wipe_id, prefix="flcn"))
        if wipe_ids:
            self.loop.create_task(refresh_wipe_messages())
        self.loop.create_task(start_bot_http())

bot = ParadoxBot()

def has_staff_perms(member):
    if member is None:
        return False
    if OWNER_ID and member.id == OWNER_ID:
        return True
    if member.guild_permissions.administrator or member.guild_permissions.manage_guild:
        return True
    staff_role = get_staff_role(member.guild) if member.guild else None
    if staff_role is not None and staff_role in member.roles:
        return True
    for r in member.roles:
        if TICKET_STAFF_ROLE_ID and r.id == TICKET_STAFF_ROLE_ID:
            return True
        if DEP_LEADER_ROLE_ID and r.id == DEP_LEADER_ROLE_ID:
            return True
        name = r.name.casefold()
        if name == "ticket staff":
            return True
        if "dep" in name and "lead" in name:
            return True
    # Любая роль по иерархии выше TICKET STAFF тоже даёт доступ.
    if staff_role is not None and member.top_role is not None and member.top_role.position >= staff_role.position:
        return True
    return False

def get_staff_role(guild):
    role_id = _config_id(guild, "staff_role", TICKET_STAFF_ROLE_ID)
    role = guild.get_role(role_id) if role_id else None
    if role is None:
        role = discord.utils.find(lambda r: "ticket" in r.name.casefold() and "staff" in r.name.casefold(), guild.roles)
    return role

def is_staff_interaction(interaction):
    if interaction.guild is None or not isinstance(interaction.user, discord.Member):
        return False
    return has_staff_perms(interaction.user)

async def send_staff_log(guild, embed):
    channel_id = _config_id(guild, "log_channel", STAFF_LOG_CHANNEL_ID)
    if not channel_id:
        return
    ch = guild.get_channel(channel_id)
    if ch is None:
        return
    try:
        await ch.send(embed=embed)
    except Exception:
        log.exception("Не удалось отправить лог")

def make_log_embed(title, color, fields):
    e = discord.Embed(title=title, color=color, timestamp=discord.utils.utcnow())
    for name, value in fields:
        if value:
            e.add_field(name=name, value=str(value)[:1024], inline=False)
    return e

async def get_category(guild):
    wanted = CATEGORY_NAME.casefold()
    category = next((c for c in guild.categories if c.name.casefold() == wanted), None)
    if category:
        return category
    return await guild.create_category(CATEGORY_NAME, reason="PRDX stats")

async def update_counter(guild, category, key, count):
    prefix = NAMES[key]
    channel = discord.utils.find(
        lambda c: c.name == prefix or c.name.startswith(prefix + " :") or c.name.startswith(prefix + ":"),
        guild.voice_channels)
    target = f"{prefix} : {count}"
    if channel is None:
        overwrites = {guild.default_role: discord.PermissionOverwrite(connect=False, view_channel=True)}
        await guild.create_voice_channel(target, category=category, overwrites=overwrites, reason="PRDX stats")
    elif channel.name != target:
        await channel.edit(name=target, reason="PRDX stats refresh")
    if channel and channel.category_id != category.id:
        await channel.edit(category=category, reason="Organize PRDX stats")

refresh_lock = asyncio.Lock()
_last_voice_update = {}
_chunk_waiters = {}

async def push_stats(guild, total, online, clan):
    if not API_SECRET_KEY:
        return
    try:
        joins_7d = get_joins_last_7_days(guild.id)
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(timeout=timeout) as s:
            async with s.post(f"{WEBSITE_URL}/api/update-stats",
                              json={"guild_id": str(guild.id), "total": total, "online": online, "clan": clan,
                                    "joins_7d": joins_7d},
                              headers=api_auth_headers()) as r:
                if r.status != 200:
                    log.error("update-stats HTTP %s", r.status)
    except Exception:
        log.exception("push_stats failed")

async def push_staff(guild):
    if not API_SECRET_KEY or not TICKET_STAFF_ROLE_ID:
        return
    if GUILD_ID and guild.id != GUILD_ID:
        return
    try:
        entries = []
        seen = set()
        for m in guild.members:
            if m.bot or m.id in seen:
                continue
            if not has_staff_perms(m):
                continue
            seen.add(m.id)
            top = m.top_role
            label = top.name.strip() if (top is not None and top.name and top != guild.default_role) else None
            entries.append({"id": str(m.id), "role": label})
        ids = [e["id"] for e in entries]
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(timeout=timeout) as s:
            async with s.post(f"{WEBSITE_URL}/api/update-staff",
                              json={"guild_id": str(guild.id), "staff_ids": ids, "entries": entries, "complete": True},
                              headers=api_auth_headers()) as r:
                if r.status != 200:
                    log.error("update-staff HTTP %s", r.status)
    except Exception:
        log.exception("push_staff failed")

async def collect_tickets(guild):
    with _db() as conn:
        rows = conn.execute(
            "SELECT number, category, owner_id, owner_name, channel_id, created_at FROM tickets WHERE guild_id=? AND status='open'",
            (str(guild.id),)).fetchall()
    out = []
    for r in rows:
        ch = guild.get_channel(int(r["channel_id"]))
        if ch is None:
            with _db() as conn:
                conn.execute("UPDATE tickets SET status='closed', decision='orphan', decided_at=? WHERE channel_id=?",
                             (int(time.time()), r["channel_id"]))
            continue
        out.append({"number": r["number"], "category": r["category"],
                    "owner_id": str(r["owner_id"]), "owner_name": r["owner_name"],
                    "channel_id": str(r["channel_id"]), "created_at": r["created_at"]})
    return out

async def push_tickets(guild):
    if not API_SECRET_KEY:
        return
    try:
        items = await collect_tickets(guild)
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(timeout=timeout) as s:
            async with s.post(f"{WEBSITE_URL}/api/update-tickets",
                              json={"guild_id": str(guild.id), "tickets": items, "complete": True},
                              headers=api_auth_headers()) as r:
                if r.status != 200:
                    log.error("update-tickets HTTP %s", r.status)
                else:
                    log.info("Website tickets updated: count=%s", len(items))
    except Exception:
        log.exception("push_tickets failed")

async def push_guilds():
    if not API_SECRET_KEY:
        return False
    try:
        guilds = [{"id": str(g.id), "name": g.name, "members": g.member_count or 0}
                  for g in bot.guilds]
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(timeout=timeout) as s:
            async with s.post(f"{WEBSITE_URL}/api/update-guilds",
                              json={"guilds": guilds},
                              headers=api_auth_headers()) as r:
                if r.status != 200:
                    log.error("update-guilds HTTP %s", r.status)
                    return False
                log.info("Website guilds updated: count=%s", len(guilds))
                return True
    except Exception:
        log.exception("push_guilds failed")
        return False

async def fetch_members_via_gateway(guild):
    waiter = asyncio.Event()
    _chunk_waiters[guild.id] = waiter
    try:
        await guild._state.chunker(guild.id, nonce=os.urandom(16).hex())
        await asyncio.wait_for(waiter.wait(), timeout=CHUNK_TIMEOUT_SECONDS)
        return True
    except asyncio.TimeoutError:
        return False
    finally:
        if _chunk_waiters.get(guild.id) is waiter:
            _chunk_waiters.pop(guild.id, None)

async def refresh(guild):
    async with refresh_lock:
        ok = await fetch_members_via_gateway(guild)
        if not ok:
            log.warning("chunk timed out, skipping refresh for guild %s", guild.id)
            return
        members = list(guild.members)
        total = guild.member_count if guild.member_count is not None else len(members)
        online = sum(1 for m in members if m.status not in (discord.Status.offline, discord.Status.invisible))
        clan_role_id = _config_id(guild, "clan_role", CLAN_ROLE_ID)
        clan_role = guild.get_role(clan_role_id) if clan_role_id else None
        if clan_role is None:
            clan_role = discord.utils.find(lambda r: r.name.casefold() == "clan", guild.roles)
        clan = sum(1 for m in members if clan_role and clan_role in m.roles)
        await push_stats(guild, total, online, clan)
        await push_invites(guild)
        await push_staff(guild)
        await push_tickets(guild)
        counters_here = guild.id in STATS_GUILD_IDS if STATS_GUILD_IDS else (not GUILD_ID or guild.id == GUILD_ID)
        if counters_here:
            if time.time() - _last_voice_update.get(guild.id, 0) < VOICE_UPDATE_SECONDS:
                return
            try:
                category = await get_category(guild)
                for key, count in (("members", total), ("online", online), ("clan", clan)):
                    await update_counter(guild, category, key, count)
                    await asyncio.sleep(1.2)
                _last_voice_update[guild.id] = time.time()
            except discord.HTTPException as e:
                if e.status == 429:
                    log.warning("counters rate limited, skipping voice update for guild %s", guild.id)
                else:
                    log.exception("counters failed")
            except Exception:
                log.exception("counters failed")

@tasks.loop(seconds=UPDATE_SECONDS)
async def updater():
    try:
        await push_guilds()
    except Exception:
        log.exception("push_guilds failed")
    for guild in bot.guilds:
        try:
            await refresh(guild)
        except Exception:
            log.exception("auto refresh failed")

@updater.before_loop
async def before_updater():
    await bot.wait_until_ready()

async def remind_stale_tickets(guild):
    if TICKET_REMINDER_MINUTES <= 0:
        return
    for row in get_stale_tickets(guild.id, TICKET_REMINDER_MINUTES * 60):
        channel = guild.get_channel(int(row["channel_id"]))
        if channel is None:
            mark_reminded(row["channel_id"])
            continue
        minutes = max(1, (int(time.time()) - int(row["created_at"])) // 60)
        embed = discord.Embed(title="⏰ Тикет ждёт ответа", color=discord.Color.orange(),
                              description=f"Тикет #{row['number']} открыт {minutes} мин без ответа стаффа.")
        if row.get("claimed_by"):
            embed.add_field(name="Взял в работу", value=f"<@{row['claimed_by']}>", inline=False)
        staff_role = get_staff_role(guild)
        try:
            await channel.send(content=staff_role.mention if staff_role else None, embed=embed)
        except (discord.Forbidden, discord.HTTPException):
            log.exception("Не удалось отправить напоминание о тикете")
        mark_reminded(row["channel_id"])

@tasks.loop(minutes=5)
async def ticket_reminder():
    for guild in bot.guilds:
        try:
            await remind_stale_tickets(guild)
        except Exception:
            log.exception("ticket_reminder failed")

@ticket_reminder.before_loop
async def before_ticket_reminder():
    await bot.wait_until_ready()

_announce_last_sent = {}

def parse_auto_announces():
    entries = []
    for part in AUTO_ANNOUNCE.split(";"):
        part = part.strip()
        if not part:
            continue
        bits = part.split("@", 2)
        if len(bits) != 3:
            continue
        channel_id, hhmm, text = bits[0].strip(), bits[1].strip(), bits[2].strip()
        if not (channel_id.isascii() and channel_id.isdigit()) or not text:
            continue
        if not re.fullmatch(r"\d{1,2}:\d{2}", hhmm):
            continue
        hh, mm = (int(x) for x in hhmm.split(":"))
        if hh > 23 or mm > 59:
            continue
        entries.append((int(channel_id), hh * 60 + mm, text))
    return entries

@tasks.loop(seconds=45)
async def auto_announce_loop():
    entries = parse_auto_announces()
    if not entries:
        return
    now = datetime.datetime.now()
    today_key = now.strftime("%Y-%m-%d")
    current = now.hour * 60 + now.minute
    for channel_id, minutes, text in entries:
        key = (channel_id, minutes, text)
        if current < minutes or _announce_last_sent.get(key) == today_key:
            continue
        channel = bot.get_channel(channel_id)
        if channel is None:
            guild = bot.get_guild(GUILD_ID) if GUILD_ID else (bot.guilds[0] if bot.guilds else None)
            if guild is not None:
                channel = guild.get_channel(channel_id)
        if channel is None:
            log.warning("auto_announce: канал %s не найден", channel_id)
            continue
        try:
            await channel.send(text)
            _announce_last_sent[key] = today_key
        except (discord.Forbidden, discord.HTTPException):
            log.exception("auto_announce: не удалось отправить")

@auto_announce_loop.before_loop
async def before_auto_announce():
    await bot.wait_until_ready()

@tasks.loop(hours=12)
async def backup_db_loop():
    raw = os.getenv("BACKUP_CHANNEL_ID", "").strip()
    channel_id = int(raw) if raw.isdigit() else STAFF_LOG_CHANNEL_ID
    if not channel_id:
        return
    channel = bot.get_channel(channel_id)
    if channel is None and GUILD_ID:
        guild = bot.get_guild(GUILD_ID)
        if guild is not None:
            channel = guild.get_channel(channel_id)
    if channel is None:
        log.warning("backup_db: канал %s не найден", channel_id)
        return
    tmp = DB_PATH + ".bak"
    try:
        src = sqlite3.connect(DB_PATH)
        dst = sqlite3.connect(tmp)
        with dst:
            src.backup(dst)
        src.close()
        dst.close()
        data = Path(tmp).read_bytes()
        if not data or len(data) > 20 * 1024 * 1024:
            log.warning("backup_db: подозрительный размер дампа (%s б), пропускаю", len(data))
            return
        name = "paradox-backup-" + time.strftime("%Y%m%d-%H%M") + ".db"
        await channel.send(
            content=f"Автосейв базы ({len(data) // 1024} КБ)",
            file=discord.File(io.BytesIO(data), filename=name),
        )
        log.info("backup_db: дамп %s отправлен в канал %s", name, channel_id)
        keep = 8
        try:
            old = []
            async for m in channel.history(limit=200):
                if m.author != bot.user:
                    continue
                if any((a.filename.startswith("paradox-backup-") or a.filename.startswith("falcons-backup-"))
                       and a.filename.endswith(".db") for a in m.attachments):
                    old.append(m)
            for m in old[keep:]:
                try:
                    await m.delete()
                    log.info("backup_db: удалён старый сейв от %s", m.created_at.strftime("%d.%m %H:%M"))
                except (discord.Forbidden, discord.HTTPException):
                    pass
        except Exception:
            log.exception("backup_db: не удалось почистить старые сейвы")
    except (discord.Forbidden, discord.HTTPException):
        log.exception("backup_db: не удалось отправить дамп")
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass

@backup_db_loop.before_loop
async def before_backup_db():
    await bot.wait_until_ready()
    await asyncio.sleep(20)

clan_sync_lock = asyncio.Lock()

async def run_clan_role_sync():
    async with clan_sync_lock:
        return await _run_clan_role_sync()

async def _run_clan_role_sync():
    guild = bot.get_guild(GUILD_ID) if GUILD_ID else None
    team = bot.get_guild(TEAM_GUILD_ID)
    if guild is None or team is None or not CLAN_ROLE_ID:
        return None
    role = guild.get_role(CLAN_ROLE_ID)
    if role is None:
        return None
    try:
        team_members = [m async for m in team.fetch_members(limit=None)]
    except discord.HTTPException:
        log.exception("clan_role_sync: не удалось получить участников приватки")
        return None
    team_ids = {m.id for m in team_members}
    if not team_ids:
        log.warning("clan_role_sync: приватка пуста, пропускаю проверку")
        return None
    synced = 0
    main_role = team.get_role(TEAM_MAIN_ROLE_ID)
    if main_role is not None:
        for tm in team_members:
            if tm.bot or tm.id == team.owner_id or main_role not in tm.roles:
                continue
            try:
                if await sync_team_member_to_public(tm, "Синхронизация приватка -> паблик"):
                    synced += 1
            except Exception:
                log.exception("clan_role_sync: не удалось синхронизировать %s", tm.id)
            await asyncio.sleep(0.5)
    checked = removed = restored = 0
    for member in list(guild.members):
        if member.bot or member.id == guild.owner_id:
            continue
        if member.id in team_ids:
            continue
        if role in member.roles:
            checked += 1
            if await remove_public_clan_role(member.id, "Нет в приватке"):
                removed += 1
                await asyncio.sleep(1)
        elif _is_prdx_nick(member.nick):
            if await restore_public_nick(member, "Нет в приватке"):
                restored += 1
                await asyncio.sleep(1)
    if removed or restored or synced:
        log.info("clan_role_sync: ролей снято %s, ников возвращено %s, приватка->паблик %s",
                 removed, restored, synced)
    return {"checked": checked, "removed": removed, "restored": restored, "synced": synced}

@tasks.loop(minutes=5)
async def clan_role_sync():
    try:
        await run_clan_role_sync()
    except Exception:
        log.exception("clan_role_sync failed")

@clan_role_sync.before_loop
async def before_clan_role_sync():
    await bot.wait_until_ready()
    await asyncio.sleep(30)

PLAYERS_ROLE_LABELS = {
    "LEADER": "Лидер",
    "DEPUTY LEADER": "Зам. лидера",
    "COLLER": "Коллер",
    "MODERATOR": "Модератор",
    "TICKET-STAFF": "Тикет-стафф",
    "OPTIMIZATION": "Оптимизация",
    "SATURATION": "Сатурация",
    "COMBATER": "PVP игрок",
    "FERMER": "Фермер",
    "FARMER": "Фермер",
    "ELECTRIC": "Электрик",
    "UNIVERSAL": "Универсал",
    "PILOT": "Пилот",
    "CRAFTER": "Плотник",
    "BUILDER": "Строитель",
    "NEWBIE": "Новичок",
}

PLAYERS_EXCLUDED_ROLE_IDS = {
    1560405533372977239,
    TEAM_MAIN_ROLE_ID,
    1560405533372977241,
    1560405533360525397,
    1560405533360525396,
    1560405533360525395,
    1560447006864969782,
}
PLAYERS_EXCLUDED_ROLE_NAMES = {"MAIN", "OPTIMIZATION", "WARN 1", "WARN 2", "WARN 3", "BOT", "PRDX", "FLCN"}
PLAYERS_ROSTER_HIDDEN_USER_IDS = {730839064026021889, 1517120484351938611, 1523799887282438398}
PLAYERS_ROSTER_EXTRA_ROLE_IDS = {
    773243438673952839: {1560405533381361736},
}

def _normalized_role_name(name):
    return unicodedata.normalize("NFKC", name or "").strip()

def _players_role_label(role):
    name = _normalized_role_name(role.name)
    return PLAYERS_ROLE_LABELS.get(name.upper(), name)

def _is_players_role_excluded(role):
    if role.is_default() or role.managed:
        return True
    if role.id in PLAYERS_EXCLUDED_ROLE_IDS:
        return True
    return _normalized_role_name(role.name).upper() in PLAYERS_EXCLUDED_ROLE_NAMES

def _players_member_name(member):
    return member.mention

def build_players_roster_sections(members):
    groups = {}
    players = set()
    for member in members:
        if member.bot or member.id in PLAYERS_ROSTER_HIDDEN_USER_IDS:
            continue
        roles = [role for role in member.roles if not _is_players_role_excluded(role)]
        if not roles:
            continue
        role = max(roles, key=lambda r: r.position)
        member_roles = [role]
        for extra_id in PLAYERS_ROSTER_EXTRA_ROLE_IDS.get(member.id, ()):
            extra_role = member.guild.get_role(extra_id)
            if extra_role is not None and not _is_players_role_excluded(extra_role):
                member_roles.append(extra_role)
        for role in member_roles:
            heading = _players_role_label(role)
            group = groups.setdefault(heading, {"position": role.position, "members": {}})
            group["position"] = max(group["position"], role.position)
            group["members"][member.id] = _players_member_name(member)
        players.add(member.id)
    ordered = sorted(groups.items(), key=lambda item: (-item[1]["position"], item[0].casefold()))
    lines = []
    for heading, group in ordered:
        lines.append(f"# {heading}")
        for name in sorted(group["members"].values(), key=str.casefold):
            lines.append(f"- {name}")
        lines.append("")
    if lines and lines[-1] == "":
        lines.pop()
    return lines, len(players)

def build_players_roster_embed(lines, guild=None, player_count=None):
    now = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
    description = "\n".join(lines) if lines else "Пока нет игроков с ролями."
    if len(description) > 4000:
        description = description[:3990].rsplit("\n", 1)[0] + "\n…"
    embed = discord.Embed(title="👥 Players PRDX", description=description,
                          color=discord.Color.from_rgb(88, 101, 242))
    count = len(lines) if player_count is None else player_count
    embed.set_footer(text=f"Игроков: {count} • Обновлено: {now}")
    if guild is not None and guild.icon:
        embed.set_thumbnail(url=guild.icon.url)
    return embed

players_roster_lock = asyncio.Lock()

async def update_players_roster():
    async with players_roster_lock:
        return await _update_players_roster()

async def _update_players_roster():
    team = bot.get_guild(TEAM_GUILD_ID)
    if team is None:
        log.warning("players_roster: приватка не найдена")
        return None
    try:
        members = [m async for m in team.fetch_members(limit=None)]
    except discord.HTTPException:
        log.exception("players_roster: не удалось получить участников приватки")
        members = list(team.members)
    if not members:
        log.warning("players_roster: список участников пуст, пропускаю")
        return None
    lines, player_count = build_players_roster_sections(members)
    channel = bot.get_channel(PLAYERS_CHANNEL_ID)
    if channel is None and GUILD_ID:
        public_guild = bot.get_guild(GUILD_ID)
        if public_guild is not None:
            channel = public_guild.get_channel(PLAYERS_CHANNEL_ID)
    if channel is None:
        log.warning("players_roster: канал %s не найден", PLAYERS_CHANNEL_ID)
        return None
    embed = build_players_roster_embed(lines, channel.guild, player_count)
    message_id = get_setting(PLAYERS_ROSTER_MESSAGE_KEY)
    message = None
    created = False
    if message_id:
        try:
            message = channel.get_partial_message(int(message_id))
            await message.edit(embed=embed, allowed_mentions=discord.AllowedMentions.none())
        except discord.NotFound:
            message = None
        except (ValueError, discord.Forbidden, discord.HTTPException):
            log.exception("players_roster: не удалось обновить сообщение")
            return None
    if message is None:
        try:
            message = await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
            set_setting(PLAYERS_ROSTER_MESSAGE_KEY, message.id)
            created = True
        except discord.Forbidden:
            log.exception("players_roster: нет прав на отправку в канал %s", PLAYERS_CHANNEL_ID)
            return None
        except discord.HTTPException:
            log.exception("players_roster: не удалось отправить сообщение")
            return None
    return {"players": player_count, "message_id": str(message.id), "created": created}

@tasks.loop(minutes=5)
async def players_roster_loop():
    try:
        await update_players_roster()
    except Exception:
        log.exception("players_roster loop failed")

@players_roster_loop.before_loop
async def before_players_roster():
    await bot.wait_until_ready()
    await asyncio.sleep(20)

@bot.event
async def on_ready():
    log.info("Connected as %s (%s)", bot.user, bot.user.id)
    log.info("on_ready: найдено %s гилдов: %s", len(bot.guilds), [g.id for g in bot.guilds])
    try:
        await bot.change_presence(activity=discord.Game(name=BOT_ACTIVITY))
    except Exception:
        log.exception("Не удалось установить статус бота")
    if not updater.is_running():
        updater.start()
    if not ticket_reminder.is_running():
        ticket_reminder.start()
    if not auto_announce_loop.is_running():
        auto_announce_loop.start()
    if not backup_db_loop.is_running():
        backup_db_loop.start()
    if not wipe_dm_reminder_loop.is_running():
        wipe_dm_reminder_loop.start()
    if not clan_role_sync.is_running():
        clan_role_sync.start()
    if not players_roster_loop.is_running():
        players_roster_loop.start()
    await refresh_existing_recruitment_message()
    await refresh_existing_ticket_panel()
    await push_guilds()
    for guild in bot.guilds:
        if GUILD_ID and guild.id == GUILD_ID:
            continue
        try:
            bot.tree.copy_global_to(guild=guild)
            await bot.tree.sync(guild=guild)
            print(f"[SYNC] commands synced for guild {guild.id}", flush=True)
        except Exception as e:
            print(f"[SYNC] failed for guild {guild.id}: {e!r}", flush=True)
    for guild in bot.guilds:
        try:
            await refresh(guild)
        except Exception:
            log.exception("initial refresh failed")
    for guild in bot.guilds:
        try:
            await collect_invites(guild)
        except Exception:
            log.exception("Не удалось собрать кэш инвайтов")

@bot.event
async def on_guild_join(guild):
    log.info("Бот добавлен на сервер %s (%s)", guild.name, guild.id)
    try:
        bot.tree.copy_global_to(guild=discord.Object(id=guild.id))
        await bot.tree.sync(guild=discord.Object(id=guild.id))
    except Exception:
        log.exception("sync команд не удался для сервера %s", guild.id)
    try:
        await refresh(guild)
    except Exception:
        log.exception("initial refresh failed")
    try:
        await collect_invites(guild)
    except Exception:
        log.exception("Не удалось собрать кэш инвайтов")

@bot.event
async def on_member_join(member):
    try:
        with _db() as conn:
            conn.execute("INSERT INTO joins(guild_id, user_id, ts) VALUES(?,?,?)",
                         (str(member.guild.id), str(member.id), int(time.time())))
    except Exception:
        log.exception("Не удалось записать join")
    newcomer_id = _config_id(member.guild, "newcomer_role", NEWCOMER_ROLE_ID)
    if newcomer_id:
        role = member.guild.get_role(newcomer_id)
        if role is None:
            log.warning("newcomer_role=%s не найден на сервере %s", newcomer_id, member.guild.id)
        else:
            try:
                await member.add_roles(role, reason="Автороль новичка")
            except (discord.Forbidden, discord.HTTPException):
                log.exception("Не удалось выдать автороль новичку")
    try:
        await handle_invite_join(member)
    except Exception:
        log.exception("Обработка инвайта не удалась")
    try:
        await send_welcome(member)
    except Exception:
        log.exception("Приветствие не отправлено")
    try:
        await refresh(member.guild)
    except Exception:
        pass
    if member.guild.id == TEAM_GUILD_ID:
        try:
            await update_players_roster()
        except Exception:
            log.exception("players_roster: обновление при входе не удалось")

@bot.event
async def on_member_remove(member):
    if member.guild.id == TEAM_GUILD_ID:
        try:
            await remove_public_clan_role(member.id, "Нет в приватке")
        except Exception:
            log.exception("Не удалось снять клан-роль в паблике")
        try:
            await update_players_roster()
        except Exception:
            log.exception("players_roster: обновление при выходе не удалось")
    try:
        await refresh(member.guild)
    except Exception:
        pass
    try:
        with _db() as conn:
            conn.execute("DELETE FROM wipe_responses WHERE user_id=?", (str(member.id),))
            conn.execute("DELETE FROM wipe_dm_failures WHERE user_id=?", (str(member.id),))
        await refresh_wipe_messages(member.guild.id)
    except Exception:
        log.exception("Не удалось убрать ответы участника из вайпов")
    try:
        mark_invite_left(member.guild.id, member.id)
    except Exception:
        log.exception("Не удалось отметить выход по инвайту")
    try:
        await send_goodbye(member)
    except Exception:
        log.exception("Прощание не отправлено")

@bot.event
async def on_member_update(before, after):
    if after.guild is None or before.roles == after.roles or after.bot:
        return
    guild = after.guild
    if guild.id == TEAM_GUILD_ID:
        role = guild.get_role(TEAM_MAIN_ROLE_ID)
        if role is not None and role in after.roles and role not in before.roles:
            try:
                await sync_team_member_to_public(after, "PRDX MAIN role")
            except Exception:
                log.exception("Не удалось синхронизировать приватка -> паблик")
        try:
            await update_players_roster()
        except Exception:
            log.exception("players_roster: обновление при смене ролей не удалось")
    elif guild.id == GUILD_ID:
        role = guild.get_role(CLAN_ROLE_ID) if CLAN_ROLE_ID else None
        if role is not None and role in after.roles and role not in before.roles:
            await apply_clan_nick(after, False, "PRDX clan role")
            await sync_linked_nick(after.id, GUILD_ID)


def safe_channel_name(name):
    cleaned = re.sub(r"[^a-z0-9-]", "-", name.lower())
    cleaned = re.sub(r"-+", "-", cleaned).strip("-")
    return (cleaned or "player")[:18]

async def get_ticket_category(guild):
    cat = discord.utils.get(guild.categories, name=TICKET_CATEGORY_NAME)
    if cat is None:
        cat = discord.utils.get(guild.categories, name=LEGACY_TICKET_CATEGORY_NAME)
    staff_role = get_staff_role(guild)
    bot_member = guild.me
    required = {guild.default_role: discord.PermissionOverwrite(view_channel=False)}
    if staff_role:
        required[staff_role] = discord.PermissionOverwrite(
            view_channel=True, send_messages=True, read_message_history=True,
            attach_files=True, embed_links=True, manage_messages=True)
    if bot_member:
        required[bot_member] = discord.PermissionOverwrite(
            view_channel=True, send_messages=True, read_message_history=True,
            attach_files=True, embed_links=True, manage_channels=True, manage_messages=True)
    if cat is None:
        return await guild.create_category(TICKET_CATEGORY_NAME, overwrites=required, reason="PRDX tickets")
    current = dict(cat.overwrites)
    changed = False
    for target, overwrite in required.items():
        if current.get(target) != overwrite:
            current[target] = overwrite
            changed = True
    if changed:
        await cat.edit(overwrites=current, reason="Обновление прав категории")
    return cat

def build_history_text(guild, owner_id):
    prev = get_previous_tickets(guild.id, owner_id, limit=5)
    if not prev:
        return "Предыдущих заявок не найдено"
    lines = []
    for p in prev:
        dt = time.strftime("%d.%m.%Y", time.localtime(p["created_at"]))
        dec = p.get("decision") or p.get("status") or "?"
        m = {"accepted": "принята", "rejected": "отклонена", "orphan": "канал удалён",
             "closed_by_staff": "закрыта стаффом", "closed_by_site": "закрыта с сайта", "open": "открыта"}
        dec = m.get(dec, dec)
        lines.append(f"#{p['number']} · {CATEGORY_LABELS.get(p['category'], p['category'])} · {dt} · {dec}")
    return "\n".join(lines)[:1024]

async def save_transcript(channel, ticket):
    if channel.guild is None:
        return
    transcript_channel_id = _config_id(channel.guild, "transcript_channel", TRANSCRIPT_CHANNEL_ID)
    if not transcript_channel_id:
        return
    lines = []
    try:
        async for msg in channel.history(limit=500, oldest_first=True):
            content = msg.content or ""
            for att in msg.attachments:
                content = (content + " " if content else "") + att.url
            for emb in msg.embeds:
                title = emb.title or emb.description or ""
                if title:
                    content = (content + " " if content else "") + f"[embed] {title}"
            lines.append(f"[{msg.created_at.strftime('%d.%m.%Y %H:%M')}] {msg.author}: {content}".rstrip())
    except Exception:
        log.exception("Не удалось прочитать историю тикета")
        return
    if not lines:
        return
    t = ticket or {}
    number = t.get("number", "?")
    header = (f"Тикет #{number} · {CATEGORY_LABELS.get(t.get('category'), t.get('category') or '?')}\n"
              f"Открыл: {t.get('owner_name', '?')} ({t.get('owner_id', '?')})\n" + "-" * 40)
    body = (header + "\n" + "\n".join(lines)).encode("utf-8")
    target = channel.guild.get_channel(transcript_channel_id)
    if target is None:
        log.warning("transcript_channel=%s не найден", transcript_channel_id)
        return
    try:
        await target.send(content=f"📄 Транскрипт тикета #{number}",
                          file=discord.File(io.BytesIO(body), filename=f"ticket-{number}.txt"))
    except Exception:
        log.exception("Не удалось отправить транскрипт")

async def delete_ticket_channel(channel, reason):
    if channel is None:
        return True
    try:
        await channel.delete(reason=reason)
        return True
    except discord.NotFound:
        return True
    except Exception:
        log.exception("Не удалось удалить канал тикета %s", getattr(channel, "id", "?"))
        return False

async def create_ticket(interaction, category_key, answers):
    guild = interaction.guild
    if guild is None:
        return
    category = await get_ticket_category(guild)
    staff_role = get_staff_role(guild)
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, attach_files=True),
        guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, manage_channels=True),
    }
    if staff_role:
        overwrites[staff_role] = discord.PermissionOverwrite(
            view_channel=True, send_messages=True, read_message_history=True,
            attach_files=True, embed_links=True, manage_messages=True)
    ticket_number = next_ticket_number(guild.id)
    channel_name = f"{ticket_number:03d}・{safe_channel_name(interaction.user.name)}"
    channel = await guild.create_text_channel(
        channel_name, category=category, overwrites=overwrites,
        topic=f"PRDX_TICKET|type={category_key}|number={ticket_number}|owner={interaction.user.id}",
        reason=f"PRDX ticket #{ticket_number}")
    record_ticket_open(guild.id, ticket_number, category_key, interaction.user, channel.id)

    embed = discord.Embed(title=f"Тикет №{ticket_number} — {CATEGORY_LABELS.get(category_key, 'Обращение')}",
                          color=discord.Color.blurple())
    embed.add_field(name="Номер тикета", value=f"`#{ticket_number}`", inline=True)
    embed.add_field(name="Категория", value=CATEGORY_LABELS.get(category_key, "Обращение"), inline=True)
    embed.add_field(name="Открыл", value=f"{interaction.user.mention} (`{interaction.user.display_name}`)", inline=False)
    embed.add_field(name="Discord username", value=f"`{interaction.user.name}`", inline=True)
    embed.add_field(name="Discord ID", value=f"`{interaction.user.id}`", inline=True)
    for question, answer in answers:
        answer = (answer or "").strip() or "—"
        if len(answer) > 1024:
            answer = answer[:1018] + " […]"
        if len(embed.fields) < 24:
            embed.add_field(name=question[:256], value=answer, inline=False)
    embed.add_field(name="Предыдущие заявки", value=build_history_text(guild, interaction.user.id), inline=False)
    if category_key == "clan":
        embed.set_footer(text="Для набора приложи скрин Steam.")

    view = TicketActionsView()
    await channel.send(content=staff_role.mention if staff_role else None, embed=embed, view=view)
    if category_key == "clan":
        await channel.send(f"{interaction.user.mention} Прикрепи сюда скрин Steam, ответы я не умею читать")
    try:
        await interaction.followup.send(f"Готово! Твоя заявка создана: {channel.mention}", ephemeral=True)
    except Exception:
        pass
    log_action(guild.id, "ticket_open", actor=interaction.user, details=f"#{ticket_number} {category_key}")
    await send_staff_log(guild, make_log_embed("📩 Новый тикет", discord.Color.blurple(),
        [("Канал", channel.mention), ("Автор", f"{interaction.user} (`{interaction.user.id}`)"),
         ("Категория", CATEGORY_LABELS.get(category_key, category_key)), ("Номер", f"#{ticket_number}")]))
    asyncio.create_task(push_tickets(guild))

STEAM_PROFILE_RE = re.compile(
    r"https?://(?:www\.)?steamcommunity\.com/(?:profiles/\d+|id/[^/\s?#\"'<>]+)",
    re.IGNORECASE)

STEAM_NAME_LABELS = re.compile(
    r"(?i)\b(?:имя|name|ник|меня\s+зовут|зовут|my\s+name\s+is|steam|стим|ссылка|профиль)\b\s*[:\-–—]?")

def clean_player_name(text):
    text = unescape(text or "")
    text = re.sub(r"https?://\S+", " ", text)
    text = STEAM_NAME_LABELS.sub(" ", text)
    text = text.strip(" \t\r\n,;:.-–—|/\\()[]{}\"'«»")
    text = re.sub(r"\s+", " ", text)
    return text[:24].strip()

def _ticket_name_candidate(raw):
    for segment in re.split(r"[,;]", raw or ""):
        name = clean_player_name(segment)
        if name:
            return name
    return ""

async def find_ticket_steam(channel):
    fallback_url = None
    async for msg in channel.history(limit=100):
        texts = [msg.content or ""]
        for embed in msg.embeds:
            texts.append(embed.description or "")
            texts.extend(f.value or "" for f in embed.fields)
        for text in texts:
            m = STEAM_PROFILE_RE.search(text)
            if not m:
                continue
            url = m.group(0).rstrip(".,);:!?")
            name = _ticket_name_candidate(text[m.end():])
            if not name:
                name = clean_player_name(text[:m.start()])
            if name:
                return url, name
            if fallback_url is None:
                fallback_url = url
    return fallback_url, ""

async def fetch_steam_profile(url):
    url = url.rstrip("/")
    timeout = aiohttp.ClientTimeout(total=15)
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    nick = None
    real_name = ""
    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        async with session.get(url + "/?xml=1") as resp:
            if resp.status == 200:
                xml = await resp.text(errors="ignore")
                m = re.search(r"<steamID><!\[CDATA\[(.*?)\]\]></steamID>", xml)
                if m and m.group(1).strip():
                    nick = m.group(1).strip()
                r = re.search(r"<realname><!\[CDATA\[(.*?)\]\]></realname>", xml)
                if r:
                    real_name = unescape(r.group(1)).strip()
        if nick:
            return nick, real_name
        async with session.get(url) as resp:
            if resp.status != 200:
                return None, real_name
            page = await resp.text(errors="ignore")
    m = re.search(r'class="actual_persona_name">([^<]+)<', page)
    if m is None:
        m = re.search(r'"personaname":"((?:[^"\\]|\\.)*)"', page)
        if m:
            try:
                name = json.loads(f'"{m.group(1)}"')
                return (name.strip() or None), real_name
            except Exception:
                return None, real_name
        m = re.search(r"<title>\s*Steam Community\s*::\s*(.*?)\s*</title>", page, re.DOTALL)
    if m is None:
        return None, real_name
    return (unescape(m.group(1)).strip() or None), real_name

STEAM_ID64_RE = re.compile(r"(?<!\d)(7656119\d{10})(?!\d)")
STEAM_PROFILE_URL_RE = re.compile(r"steamcommunity\.com/profiles/(7656119\d{10})", re.IGNORECASE)
STEAM_VANITY_URL_RE = re.compile(r"steamcommunity\.com/id/([^/?#\s]+)", re.IGNORECASE)
STEAM_VANITY_INPUT_RE = re.compile(r"^[A-Za-z0-9_.-]{2,64}$")
STEAM_STATUS_LABELS = {0: "офлайн", 1: "онлайн", 2: "занят", 3: "отошёл", 4: "спит", 5: "хочет обменять", 6: "ищет игру"}
_player_cache = {}
_player_last_use = {}

def _steam_headers():
    return {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"}

async def _steam_api_get(path, params):
    if not STEAM_API_KEY:
        return None, "no_key"
    query = dict(params)
    query["key"] = STEAM_API_KEY
    timeout = aiohttp.ClientTimeout(total=15)
    try:
        async with aiohttp.ClientSession(timeout=timeout, headers=_steam_headers()) as session:
            async with session.get(f"https://api.steampowered.com/{path}", params=query) as resp:
                if resp.status in (401, 403):
                    return None, "bad_key"
                if resp.status == 429:
                    return None, "rate_limit"
                if resp.status != 200:
                    return None, f"http_{resp.status}"
                return await resp.json(), None
    except asyncio.TimeoutError:
        return None, "timeout"
    except Exception:
        log.exception("Steam API: запрос %s не удался", path)
        return None, "error"

async def steam_resolve_vanity(vanity):
    data, err = await _steam_api_get("ISteamUser/ResolveVanityURL/v1/", {"vanityurl": vanity})
    if err:
        return None, err
    response = (data or {}).get("response") or {}
    steam_id = str(response.get("steamid") or "")
    if str(response.get("success")) == "1" and STEAM_ID64_RE.fullmatch(steam_id):
        return steam_id, None
    return None, "not_found"

async def steam_id_from_url(url):
    text = str(url or "")
    m = STEAM_PROFILE_URL_RE.search(text)
    if m:
        return m.group(1)
    m = STEAM_VANITY_URL_RE.search(text)
    if not m:
        return ""
    steam_id, err = await steam_resolve_vanity(m.group(1))
    return steam_id if not err else ""

async def steam_get_summary(steam_id):
    data, err = await _steam_api_get("ISteamUser/GetPlayerSummaries/v2/", {"steamids": str(steam_id)})
    if err:
        return None, err
    players = ((data or {}).get("response") or {}).get("players") or []
    if not players:
        return None, "not_found"
    return players[0], None

async def steam_get_rust(steam_id):
    data, err = await _steam_api_get("IPlayerService/GetOwnedGames/v1/", {
        "steamid": str(steam_id),
        "include_appinfo": 0,
        "include_played_free_games": 1,
    })
    if err:
        return None, err
    response = (data or {}).get("response") or {}
    if not response:
        return None, "hidden"
    games = response.get("games") or []
    for game in games:
        try:
            if int(game.get("appid") or 0) == 252490:
                if "playtime_forever" not in game:
                    return None, "hidden"
                return game, None
        except (TypeError, ValueError):
            continue
    return None, "no_rust"

def get_member_profile_by_steam_id(steam_id):
    with _db() as conn:
        row = conn.execute(
            "SELECT * FROM member_profiles WHERE steam_id=? AND steam_id<>'' LIMIT 1",
            (str(steam_id),)).fetchone()
    return dict(row) if row else None

async def resolve_member_steam(user_id, guild=None):
    user_id = str(user_id)
    profile = get_member_profile(user_id) or {}
    steam_id = clean_nick_part(profile.get("steam_id"))
    if not (steam_id.isdigit() and len(steam_id) == 17):
        try:
            await resolve_member_profile(int(user_id))
        except Exception:
            log.exception("Не удалось подтянуть Steam ID для %s", user_id)
        profile = get_member_profile(user_id) or {}
        steam_id = clean_nick_part(profile.get("steam_id"))
    if steam_id.isdigit() and len(steam_id) == 17:
        return steam_id, None
    member = guild.get_member(int(user_id)) if guild is not None and user_id.isdigit() else None
    who = member.mention if member is not None else f"`{user_id}`"
    return None, (
        f"У участника {who} нет Steam ID в базе. "
        "Пусть пройдёт тикет с ссылкой Steam — или кинь его Steam ID/ссылку вручную."
    )

async def resolve_steam_input(raw, guild=None):
    text = str(raw or "").strip()
    if not text:
        return None, "Пустой идентификатор.", None
    mention = re.fullmatch(r"<@!?(\d{15,20})>", text)
    if mention:
        steam_id, err = await resolve_member_steam(mention.group(1), guild)
        return steam_id, err, mention.group(1)
    if text.isdigit():
        if len(text) == 17 and text.startswith("7656119"):
            return text, None, None
        steam_id, err = await resolve_member_steam(text, guild)
        return steam_id, err, text
    m = STEAM_PROFILE_URL_RE.search(text)
    if m:
        return m.group(1), None, None
    m = STEAM_VANITY_URL_RE.search(text)
    vanity = m.group(1) if m else None
    if vanity is None and STEAM_VANITY_INPUT_RE.fullmatch(text):
        vanity = text
    if vanity:
        steam_id, err = await steam_resolve_vanity(vanity)
        if err == "not_found":
            return None, f"Не нашёл Steam-профиль по «{vanity}».", None
        if err:
            return None, steam_error_text(err), None
        return steam_id, None, None
    if "battlemetrics.com/players/" in text.casefold():
        return None, "BattleMetrics больше не отдаёт данные бесплатно. Кинь Steam ID или ссылку Steam.", None
    return None, "Не понял идентификатор. Кинь Steam ID, ссылку Steam или @упоминание.", None

def record_steam_identity(steam_id, name, avatar):
    steam_id = str(steam_id)
    name = clean_nick_part(name)
    avatar = str(avatar or "")
    now = int(time.time())
    with _db() as conn:
        row = conn.execute(
            "SELECT persona_name, first_seen FROM steam_players WHERE steam_id=?",
            (steam_id,)).fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO steam_players(steam_id, persona_name, avatar_url, first_seen, updated_at)"
                " VALUES(?,?,?,?,?)",
                (steam_id, name, avatar, now, now))
            return
        old_name = clean_nick_part(row["persona_name"])
        if name and old_name and old_name.casefold() != name.casefold():
            conn.execute(
                "INSERT INTO steam_name_history(steam_id, name, first_seen, last_seen) VALUES(?,?,?,?)"
                " ON CONFLICT(steam_id, name) DO UPDATE SET last_seen=excluded.last_seen",
                (steam_id, old_name, int(row["first_seen"] or now), now))
            conn.execute(
                "UPDATE steam_players SET persona_name=?, avatar_url=?, updated_at=? WHERE steam_id=?",
                (name, avatar, now, steam_id))
        else:
            conn.execute(
                "UPDATE steam_players SET avatar_url=?, updated_at=? WHERE steam_id=?",
                (avatar, now, steam_id))

def steam_past_names(steam_id, current_name, limit=5):
    with _db() as conn:
        rows = conn.execute(
            "SELECT name, last_seen FROM steam_name_history WHERE steam_id=? ORDER BY last_seen DESC LIMIT ?",
            (str(steam_id), int(limit) + 5)).fetchall()
    result = []
    seen = {clean_nick_part(current_name).casefold()}
    for row in rows:
        name = clean_nick_part(row["name"])
        key = name.casefold()
        if not name or key in seen:
            continue
        seen.add(key)
        result.append((name, int(row["last_seen"] or 0)))
        if len(result) >= limit:
            break
    return result

def _plural_ru(n, one, few, many):
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many

def format_relative_ru(ts):
    ts = int(ts or 0)
    if ts <= 0:
        return "неизвестно"
    delta = max(0, int(time.time()) - ts)
    if delta < 60:
        return "только что"
    if delta < 3600:
        n = delta // 60
        return f"{n} {_plural_ru(n, 'минуту', 'минуты', 'минут')} назад"
    if delta < 86400:
        n = delta // 3600
        return f"{n} {_plural_ru(n, 'час', 'часа', 'часов')} назад"
    if delta < 86400 * 30:
        n = delta // 86400
        return f"{n} {_plural_ru(n, 'день', 'дня', 'дней')} назад"
    if delta < 86400 * 365:
        n = delta // (86400 * 30)
        return f"{n} {_plural_ru(n, 'месяц', 'месяца', 'месяцев')} назад"
    n = delta // (86400 * 365)
    return f"{n} {_plural_ru(n, 'год', 'года', 'лет')} назад"

def format_date_ru(ts):
    try:
        return datetime.datetime.fromtimestamp(int(ts)).strftime("%d.%m.%Y")
    except (TypeError, ValueError, OSError):
        return "неизвестно"

def format_hours_ru(minutes):
    hours = max(0, int(minutes or 0)) // 60
    return f"{hours:,}".replace(",", " ") + " ч"

def steam_error_text(err):
    return {
        "no_key": "STEAM_API_KEY не задан на хосте.",
        "bad_key": "Steam отклонил API-ключ (403). Нужен новый ключ.",
        "rate_limit": "Steam временно лимитирует запросы. Попробуй через минуту.",
        "timeout": "Steam не ответил вовремя. Попробуй ещё раз.",
        "not_found": "Steam не нашёл такой профиль.",
        "private": "Профиль закрыт: часы Rust скрыты.",
        "hidden": "Детали игр скрыты: часы Rust недоступны.",
        "no_rust": "Rust на этом аккаунте не найден.",
        "error": "Не удалось получить данные Steam. Попробуй позже.",
    }.get(str(err or ""), "Не удалось получить данные Steam.")

def _steam_cache_get(steam_id):
    item = _player_cache.get(str(steam_id))
    if not item:
        return None
    if time.time() - item[0] > STEAM_CACHE_TTL:
        _player_cache.pop(str(steam_id), None)
        return None
    return item[1]

def _steam_cache_set(steam_id, data):
    _player_cache[str(steam_id)] = (time.time(), data)

def clean_nick_part(value):
    return " ".join(str(value or "").split()).strip("|").strip()

PLACEHOLDER_STEAM = "ник стим"
PLACEHOLDER_REAL = "имя"

def is_placeholder_steam(value):
    return clean_nick_part(value).casefold() == PLACEHOLDER_STEAM

def is_placeholder_real(value):
    return clean_nick_part(value).casefold() == PLACEHOLDER_REAL

def parse_display_name(value):
    parts = [clean_nick_part(p) for p in str(value or "").split("|")]
    parts = [p for p in parts if p]
    if not parts:
        return "", ""
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], " ".join(parts[1:])

PRDX_NICK_PREFIX = "PRDX. | "
LEGACY_NICK_TAG = "FLCN"


def legacy_nick_to_prdx(nick):
    """Пересобирает ник с префиксом FLCN в PRDX, сохраняя остальные части.

    Возвращает "" если ник не legacy или пересобрать нельзя.
    """
    raw = str(nick or "").strip()
    if not raw or not raw.casefold().startswith(LEGACY_NICK_TAG.casefold()):
        return ""
    if "|" in raw:
        rest = raw.split("|", 1)[1].strip()
    else:
        rest = raw[len(LEGACY_NICK_TAG):].strip(" .|")
    if not rest:
        return ""
    new = (PRDX_NICK_PREFIX + rest)[:32]
    return new if new != raw else ""


def build_team_nick(steam_nick, real_name):
    steam = clean_nick_part(steam_nick)
    if not steam:
        return ""
    real = clean_nick_part(real_name)
    nick = f"{PRDX_NICK_PREFIX}{steam}"
    if real:
        nick += f" | {real}"
    return nick[:32]


def update_steam_nick(current_nick, old_steam, new_steam):
    """Меняет в нике только Steam-часть, всё остальное оставляет байт в байт.

    Возвращает новый ник или "" если трогать нечего/небезопасно.
    """
    current = str(current_nick or "").strip()
    new = clean_nick_part(new_steam)
    if not new:
        return ""
    prefix = PRDX_NICK_PREFIX
    if not current or not _is_prdx_nick(current):
        return f"{prefix}{new}"[:32]
    if current.casefold().startswith(LEGACY_NICK_TAG.casefold()):
        # Старый ник FLCN -> переводим на PRDX, иначе Steam-часть не обновится.
        current = legacy_nick_to_prdx(current)
        if not current:
            return ""
    if not current.startswith(prefix):
        return ""
    rest = current[len(prefix):]
    old = clean_nick_part(old_steam)
    if old and rest.startswith(old):
        candidate = prefix + new + rest[len(old):]
        return candidate if len(candidate) <= 32 else ""
    return ""


def display_real_name(member, steam):
    global_name = clean_nick_part(getattr(member, "global_name", None))
    username = clean_nick_part(getattr(member, "name", None))
    if not global_name:
        return ""
    if username and global_name.casefold() == username.casefold():
        return ""
    if steam and global_name.casefold() == clean_nick_part(steam).casefold():
        return ""
    if is_placeholder_steam(global_name) or is_placeholder_real(global_name):
        return ""
    if "|" in global_name:
        return clean_nick_part(global_name.split("|", 1)[0])
    return global_name


def resolve_nick_parts(member, profile=None, pub_member=None):
    profile = profile or {}
    steam = clean_nick_part(profile.get("steam_nick"))
    real = ""
    if is_placeholder_steam(steam):
        steam = ""
    steam_source = "profile" if steam else ""
    nick_steam, nick_real = parse_team_nick(getattr(member, "nick", None))
    if not steam and nick_steam:
        steam = clean_nick_part(nick_steam)
        steam_source = "team_nick"
    if nick_real:
        real = clean_nick_part(nick_real)
    if not steam and pub_member is not None:
        pub_steam, _ = parse_team_nick(getattr(pub_member, "nick", None))
        if pub_steam:
            steam = clean_nick_part(pub_steam)
            steam_source = "public_nick"
    if not steam:
        display_steam, _ = parse_display_name(getattr(member, "global_name", None) or getattr(member, "name", None))
        if display_steam:
            steam = display_steam
            steam_source = "display"
    return steam, real, steam_source


async def resolve_member_profile(user_id):
    profile = get_member_profile(user_id) or {}
    steam_ok = profile.get("steam_nick") and not is_placeholder_steam(profile.get("steam_nick"))
    real_ok = profile.get("real_name") and not is_placeholder_real(profile.get("real_name"))
    if (steam_ok and real_ok) or not GUILD_ID:
        return profile
    try:
        with _db() as conn:
            row = conn.execute(
                "SELECT channel_id FROM tickets WHERE owner_id=? AND guild_id=? ORDER BY created_at DESC LIMIT 1",
                (str(user_id), str(GUILD_ID))).fetchone()
    except Exception:
        log.exception("Не удалось прочитать тикет для профиля %s", user_id)
        return profile
    if row is None:
        return profile
    try:
        channel_id = int(row["channel_id"])
    except (TypeError, ValueError):
        return profile
    guild = bot.get_guild(GUILD_ID)
    channel = guild.get_channel(channel_id) if guild else None
    if channel is None:
        try:
            channel = await bot.fetch_channel(channel_id)
        except Exception:
            channel = None
    if channel is None:
        return profile
    try:
        steam_url, _typed_name = await find_ticket_steam(channel)
        if not steam_url:
            return profile
        steam_nick, _steam_real = await fetch_steam_profile(steam_url)
        if not steam_nick:
            return profile
        steam_id = await steam_id_from_url(steam_url)
        real_name = clean_nick_part(profile.get("real_name"))
        if is_placeholder_real(real_name) or is_placeholder_steam(real_name):
            real_name = ""
        save_member_profile(user_id, steam_nick, real_name, steam_id)
        return {"steam_nick": steam_nick, "real_name": real_name, "steam_id": steam_id}
    except Exception:
        log.exception("Не удалось подтянуть Steam-профиль для %s", user_id)
        return profile

async def apply_clan_nick(member, with_real, reason):
    if member.bot or member.id == member.guild.owner_id:
        return
    profile = await resolve_member_profile(member.id)
    steam, _real, _ = resolve_nick_parts(member, profile)
    old_steam = get_nick_steam(member.guild.id, member.id) or clean_nick_part(profile.get("steam_nick"))
    nick = update_steam_nick(member.nick, old_steam, steam)
    if not nick:
        log.info("Не удалось собрать ник для %s (%s), пропуск", member, member.id)
        return
    if (member.nick or "") == nick:
        return
    try:
        await member.edit(nick=nick, reason=reason)
        save_nick_steam(member.guild.id, member.id, steam)
        log_action(member.guild.id, "nick_set", target=member, details=nick)
    except discord.Forbidden:
        log.warning("Нет прав на смену ника %s (%s)", member, member.id)
    except discord.HTTPException:
        log.exception("Не удалось установить ник %s", member.id)

async def sync_linked_nick(user_id, source_guild_id):
    if source_guild_id == GUILD_ID:
        guild = bot.get_guild(TEAM_GUILD_ID)
        role = guild.get_role(TEAM_MAIN_ROLE_ID) if guild else None
        member = guild.get_member(user_id) if guild else None
        if member is not None and role is not None and role in member.roles:
            await apply_clan_nick(member, True, "PRDX MAIN role")
    elif source_guild_id == TEAM_GUILD_ID:
        guild = bot.get_guild(GUILD_ID)
        role = guild.get_role(CLAN_ROLE_ID) if guild and CLAN_ROLE_ID else None
        member = guild.get_member(user_id) if guild else None
        if member is not None and role is not None and role in member.roles:
            await apply_clan_nick(member, False, "PRDX clan role")

def parse_team_nick(nick):
    if not nick:
        return None, None
    parts = [p.strip() for p in str(nick).split("|")]
    if len(parts) < 2 or not parts[0].casefold().startswith(("prdx", "flcn")):
        return None, None
    steam = clean_nick_part(parts[1])
    real = clean_nick_part(" | ".join(parts[2:]))
    if is_placeholder_steam(steam):
        steam = ""
    if is_placeholder_real(real):
        real = ""
    return (steam or None), (real or None)

async def sync_team_member_to_public(member, reason):
    public_guild = bot.get_guild(GUILD_ID) if GUILD_ID else None
    pub_member = None
    if public_guild is not None:
        pub_member = public_guild.get_member(member.id)
        if pub_member is None:
            try:
                pub_member = await public_guild.fetch_member(member.id)
            except discord.NotFound:
                pub_member = None
            except discord.HTTPException:
                log.exception("Не удалось получить %s в паблике", member.id)
                pub_member = None
    profile = get_member_profile(member.id) or {}
    steam, _real, steam_source = resolve_nick_parts(member, profile, pub_member)
    old_steam = clean_nick_part(profile.get("steam_nick"))
    old_real = clean_nick_part(profile.get("real_name"))
    if is_placeholder_steam(old_steam):
        old_steam = ""
    if is_placeholder_real(old_real):
        old_real = ""
    if steam and steam_source != "display" and old_steam != steam:
        save_member_profile(member.id, steam, old_real)
    changed = False
    team_old = get_nick_steam(member.guild.id, member.id) or old_steam
    team_nick = update_steam_nick(member.nick, team_old, steam)
    if team_nick and (member.nick or "") != team_nick:
        try:
            await member.edit(nick=team_nick, reason=reason)
            save_nick_steam(member.guild.id, member.id, steam)
            log_action(member.guild.id, "nick_set", target=member, details=team_nick)
            log.info("Ник в приватке обновлён у %s (%s): %s", member, member.id, team_nick)
            changed = True
        except discord.Forbidden:
            log.warning("Нет прав сменить ник %s в приватке", member.id)
        except discord.HTTPException:
            log.exception("Не удалось сменить ник %s в приватке", member.id)
    if pub_member is None or public_guild is None or pub_member.bot or pub_member.id == public_guild.owner_id:
        return changed
    pub_role = public_guild.get_role(CLAN_ROLE_ID) if CLAN_ROLE_ID else None
    if pub_role is not None and pub_role not in pub_member.roles:
        try:
            await pub_member.add_roles(pub_role, reason=reason)
            log_action(public_guild.id, "clan_role_added", target=pub_member, details=reason)
            log.info("Выдана клан-роль в паблике %s (%s): %s", pub_member, pub_member.id, reason)
            changed = True
        except discord.Forbidden:
            log.warning("Нет прав выдать клан-роль %s в паблике", pub_member.id)
        except discord.HTTPException:
            log.exception("Не удалось выдать клан-роль %s", pub_member.id)
    pub_old = get_nick_steam(public_guild.id, pub_member.id) or old_steam
    public_nick = update_steam_nick(pub_member.nick, pub_old, steam)
    if public_nick and (pub_member.nick or "") != public_nick:
        try:
            await pub_member.edit(nick=public_nick, reason=reason)
            save_nick_steam(public_guild.id, pub_member.id, steam)
            log_action(public_guild.id, "nick_set", target=pub_member, details=public_nick)
            log.info("Ник в паблике обновлён у %s (%s): %s", pub_member, pub_member.id, public_nick)
            changed = True
        except discord.Forbidden:
            log.warning("Нет прав сменить ник %s в паблике", pub_member.id)
        except discord.HTTPException:
            log.exception("Не удалось сменить ник %s в паблике", pub_member.id)
    return changed

def _is_prdx_nick(nick):
    # Accept legacy "FLCN" nicks so existing members keep being recognised.
    return bool(nick) and nick.strip().casefold().startswith(("prdx", "flcn"))

NICK_MIGRATION = {
    "running": False,
    "dry_run": False,
    "total": 0,
    "changed": 0,
    "failed": 0,
    "skipped": 0,
    "finished": False,
    "last_error": "",
    "samples": [],
    "started_at": 0,
    "updated_at": 0,
}


async def migrate_legacy_nicks(dry_run=True, guild_ids=None):
    """Разово переводит ники FLCN. | ... на PRDX. | ..."""
    state = NICK_MIGRATION
    state.update({
        "running": True, "dry_run": dry_run, "total": 0, "changed": 0,
        "failed": 0, "skipped": 0, "finished": False, "last_error": "",
        "samples": [], "started_at": int(time.time()), "updated_at": int(time.time()),
    })
    try:
        targets = []
        for guild in bot.guilds:
            if guild_ids and guild.id not in guild_ids:
                continue
            try:
                await guild.chunk()
            except Exception:
                log.exception("nick_migrate: не удалось загрузить участников %s", guild.id)
            for member in guild.members:
                if member.bot:
                    continue
                new_nick = legacy_nick_to_prdx(member.nick)
                if new_nick:
                    targets.append((guild, member, new_nick))
        state["total"] = len(targets)
        state["updated_at"] = int(time.time())
        log.info("nick_migrate: найдено %d ников FLCN (dry_run=%s)", len(targets), dry_run)
        for guild, member, new_nick in targets:
            old_nick = member.nick or ""
            if len(state["samples"]) < 10:
                state["samples"].append({"guild": guild.id, "old": old_nick, "new": new_nick})
            if dry_run:
                state["changed"] += 1
                state["updated_at"] = int(time.time())
                continue
            try:
                await member.edit(nick=new_nick, reason="PRDX rebrand: FLCN -> PRDX")
                state["changed"] += 1
                log_action(guild.id, "nick_set", target=member, details=new_nick)
                log.info("nick_migrate: %s -> %s", old_nick, new_nick)
            except discord.Forbidden:
                state["failed"] += 1
                state["last_error"] = "forbidden"
                log.warning("nick_migrate: нет прав на ник %s", member.id)
            except discord.HTTPException:
                state["failed"] += 1
                state["last_error"] = "http"
                log.exception("nick_migrate: не удалось сменить ник %s", member.id)
            state["updated_at"] = int(time.time())
            await asyncio.sleep(1.0)
    except Exception as exc:
        state["last_error"] = str(exc)[:200]
        log.exception("nick_migrate: общий сбой")
    finally:
        state["running"] = False
        state["finished"] = True
        state["updated_at"] = int(time.time())
        log.info("nick_migrate: завершено, изменено %d, ошибок %d", state["changed"], state["failed"])

async def restore_public_nick(member, reason):
    nick = member.nick
    if not _is_prdx_nick(nick):
        return False
    try:
        await member.edit(nick=None, reason=f"Восстановление ника: {reason}")
        log_action(member.guild.id, "nick_restored", target=member, details=nick)
        log.info("Ник в паблике восстановлен у %s (%s)", member, member.id)
        return True
    except discord.Forbidden:
        log.warning("Нет прав вернуть ник %s в паблике", member.id)
    except discord.HTTPException:
        log.exception("Не удалось вернуть ник %s в паблике", member.id)
    return False

async def remove_public_clan_role(user_id, reason):
    if not GUILD_ID or not CLAN_ROLE_ID:
        return False
    guild = bot.get_guild(GUILD_ID)
    role = guild.get_role(CLAN_ROLE_ID) if guild else None
    if role is None:
        return False
    member = guild.get_member(user_id)
    if member is None:
        try:
            member = await guild.fetch_member(user_id)
        except discord.NotFound:
            return False
        except discord.HTTPException:
            log.exception("Не удалось получить участника %s в паблике", user_id)
            return False
    if member.bot or member.id == guild.owner_id:
        return False
    changed = False
    if role in member.roles:
        try:
            await member.remove_roles(role, reason=reason)
            log_action(guild.id, "clan_role_removed", target=member, details=reason)
            log.info("Снята клан-роль в паблике у %s (%s): %s", member, member.id, reason)
            changed = True
        except discord.Forbidden:
            log.warning("Нет прав снять клан-роль у %s в паблике", member.id)
        except discord.HTTPException:
            log.exception("Не удалось снять клан-роль у %s", member.id)
    if await restore_public_nick(member, reason):
        changed = True
    return changed

async def apply_accept_nick(guild, channel, member, actor, ticket):
    try:
        steam_url, _typed_name = await find_ticket_steam(channel)
        if not steam_url:
            return " Ник не изменён: в тикете нет ссылки Steam."
        steam_nick, _steam_real = await fetch_steam_profile(steam_url)
        if not steam_nick:
            return " Ник не изменён: не удалось прочитать профиль Steam."
        steam_id = await steam_id_from_url(steam_url)
        steam = clean_nick_part(steam_nick)
        if not steam:
            return " Ник не изменён: пустой Steam-ник."
        profile = get_member_profile(member.id) or {}
        team_guild = bot.get_guild(TEAM_GUILD_ID)
        team_member = team_guild.get_member(member.id) if team_guild else None
        real_name = clean_nick_part(profile.get("real_name"))
        if is_placeholder_real(real_name) or is_placeholder_steam(real_name):
            real_name = ""
        old_steam = get_nick_steam(guild.id, member.id) or clean_nick_part(profile.get("steam_nick"))
        save_member_profile(member.id, steam, real_name, steam_id)
        nick = update_steam_nick(member.nick, old_steam, steam)
        if nick and (member.nick or "") != nick:
            await member.edit(nick=nick, reason=f"PRDX ticket #{ticket['number']}")
            save_nick_steam(guild.id, member.id, steam)
            log_action(guild.id, "ticket_nick", actor=actor, target=member, details=nick)
        line = f" Ник: `{nick or clean_nick_part(member.nick)}`."
        team_role = team_guild.get_role(TEAM_MAIN_ROLE_ID) if team_guild else None
        if team_member is not None and team_role is not None and team_role in team_member.roles:
            team_old = get_nick_steam(team_guild.id, team_member.id) or old_steam
            team_nick = update_steam_nick(team_member.nick, team_old, steam)
            if team_nick and (team_member.nick or "") != team_nick:
                try:
                    await team_member.edit(nick=team_nick, reason=f"PRDX ticket #{ticket['number']}")
                    save_nick_steam(team_guild.id, team_member.id, steam)
                    log_action(team_guild.id, "nick_set", actor=actor, target=team_member, details=team_nick)
                    line += f" В приватке: `{team_nick}`."
                except Exception:
                    log.exception("Не удалось поставить ник в приватке")
        return line
    except discord.Forbidden:
        log.warning("Нет прав на смену ника игроку %s", member.id)
        return " Ник не изменён: боту не хватает прав на смену ника."
    except Exception:
        log.exception("Ошибка смены ника по Steam")
        return " Ник не изменён: ошибка при обработке Steam."

def clan_form_questions():
    return load_questions("clan")[:4]

async def start_clan_application(interaction):
    questions = clan_form_questions()
    if not questions:
        return await interaction.response.send_message("Анкета пока не настроена.", ephemeral=True)

    class ClanApplyModal(discord.ui.Modal, title="Заявка в клан"):
        def __init__(self):
            super().__init__(timeout=600)
            self.inputs = []
            for question in questions:
                placeholder = "Напиши ответ…"
                if question.strip().lower().startswith("steam"):
                    placeholder = "Ссылка, затем имя: https://steamcommunity.com/id/xxx, Саша"
                field = discord.ui.TextInput(placeholder=placeholder[:100],
                    style=discord.TextStyle.paragraph, required=True, min_length=1, max_length=1000)
                self.inputs.append((question, field))
                self.add_item(discord.ui.Label(text=question[:45], component=field))
            self.roles = discord.ui.CheckboxGroup(
                custom_id="prdx:clan_roles",
                required=True, min_values=1, max_values=len(CLAN_APPLY_ROLES),
                options=[discord.CheckboxGroupOption(label=role, value=role) for role in CLAN_APPLY_ROLES])
            self.add_item(discord.ui.Label(text="Какую роль хочешь в клане?",
                description=("Строитель — предоставьте коды/видео своих баз; "
                             "PvP — 55+ убийств в режиме FFA."),
                component=self.roles))

        async def on_submit(self, modal_interaction):
            answers = [(question, str(field.value)) for question, field in self.inputs]
            selected = [value for value in self.roles.values if value]
            answers.append(("Желаемая роль", ", ".join(selected) if selected else "—"))
            await modal_interaction.response.defer(ephemeral=True, thinking=True)
            await create_ticket(modal_interaction, "clan", answers)

    await interaction.response.send_modal(ClanApplyModal())

async def start_application(interaction, category_key):
    if category_key == "clan":
        return await start_clan_application(interaction)
    questions = load_questions(category_key)
    if not questions:
        return await interaction.response.send_message("Анкета пока не настроена.", ephemeral=True)
    answers = []

    async def show_batch(inter, start):
        batch = questions[start:start + 5]
        class BatchModal(discord.ui.Modal, title=f"Заявка ({start + 1}–{start + len(batch)})"):
            def __init__(self):
                super().__init__(timeout=600)
                self.inputs = []
                for q in batch:
                    placeholder = "Напиши ответ…"
                    if q.strip().lower().startswith("steam"):
                        placeholder = "Ссылка, затем имя: https://steamcommunity.com/id/xxx, Саша"
                    field = discord.ui.TextInput(label=q[:45], placeholder=placeholder[:100],
                        style=discord.TextStyle.paragraph, required=True, min_length=1, max_length=1000)
                    self.inputs.append((q, field))
                    self.add_item(field)
            async def on_submit(self, modal_interaction):
                answers.extend((q, str(f.value)) for q, f in self.inputs)
                next_start = start + len(batch)
                if next_start < len(questions):
                    await show_batch(modal_interaction, next_start)
                else:
                    await modal_interaction.response.defer(ephemeral=True, thinking=True)
                    await create_ticket(modal_interaction, category_key, answers)
        await inter.response.send_modal(BatchModal())
    await show_batch(interaction, 0)

def with_legacy_custom_ids(view, mapping):
    """Rewrite prdx:* custom_ids on a fresh View instance to legacy flcn:* ids."""
    for item in view.children:
        cid = getattr(item, "custom_id", None)
        if cid in mapping:
            item.custom_id = mapping[cid]
    return view

class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Закрыть тикет", style=discord.ButtonStyle.danger, custom_id="prdx:close_ticket")
    async def close_ticket(self, interaction, button):
        if not is_staff_interaction(interaction):
            return await interaction.response.send_message("Закрывать тикеты может только Ticket Staff или администратор.", ephemeral=True)
        channel = interaction.channel
        if channel is None:
            return await interaction.response.send_message("Канал тикета уже удалён.", ephemeral=True)
        t = get_ticket_by_channel(channel.id)
        await interaction.response.send_message("Закрываю тикет…", ephemeral=True)
        try:
            await save_transcript(channel, t)
        except Exception:
            log.exception("Не удалось сохранить транскрипт закрытия")
        if not await delete_ticket_channel(channel, f"Closed by {interaction.user}"):
            return await interaction.followup.send(
                "Не удалось удалить канал: у бота нет права «Управлять каналами» "
                "или канал стоит выше роли бота.", ephemeral=True)
        if t and t["status"] == "open":
            record_ticket_decision(channel.id, "closed_by_staff", interaction.user)
            log_action(interaction.guild.id, "ticket_close", actor=interaction.user, details=f"#{t['number']}")
            try:
                await send_staff_log(interaction.guild, make_log_embed("🔒 Тикет закрыт", discord.Color.dark_gray(),
                    [("Номер", f"#{t['number']}"), ("Кем", f"{interaction.user} (`{interaction.user.id}`)")]))
            except Exception:
                log.exception("Не удалось отправить лог закрытия тикета")
        asyncio.create_task(push_tickets(interaction.guild))

class TicketActionsView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Взять", style=discord.ButtonStyle.secondary, custom_id="prdx:claim")
    async def claim(self, interaction, button):
        if not is_staff_interaction(interaction):
            return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
        t = get_ticket_by_channel(interaction.channel.id)
        if not t or t["status"] != "open":
            return await interaction.response.send_message("Эта заявка уже обработана.", ephemeral=True)
        claim_ticket(interaction.channel.id, interaction.user)
        log_action(interaction.guild.id, "ticket_claim", actor=interaction.user, details=f"#{t['number']}")
        await interaction.response.send_message(f"✅ {interaction.user.mention} взял тикет #{t['number']} в работу.")

    @discord.ui.button(label="Принять", style=discord.ButtonStyle.success, custom_id="prdx:accept")
    async def accept(self, interaction, button):
        if not is_staff_interaction(interaction):
            return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
        t = get_ticket_by_channel(interaction.channel.id)
        if not t or t["status"] != "open":
            return await interaction.response.send_message("Эта заявка уже обработана.", ephemeral=True)
        if t["category"] != "clan":
            return await interaction.response.send_message("Кнопка доступна только для заявок в клан.", ephemeral=True)
        clan_role = interaction.guild.get_role(CLAN_ROLE_ID) if CLAN_ROLE_ID else None
        if clan_role is None:
            return await interaction.response.send_message("Роль клана не настроена (CLAN_ROLE_ID).", ephemeral=True)
        member = interaction.guild.get_member(int(t["owner_id"]))
        if member is None:
            return await interaction.response.send_message("Игрок уже не на сервере.", ephemeral=True)
        channel = interaction.channel
        if channel is None:
            return await interaction.response.send_message("Канал тикета уже удалён.", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            await member.add_roles(clan_role, reason=f"PRDX ticket #{t['number']}")
        except discord.Forbidden:
            return await interaction.followup.send("Не удалось выдать роль клана (нет прав у бота).", ephemeral=True)
        nick_line = await apply_accept_nick(interaction.guild, channel, member, interaction.user, t)
        record_ticket_decision(channel.id, "accepted", interaction.user)
        log_action(interaction.guild.id, "ticket_accept", actor=interaction.user, target=member, details=f"#{t['number']}")
        try:
            await channel.send(f"✅ {member.mention} принят в клан. Решение принял {interaction.user.mention}.{nick_line}")
        except Exception:
            log.exception("Не удалось отправить сообщение о принятии")
        try:
            await send_staff_log(interaction.guild, make_log_embed("✅ Заявка принята", discord.Color.green(),
                [("Номер", f"#{t['number']}"), ("Игрок", f"{member} (`{member.id}`)"),
                 ("Принял", f"{interaction.user} (`{interaction.user.id}`)")]))
        except Exception:
            log.exception("Не удалось отправить лог принятия")
        await asyncio.sleep(2)
        try:
            await save_transcript(channel, t)
        except Exception:
            log.exception("Не удалось сохранить транскрипт принятия")
        if await delete_ticket_channel(channel, "Accepted"):
            await interaction.followup.send("Принято, роль выдана, тикет закрыт.", ephemeral=True)
        else:
            await interaction.followup.send(
                "Принято, роль выдана, но канал не удалось закрыть: проверь право "
                "«Управлять каналами» у бота.", ephemeral=True)
        asyncio.create_task(push_tickets(interaction.guild))

    @discord.ui.button(label="Вызвать на обзвон", style=discord.ButtonStyle.primary, custom_id="prdx:call")
    async def call(self, interaction, button):
        if not is_staff_interaction(interaction):
            return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
        t = get_ticket_by_channel(interaction.channel.id)
        if not t or t["status"] != "open":
            return await interaction.response.send_message("Эта заявка уже обработана.", ephemeral=True)
        if t["category"] != "clan":
            return await interaction.response.send_message("Кнопка доступна только для заявок в клан.", ephemeral=True)
        channels = list(interaction.guild.voice_channels)
        if VOICE_CATEGORY_NAME:
            cat = discord.utils.get(interaction.guild.categories, name=VOICE_CATEGORY_NAME)
            if cat:
                channels = [c for c in channels if c.category_id == cat.id]
        channels = channels[:25]
        if not channels:
            return await interaction.response.send_message("Нет доступных голосовых каналов.", ephemeral=True)
        await interaction.response.send_message(
            "Выберите голосовой канал для обзвона:",
            view=VoiceSelectView(channels, int(t["owner_id"]), t["number"], interaction.channel.id),
            ephemeral=True)

    @discord.ui.button(label="Отклонить", style=discord.ButtonStyle.danger, custom_id="prdx:reject")
    async def reject(self, interaction, button):
        if not is_staff_interaction(interaction):
            return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
        t = get_ticket_by_channel(interaction.channel.id)
        if not t or t["status"] != "open":
            return await interaction.response.send_message("Эта заявка уже обработана.", ephemeral=True)
        if t["category"] != "clan":
            return await interaction.response.send_message("Кнопка доступна только для заявок в клан.", ephemeral=True)
        await interaction.response.send_modal(RejectModal(int(t["owner_id"]), t["number"]))

class VoiceSelectView(discord.ui.View):
    def __init__(self, channels, owner_id, ticket_number, ticket_channel_id):
        super().__init__(timeout=120)
        self.owner_id = owner_id
        self.ticket_number = ticket_number
        self.ticket_channel_id = ticket_channel_id
        options = [discord.SelectOption(label=c.name[:100], value=str(c.id)) for c in channels]
        select = discord.ui.Select(placeholder="Выберите голосовой канал для обзвона", options=options)
        select.callback = self._on_select
        self.add_item(select)

    async def _on_select(self, interaction):
        if not is_staff_interaction(interaction):
            return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
        voice_id = int(interaction.data["values"][0])
        voice = interaction.guild.get_channel(voice_id)
        if voice is None:
            return await interaction.response.send_message("Канал не найден.", ephemeral=True)
        ticket_channel = interaction.guild.get_channel(self.ticket_channel_id)
        if ticket_channel is None:
            return await interaction.response.send_message("Тикет-канал не найден.", ephemeral=True)
        invite_url = None
        try:
            invite = await voice.create_invite(max_age=1800, max_uses=1,
                reason=f"PRDX обзвон тикет #{self.ticket_number}", unique=True)
            invite_url = invite.url
        except Exception:
            log.exception("Ошибка создания инвайта")
        member = interaction.guild.get_member(self.owner_id)
        embed = discord.Embed(title="📞 Вызов на обзвон", color=discord.Color.blurple(),
                              timestamp=discord.utils.utcnow())
        embed.add_field(name="Игрок", value=member.mention if member else f"<@{self.owner_id}>", inline=False)
        embed.add_field(name="Сотрудник", value=interaction.user.mention, inline=False)
        embed.add_field(name="Голосовой канал", value=f"🔊 {voice.name}", inline=False)
        if invite_url:
            embed.add_field(name="Ссылка (открой и зайди в войс)", value=invite_url, inline=False)
            embed.add_field(name="Как зайти в войс", value=f"1. Нажми кнопку ниже\n2. В Discord слева нажми на канал 🔊 {voice.name}", inline=False)
        view = None
        if invite_url:
            view = discord.ui.View()
            view.add_item(discord.ui.Button(label="Открыть Discord",
                                             url=invite_url, style=discord.ButtonStyle.link))
        await ticket_channel.send(
            content=f"{member.mention if member else ''} был вызван на **обзвон** модератором {interaction.user.mention} в канал 🔊 {voice.name}. **Войди в этот канал вручную!**",
            embed=embed, view=view)
        log_action(interaction.guild.id, "ticket_call", actor=interaction.user, target=member,
                   details=f"#{self.ticket_number} → {voice.name}")
        await interaction.response.edit_message(content=f"Обзвон отправлен в {ticket_channel.mention}.", view=None)

class RejectModal(discord.ui.Modal, title="Причина отказа"):
    reason = discord.ui.TextInput(label="Причина отказа", style=discord.TextStyle.paragraph,
                                   required=True, max_length=1000,
                                   placeholder="Опиши причину, игрок получит её в ЛС")

    def __init__(self, owner_id, ticket_number):
        super().__init__(timeout=600)
        self.owner_id = owner_id
        self.ticket_number = ticket_number

    async def on_submit(self, interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        reason = str(self.reason.value).strip()
        member = interaction.guild.get_member(self.owner_id)
        channel = interaction.channel
        if channel is None:
            return await interaction.followup.send("Канал тикета уже удалён.", ephemeral=True)
        try:
            await channel.send(f"❌ Заявка отклонена. Решение принял {interaction.user.mention}.\n**Причина:** {reason}")
        except Exception:
            log.exception("Не удалось отправить сообщение об отказе в канал тикета")
        if member:
            try:
                await member.send(f"Твоя заявка в PARADOX (тикет №{self.ticket_number}) отклонена.\n**Причина:** {reason}")
            except discord.Forbidden:
                pass
            except Exception:
                log.exception("Не удалось отправить ЛС об отказе")
        try:
            await send_staff_log(interaction.guild, make_log_embed("❌ Заявка отклонена", discord.Color.red(),
                [("Номер", f"#{self.ticket_number}"),
                 ("Игрок", f"{member} (`{member.id}`)" if member else "?"),
                 ("Отклонил", f"{interaction.user} (`{interaction.user.id}`)"),
                 ("Причина", reason)]))
        except Exception:
            log.exception("Не удалось отправить лог отказа")
        await asyncio.sleep(2)
        t = get_ticket_by_channel(channel.id)
        try:
            await save_transcript(channel, t or {"number": self.ticket_number})
        except Exception:
            log.exception("Не удалось сохранить транскрипт отказа")
        if await delete_ticket_channel(channel, "Rejected"):
            record_ticket_decision(channel.id, "rejected", interaction.user, reason)
            log_action(interaction.guild.id, "ticket_reject", actor=interaction.user, target=member,
                       details=f"#{self.ticket_number}: {reason[:200]}")
            await interaction.followup.send("Заявка отклонена. Тикет закрыт.", ephemeral=True)
        else:
            record_ticket_decision(channel.id, "rejected", interaction.user, reason)
            log_action(interaction.guild.id, "ticket_reject_failed", actor=interaction.user, target=member,
                       details=f"#{self.ticket_number}: канал не удалён")
            await interaction.followup.send(
                "Заявка отклонена, но канал не удалось закрыть: у бота нет права "
                "«Управлять каналами» или канал стоит выше роли бота.", ephemeral=True)
        asyncio.create_task(push_tickets(interaction.guild))

class TicketCategorySelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Набор в клан", value="clan", description="Анкета и проверка игрока", emoji="⚔️"),
            discord.SelectOption(label="Партнёрство", value="partner", description="Реклама и сотрудничество", emoji="🤝"),
            discord.SelectOption(label="Вопрос по клану", value="question", description="Вопрос руководству", emoji="💬"),
            discord.SelectOption(label="Жалоба на игрока", value="report", description="Сообщить о нарушении", emoji="🛡️"),
            discord.SelectOption(label="Другое обращение", value="other", description="Другие вопросы", emoji="🔧"),
        ]
        super().__init__(placeholder="Выбери категорию обращения…", min_values=1, max_values=1,
                         options=options, custom_id="prdx:category_select")

    async def callback(self, interaction):
        await start_application(interaction, self.values[0])

class TicketPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketCategorySelect())

def build_recruitment_view():
    """Recruitment post as Components V2: banner + mock-style sections as real text."""
    container = discord.ui.Container(accent_colour=discord.Colour.from_rgb(18, 18, 18))
    container.add_item(discord.ui.MediaGallery(
        discord.MediaGalleryItem(media="attachment://paradox_recruitment_banner.jpg")))
    container.add_item(discord.ui.TextDisplay(
        "## ◆ MAIN\n"
        "\u200b\n"
        "**15+** Возраст\u2003\u2003\u2003\u2003\u2003**3K+** Часов Rust\n"
        "**8H+** Онлайн в вайп\u2003**40/40** FC / FFA\n"
        "\u200b\n"
        "\u200b"))
    container.add_item(discord.ui.TextDisplay(
        "## ◇ ОТКРЫТЫЕ РОЛИ\n"
        "\u200b\n"
        "PVP · BUILD · ELECTRIC · INDUSTRIAL\n"
        "\u200b\n"
        "\u200b"))
    container.add_item(discord.ui.TextDisplay(
        "## ✦ ЧТО ТЕБЯ ЖДЁТ\n"
        "\u200b\n"
        "• Организованная игра и координация.\n"
        "• Рейды, защиты и совместные вайпы.\n"
        "• Разбор ошибок и развитие состава.\n"
        "\u200b\n"
        "\u200b"))
    container.add_item(discord.ui.TextDisplay(
        "## ГОТОВ ВСТУПИТЬ?\n"
        "\u200b\n"
        "\u200b\n"
        "Оставь заявку в канале тикетов — мы рассмотрим её.\n"
        "\u200b\n"
        "\u200b\n"
        "\u200b"))
    container.add_item(discord.ui.TextDisplay(
        "-# PARADOX — PLAY TOGETHER. WIN TOGETHER."))
    view = discord.ui.LayoutView()
    view.add_item(container)
    return view

def recruitment_post_matches(message):
    """Match the recruitment post both in legacy embeds and Components V2 form."""
    if any(embed.title in ("PARADOX RECRUITMENT", "FALCONS RECRUITMENT") for embed in message.embeds):
        return True

    legacy_markers = ("falcons_ticket", "falcons_recruitment_banner", "falcons.png",
                      "FALCONS RECRUITMENT", "FALCONS — RECRUITMENT")

    def texts_of(comp):
        texts = []
        content = getattr(comp, "content", None)
        if isinstance(content, str):
            texts.append(content)
        texts.append(str(comp))
        media = getattr(comp, "media", None)
        url = getattr(media, "url", None)
        if isinstance(url, str):
            texts.append(url)
        for item in getattr(comp, "items", None) or []:
            iurl = getattr(getattr(item, "media", None), "url", None)
            if isinstance(iurl, str):
                texts.append(iurl)
            texts.append(str(item))
        return texts

    def walk(components):
        for comp in components or []:
            joined = "\n".join(texts_of(comp))
            if ("paradox_ticket" in joined
                    or "paradox_recruitment_banner" in joined
                    or "PARADOX RECRUITMENT" in joined
                    or any(marker in joined for marker in legacy_markers)):
                return True
            if walk(getattr(comp, "children", None)):
                return True
            if walk(getattr(comp, "items", None)):
                return True
        return False

    return walk(message.components)

async def find_recruitment_message(channel):
    """Limit updates to the existing PARADOX RECRUITMENT post."""
    try:
        async for message in channel.history(limit=100):
            if bot.user and message.author.id != bot.user.id:
                continue
            if recruitment_post_matches(message):
                return message
    except Exception:
        log.exception("Не удалось найти recruitment-сообщение")
    return None


recruitment_layout_refresh_done = False


async def refresh_existing_recruitment_message():
    """Consolidate recruitment posts: keep one Components V2 post, drop the rest."""
    global recruitment_layout_refresh_done
    if recruitment_layout_refresh_done or not GUILD_ID:
        return
    guild = bot.get_guild(GUILD_ID)
    if guild is None:
        return
    file_banner = discord.File("assets/paradox_recruitment_banner.jpg", filename="paradox_recruitment_banner.jpg")
    posts = []
    for channel in guild.text_channels:
        try:
            async for message in channel.history(limit=100):
                if bot.user and message.author.id != bot.user.id:
                    continue
                if recruitment_post_matches(message):
                    posts.append(message)
        except Exception:
            log.exception("Не удалось проверить канал %s", channel.id)
    if not posts:
        recruitment_layout_refresh_done = True
        return
    posts.sort(key=lambda m: m.created_at)
    v2 = [m for m in posts if m.flags.value & (1 << 15)]
    target = v2[-1] if v2 else None
    for message in posts:
        if message is target:
            continue
        try:
            await message.delete()
            log.info("Recruitment duplicate removed: %s", message.id)
        except (discord.Forbidden, discord.HTTPException):
            log.exception("Unable to remove duplicate recruitment post: %s", message.id)
    try:
        if target is not None:
            await target.edit(view=build_recruitment_view(), attachments=[file_banner])
            log.info("Recruitment V2 message updated: %s", target.id)
        else:
            newest = posts[-1]
            await newest.channel.send(view=build_recruitment_view(), file=file_banner)
            log.info("Recruitment post created in channel %s", newest.channel.id)
    except (discord.Forbidden, discord.HTTPException):
        log.exception("Unable to update recruitment message: %s", message.id)
    recruitment_layout_refresh_done = True


ticket_panel_refresh_done = False


def ticket_panel_matches(message):
    """Match the Components V2 ticket panel posted by /setup_tickets."""
    if bot.user and message.author.id != bot.user.id:
        return False

    def walk(components):
        for comp in components or []:
            joined = str(comp)
            media = getattr(comp, "media", None)
            url = getattr(media, "url", None)
            if isinstance(url, str):
                joined += "\n" + url
            for item in getattr(comp, "items", None) or []:
                iurl = getattr(getattr(item, "media", None), "url", None)
                if isinstance(iurl, str):
                    joined += "\n" + iurl
                joined += "\n" + str(item)
            if "Тикет ты можешь открыть" in joined:
                return True
            if walk(getattr(comp, "children", None)):
                return True
            if walk(getattr(comp, "items", None)):
                return True
        return False

    return walk(message.components)


async def refresh_existing_ticket_panel():
    """Re-upload the ticket panel art without creating a duplicate post."""
    global ticket_panel_refresh_done
    if ticket_panel_refresh_done or not GUILD_ID:
        return
    guild = bot.get_guild(GUILD_ID)
    if guild is None:
        return
    panel_file = discord.File("assets/paradox_ticket.png", filename="paradox.png")
    posts = []
    for channel in guild.text_channels:
        try:
            async for message in channel.history(limit=100):
                if ticket_panel_matches(message):
                    posts.append(message)
        except Exception:
            log.exception("Не удалось проверить канал %s", channel.id)
    ticket_panel_refresh_done = True
    if not posts:
        return
    posts.sort(key=lambda m: m.created_at)
    target = posts[-1]
    for message in posts[:-1]:
        log.info("Ticket panel duplicate left untouched: %s (channel %s)",
                 message.id, message.channel.id)
    try:
        await target.edit(view=build_ticket_panel_view(), attachments=[panel_file])
        log.info("Ticket panel updated: %s", target.id)
    except (discord.Forbidden, discord.HTTPException):
        log.exception("Unable to update ticket panel: %s", target.id)


def build_ticket_panel_view():
    view = discord.ui.LayoutView()
    container = discord.ui.Container(accent_colour=discord.Color.blurple())
    container.add_item(discord.ui.MediaGallery(discord.MediaGalleryItem(media="attachment://paradox.png")))
    container.add_item(discord.ui.TextDisplay("## PARADOX — RECRUITMENT"))
    container.add_item(discord.ui.Separator())
    container.add_item(discord.ui.TextDisplay(
        "✓ **15+ лет**\n\n"
        "✓ **3.000 часов**\n\n"
        "✓ **Онлайн от 7 часов**\n\n"
        "✓ **Набить 40 киллов на FC**\n\n"
        "✓ **Наличие опыта игры в клане**\n\n"
        "✓ **Хорошее понимание игры**"))
    container.add_item(discord.ui.Separator())
    container.add_item(discord.ui.TextDisplay("● **Тикет ты можешь открыть по кнопке ниже**"))
    container.add_item(discord.ui.ActionRow(TicketCategorySelect()))
    container.add_item(discord.ui.TextDisplay("||@everyone||"))
    view.add_item(container)
    return view

def parse_self_roles():
    roles = []
    for part in SELF_ROLES.split(";"):
        part = part.strip()
        if not part or ":" not in part:
            continue
        role_id, label = part.split(":", 1)
        role_id, label = role_id.strip(), label.strip()
        if role_id.isascii() and role_id.isdigit() and label:
            roles.append((int(role_id), label[:80]))
    return roles[:25]

def parse_guild_self_roles(guild):
    raw = get_guild_config(guild.id, "self_roles")
    if raw:
        roles = []
        for part in raw.split(";"):
            part = part.strip()
            if not part:
                continue
            role_id, _, label = part.partition(":")
            role_id = role_id.strip()
            if not (role_id.isascii() and role_id.isdigit()):
                continue
            role = guild.get_role(int(role_id))
            if role is None:
                continue
            label = label.strip() or role.name
            roles.append((int(role_id), label[:80]))
        return roles[:25]
    if not GUILD_ID or guild.id == GUILD_ID:
        return [(rid, label) for rid, label in parse_self_roles() if guild.get_role(rid) is not None]
    return []

class SelfRolesView(discord.ui.View):
    def __init__(self, roles):
        super().__init__(timeout=None)
        for role_id, label in roles[:25]:
            self.add_item(discord.ui.Button(label=label[:80],
                custom_id=f"prdx:selfrole:{role_id}",
                style=discord.ButtonStyle.secondary))

async def promote_newcomer(member, chosen):
    if not chosen:
        return None
    guild = member.guild
    newcomer_id = _config_id(guild, "newcomer_role", NEWCOMER_ROLE_ID)
    main_id = _config_id(guild, "main_role", MAIN_ROLE_ID)
    if not newcomer_id or not main_id:
        return None
    newcomer = guild.get_role(newcomer_id)
    main_role = guild.get_role(main_id)
    if newcomer is None or main_role is None or newcomer not in member.roles:
        return None
    try:
        await member.remove_roles(newcomer, reason="PRDX self-roles")
        if main_role not in member.roles:
            await member.add_roles(main_role, reason="PRDX self-roles")
    except (discord.Forbidden, discord.HTTPException):
        log.exception("self-roles: не удалось перевести новичка в main")
        return None
    return main_role.name

async def handle_self_role_button(interaction, custom_id):
    if interaction.guild is None or not isinstance(interaction.user, discord.Member):
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    try:
        role_id = int(custom_id.rsplit(":", 1)[1])
    except (IndexError, ValueError):
        return
    panel = []
    for rid, _ in parse_guild_self_roles(interaction.guild):
        role = interaction.guild.get_role(rid)
        if role is not None:
            panel.append((rid, role))
    if role_id not in {rid for rid, _ in panel}:
        return await interaction.response.send_message("Этой роли нет в панели.", ephemeral=True)
    role = next(r for rid, r in panel if rid == role_id)
    member = interaction.user
    held = {rid for rid, r in panel if r in member.roles}
    try:
        if role in member.roles:
            await member.remove_roles(role, reason="PRDX self-roles")
            held.discard(role_id)
            text = f"Роль {role.mention} снята."
        else:
            await member.add_roles(role, reason="PRDX self-roles")
            others = [r for rid, r in panel if rid != role_id and r in member.roles]
            if others:
                await member.remove_roles(*others, reason="PRDX self-roles: только одна роль")
            held = {role_id}
            text = f"Роль {role.mention} выдана."
    except (discord.Forbidden, discord.HTTPException):
        log.exception("self-roles: не удалось изменить роль %s", role_id)
        return await interaction.response.send_message("Не удалось изменить роль (права бота).", ephemeral=True)
    await promote_newcomer(member, held)
    await interaction.response.send_message(text, ephemeral=True)

@bot.event
async def on_interaction(interaction):
    if interaction.type is not discord.InteractionType.component:
        return
    data = interaction.data or {}
    custom_id = str(data.get("custom_id") or "")
    if custom_id.startswith(("prdx:selfrole:", "flcn:selfrole:")):
        return await handle_self_role_button(interaction, custom_id)
    if custom_id not in ("prdx:selfroles", "flcn:selfroles"):
        return
    if interaction.guild is None or not isinstance(interaction.user, discord.Member):
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    member = interaction.user
    chosen = set()
    for v in data.get("values") or []:
        if str(v).isdigit():
            chosen.add(int(v))
    added, removed = [], []
    for role_id, _ in parse_guild_self_roles(interaction.guild):
        role = interaction.guild.get_role(role_id)
        if role is None:
            continue
        try:
            if role_id in chosen and role not in member.roles:
                await member.add_roles(role, reason="PRDX self-roles")
                added.append(role.name)
            elif role_id not in chosen and role in member.roles:
                await member.remove_roles(role, reason="PRDX self-roles")
                removed.append(role.name)
        except (discord.Forbidden, discord.HTTPException):
            log.exception("self-roles: не удалось изменить роль %s", role_id)
    await promote_newcomer(member, chosen)
    parts = []
    if added:
        parts.append("выдано: " + ", ".join(added))
    if removed:
        parts.append("снято: " + ", ".join(removed))
    await interaction.response.send_message(
        "Готово. " + ("; ".join(parts) if parts else "Изменений нет."), ephemeral=True)

WIPE_TZ = datetime.timezone(datetime.timedelta(hours=3))

WIPE_EMBED_LIST_LIMIT = 20
WIPE_STATUS_LABELS = (("accepted", "✅ Принял"), ("declined", "❌ Не смогу"), ("late", "🕒 Опоздаю"))

def _wipe_grouped_responses(event_id):
    with _db() as conn:
        rows = conn.execute("SELECT user_id,status,reason FROM wipe_responses WHERE event_id=? ORDER BY user_id",
                            (event_id,)).fetchall()
    groups = {"accepted": [], "declined": [], "late": []}
    for row in rows:
        groups.setdefault(row["status"], []).append(row)
    return groups

def _wipe_member_ids(guild):
    return {str(m.id) for m in guild.members} if guild is not None else None

def _wipe_current_rows(rows, present):
    if present is None:
        return rows
    return [row for row in rows if str(row["user_id"]) in present]

def wipe_embed(event_id):
    with _db() as conn:
        event = conn.execute("SELECT * FROM wipe_events WHERE id=?", (event_id,)).fetchone()
    if not event:
        return discord.Embed(title="Wipe announcement", description="Event unavailable.")
    guild = bot.get_guild(int(event["guild_id"]))
    present = _wipe_member_ids(guild)
    embed = discord.Embed(title="📝 " + event["title"], description=event["description"], color=discord.Color.orange())
    ts = int(event["wipe_at"])
    embed.add_field(name="📅 Дата и время", value=f"<t:{ts}:F> (<t:{ts}:R>)", inline=False)
    embed.add_field(name="🗺️ Сервер", value=event["server_name"] or "—", inline=False)
    groups = _wipe_grouped_responses(event_id)
    for key, label in WIPE_STATUS_LABELS:
        rows = _wipe_current_rows(groups[key], present)
        names = [f"<@{row['user_id']}>" for row in rows[:WIPE_EMBED_LIST_LIMIT]]
        value = "\n".join(names) or "—"
        if len(rows) > WIPE_EMBED_LIST_LIMIT:
            value += f"\n…и ещё {len(rows) - WIPE_EMBED_LIST_LIMIT}"
        embed.add_field(name=f"{label} ({len(rows)})", value=value, inline=False)
    image_url = event["image_url"] if "image_url" in event.keys() else None
    if image_url:
        embed.set_image(url=image_url)
    return embed

async def set_wipe_response(interaction, event_id, status, reason=""):
    with _db() as conn:
        event = conn.execute("SELECT guild_id FROM wipe_events WHERE id=?", (event_id,)).fetchone()
        if not event:
            return await interaction.response.send_message("Это объявление больше недоступно.", ephemeral=True)
        conn.execute("INSERT INTO wipe_responses(event_id,user_id,status,reason) VALUES(?,?,?,?) "
                     "ON CONFLICT(event_id,user_id) DO UPDATE SET status=excluded.status,reason=excluded.reason",
                     (event_id, str(interaction.user.id), status, reason[:500]))
    await interaction.response.edit_message(embed=wipe_embed(event_id), view=WipeResponseView(event_id))

class WipeReasonModal(discord.ui.Modal):
    def __init__(self, event_id, status):
        title = "Почему не сможешь?" if status == "declined" else "Почему опоздаешь?"
        super().__init__(title=title)
        self.event_id = event_id
        self.status = status
        self.reason = discord.ui.TextInput(label="Причина", required=True, max_length=500,
                                           style=discord.TextStyle.paragraph,
                                           placeholder="Напиши коротко, почему")
        self.add_item(self.reason)

    async def on_submit(self, interaction):
        with _db() as conn:
            conn.execute("INSERT INTO wipe_responses(event_id,user_id,status,reason) VALUES(?,?,?,?) "
                         "ON CONFLICT(event_id,user_id) DO UPDATE SET status=excluded.status,reason=excluded.reason",
                         (self.event_id, str(interaction.user.id), self.status, str(self.reason.value).strip()))
            event = conn.execute("SELECT channel_id,message_id FROM wipe_events WHERE id=?", (self.event_id,)).fetchone()
        await interaction.response.defer(ephemeral=True, thinking=True)
        if event and event["message_id"]:
            channel = bot.get_channel(int(event["channel_id"]))
            if channel:
                try:
                    message = await channel.fetch_message(int(event["message_id"]))
                    await message.edit(embed=wipe_embed(self.event_id), view=WipeResponseView(self.event_id))
                except discord.HTTPException:
                    log.exception("Failed to update wipe response message")
        await interaction.followup.send("Ответ и причина сохранены.", ephemeral=True)

def _wipe_field_value(lines, limit=950):
    if not lines:
        return "—"
    value = ""
    for index, line in enumerate(lines):
        candidate = line if not value else value + "\n" + line
        if len(candidate) > limit:
            return value + f"\n…и ещё {len(lines) - index}"
        value = candidate
    return value

def wipe_reasons_embed(event_id):
    with _db() as conn:
        event = conn.execute("SELECT * FROM wipe_events WHERE id=?", (event_id,)).fetchone()
        rows = conn.execute("SELECT user_id,status,reason FROM wipe_responses WHERE event_id=? ORDER BY user_id",
                            (event_id,)).fetchall()
    embed = discord.Embed(title="📋 Причины ответов", color=discord.Color.blurple())
    if not event:
        embed.description = "Это объявление больше недоступно."
        return embed
    embed.description = discord.utils.escape_mentions(discord.utils.escape_markdown(event["title"]))
    present = _wipe_member_ids(bot.get_guild(int(event["guild_id"])))
    for key, label in (("declined", "❌ Не смогу"), ("late", "🕒 Опоздаю")):
        lines = []
        for row in _wipe_current_rows(rows, present):
            if row["status"] != key:
                continue
            reason = (row["reason"] or "").strip()
            reason = discord.utils.escape_mentions(discord.utils.escape_markdown(reason))[:300]
            lines.append(f"<@{row['user_id']}> — {reason}" if reason else f"<@{row['user_id']}> — без причины")
        embed.add_field(name=f"{label} ({len(lines)})", value=_wipe_field_value(lines), inline=False)
    return embed

class WipeResponseView(discord.ui.View):
    def __init__(self, event_id, prefix="prdx"):
        super().__init__(timeout=None)
        self.event_id = event_id
        for label, status, style in (("✅ Принял", "accepted", discord.ButtonStyle.success),
                                     ("❌ Не смогу", "declined", discord.ButtonStyle.danger),
                                     ("🕒 Опоздаю", "late", discord.ButtonStyle.primary)):
            button = discord.ui.Button(label=label, style=style, custom_id=f"{prefix}:wipe:{event_id}:{status}")
            button.callback = self._callback(status)
            self.add_item(button)
        reasons = discord.ui.Button(label="📋 Причины", style=discord.ButtonStyle.secondary,
                                    custom_id=f"{prefix}:wipe:{event_id}:reasons")
        reasons.callback = self._reasons_callback
        self.add_item(reasons)

    def _callback(self, status):
        async def callback(interaction):
            if status == "accepted":
                await set_wipe_response(interaction, self.event_id, status)
                return
            await interaction.response.send_modal(WipeReasonModal(self.event_id, status))
        return callback

    async def _reasons_callback(self, interaction):
        await interaction.response.send_message(embed=wipe_reasons_embed(self.event_id), ephemeral=True)

def _wipe_mention_payload(guild, mention_mode):
    mode = str(mention_mode or "main").strip()
    if mode.lower() in ("none", "нет", "-", "0"):
        return None, discord.AllowedMentions.none()
    if mode.lower() in ("everyone", "all", "@everyone", "@all", "все"):
        return "@everyone", discord.AllowedMentions(everyone=True)
    name = mode.lower().lstrip("@")
    role = None
    if name in ("main", "main role", "основная"):
        if MAIN_ROLE_ID:
            role = guild.get_role(MAIN_ROLE_ID)
        if role is None:
            role = discord.utils.find(lambda r: r.name.lower() == "main", guild.roles)
    else:
        role = discord.utils.find(lambda r: r.name.lower() == name, guild.roles)
    if role:
        return role.mention, discord.AllowedMentions(roles=[role])
    return "@everyone", discord.AllowedMentions(everyone=True)

def _wipe_main_role(guild):
    role_id = _config_id(guild, "main_role", MAIN_ROLE_ID)
    role = guild.get_role(role_id) if role_id else None
    if role is None:
        role = discord.utils.find(lambda r: r.name.casefold() == "main", guild.roles)
    return role

def _wipe_responded_ids(event_id):
    with _db() as conn:
        rows = conn.execute("SELECT user_id FROM wipe_responses WHERE event_id=?", (event_id,)).fetchall()
    return {row["user_id"] for row in rows}

async def _wipe_dm_targets(guild, event_id):
    role = _wipe_main_role(guild)
    if role is None:
        log.warning("wipe DM: роль main не найдена (guild=%s)", guild.id)
        return []
    if not role.members:
        try:
            await fetch_members_via_gateway(guild)
        except Exception:
            log.exception("wipe DM: не удалось загрузить участников")
    responded = _wipe_responded_ids(event_id)
    return [m for m in role.members if not m.bot and str(m.id) not in responded]

def _wipe_dm_text(event, message, reminder=False):
    ts = int(event["wipe_at"])
    lines = [
        "⏰ Напоминание: ты ещё не ответил на вайп." if reminder else "📝 Опубликован вайп.",
        f"**{discord.utils.escape_markdown(event['title'])}**",
        f"📅 <t:{ts}:F> (<t:{ts}:R>)",
    ]
    if event["server_name"]:
        lines.append(f"🗺️ {event['server_name']}")
    lines.append("Ответь, пожалуйста, кнопкой в объявлении (✅ Принял / ❌ Не смогу / 🕒 Опоздаю).")
    lines.append(f"Объявление: {message.jump_url}")
    return "\n".join(lines)

def _wipe_dm_failed_ids(event_id):
    with _db() as conn:
        rows = conn.execute("SELECT user_id FROM wipe_dm_failures WHERE event_id=?", (event_id,)).fetchall()
    return {row["user_id"] for row in rows}

def _mark_wipe_dm_failed(event_id, user_id, reason=""):
    with _db() as conn:
        conn.execute("INSERT INTO wipe_dm_failures(event_id,user_id,reason,created_at) VALUES(?,?,?,?) "
                     "ON CONFLICT(event_id,user_id) DO UPDATE SET reason=excluded.reason,created_at=excluded.created_at",
                     (event_id, str(user_id), (reason or "")[:200], int(time.time())))

async def _log_wipe_blocked(guild, event_id, members):
    ids = ", ".join(str(m.id) for m in members)
    log.warning("wipe DM: event=%s ЛС не доставлены (заблокировали бота или закрыли ЛС): %s", event_id, ids)
    try:
        lines = [f"<@{m.id}>" for m in members[:40]]
        if len(members) > 40:
            lines.append(f"…и ещё {len(members) - 40}")
        embed = make_log_embed(
            "🛑 Не смог отправить ЛС по вайпу",
            discord.Color.red(),
            [("Вайп", f"event {event_id}"),
             ("Заблокировали бота / закрыли ЛС", "\n".join(lines))],
        )
        await send_staff_log(guild, embed)
    except Exception:
        log.exception("wipe DM: не удалось записать лог блокировок (event=%s)", event_id)

async def dm_wipe_event(guild, event_id, message, reminder=False):
    try:
        with _db() as conn:
            event = conn.execute("SELECT * FROM wipe_events WHERE id=?", (event_id,)).fetchone()
        if not event:
            return
        targets = await _wipe_dm_targets(guild, event_id)
        failed_ids = _wipe_dm_failed_ids(event_id)
        targets = [m for m in targets if str(m.id) not in failed_ids]
        if not targets:
            log.info("wipe DM: некого оповещать (event=%s)", event_id)
            return
        text = _wipe_dm_text(event, message, reminder)
        sent = failed = 0
        blocked = []
        for member in targets:
            try:
                await member.send(text)
                sent += 1
            except discord.Forbidden:
                failed += 1
                _mark_wipe_dm_failed(event_id, member.id, "forbidden")
                blocked.append(member)
            except discord.HTTPException:
                failed += 1
            await asyncio.sleep(2.0)
        log.info("wipe DM: event=%s reminder=%s отправлено=%s не дошло=%s",
                 event_id, reminder, sent, failed)
        if blocked:
            await _log_wipe_blocked(guild, event_id, blocked)
    except Exception:
        log.exception("wipe DM: задача упала (event=%s)", event_id)

def _stop_wipe_reminders(event_id):
    with _db() as conn:
        conn.execute("UPDATE wipe_events SET reminder_at=NULL, reminder_sent=1 WHERE id=?", (event_id,))

async def refresh_wipe_messages(guild_id=None):
    await bot.wait_until_ready()
    now = int(time.time())
    query = "SELECT id,channel_id,message_id,wipe_at FROM wipe_events WHERE message_id IS NOT NULL"
    params = ()
    if guild_id is not None:
        query += " AND guild_id=?"
        params = (str(guild_id),)
    with _db() as conn:
        rows = conn.execute(query, params).fetchall()
    for row in rows:
        if int(row["wipe_at"]) < now - 7 * 24 * 3600:
            continue
        channel = bot.get_channel(int(row["channel_id"]))
        if channel is None:
            continue
        try:
            message = await channel.fetch_message(int(row["message_id"]))
            await message.edit(embed=wipe_embed(row["id"]), view=WipeResponseView(row["id"]))
        except (discord.NotFound, discord.Forbidden):
            continue
        except discord.HTTPException:
            log.warning("refresh_wipe: не удалось обновить сообщение event=%s", row["id"])
        await asyncio.sleep(1.0)

@tasks.loop(minutes=5)
async def wipe_dm_reminder_loop():
    now = int(time.time())
    with _db() as conn:
        events = conn.execute(
            "SELECT * FROM wipe_events WHERE reminder_at IS NOT NULL "
            "AND reminder_at<=? AND message_id IS NOT NULL", (now,)).fetchall()
    for event in events:
        event_id = event["id"]
        try:
            if int(event["wipe_at"]) <= now:
                _stop_wipe_reminders(event_id)
                continue
            guild = bot.get_guild(int(event["guild_id"]))
            if guild is None:
                _stop_wipe_reminders(event_id)
                continue
            channel = guild.get_channel(int(event["channel_id"]))
            if channel is None:
                _stop_wipe_reminders(event_id)
                continue
            message = await channel.fetch_message(int(event["message_id"]))
            await dm_wipe_event(guild, event_id, message, reminder=True)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            log.warning("wipe DM reminder: не удалось обработать event=%s", event_id)
        except Exception:
            log.exception("wipe DM reminder failed (event=%s)", event_id)
        finally:
            if int(event["wipe_at"]) <= now:
                _stop_wipe_reminders(event_id)
            else:
                with _db() as conn:
                    conn.execute("UPDATE wipe_events SET reminder_at=? WHERE id=?",
                                 (now + 24 * 3600, event_id))

@wipe_dm_reminder_loop.before_loop
async def before_wipe_dm_reminder():
    await bot.wait_until_ready()

async def publish_wipe(guild, channel, title, description, wipe_at, server_name="", ask_for_reason=False, actor_id=None,
                       mention_mode=None, image_url=None):
    image_url = (image_url or WIPE_IMAGE_URL).strip() or None
    with _db() as conn:
        cur = conn.execute("INSERT INTO wipe_events(guild_id,channel_id,title,description,wipe_at,server_name,ask_for_reason,created_by,created_at,image_url,mention_mode) "
                            "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                            (str(guild.id), str(channel.id), title, description, wipe_at, server_name, int(ask_for_reason), str(actor_id or ""), int(time.time()),
                             (image_url or None), (str(mention_mode).strip() if mention_mode else None)))
        event_id = cur.lastrowid
        conn.execute("UPDATE wipe_events SET reminder_at=? WHERE id=?",
                     (int(time.time()) + 24 * 3600, event_id))
    view = WipeResponseView(event_id)
    content, allowed = _wipe_mention_payload(guild, mention_mode)
    try:
        message = await channel.send(content=content, embed=wipe_embed(event_id), view=view, allowed_mentions=allowed)
    except Exception:
        with _db() as conn:
            conn.execute("DELETE FROM wipe_responses WHERE event_id=?", (event_id,))
            conn.execute("DELETE FROM wipe_events WHERE id=?", (event_id,))
        raise
    with _db() as conn:
        conn.execute("UPDATE wipe_events SET message_id=? WHERE id=?", (str(message.id), event_id))
    asyncio.create_task(dm_wipe_event(guild, event_id, message))
    return message

@bot.tree.command(name="wipe", description="Опубликовать объявление о вайпе")
@app_commands.describe(title="Заголовок", description="Описание", date="Дата DD.MM.YYYY", time="Время HH:MM, Москва",
                       server="Название Rust-сервера", channel="Канал объявления", ask_for_reason="Добавить кнопку для комментария",
                       mention="Кого тегать: main (роль) / everyone / нет", image="Фото для объявления (прикрепи картинку)")
async def wipe_command(interaction: discord.Interaction, title: str, description: str, date: str, time: str,
                       server: str = "", channel: discord.TextChannel = None, ask_for_reason: bool = False,
                       mention: str = "main", image: discord.Attachment = None):
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message("Недостаточно прав: нужна роль стаффа или права управления сервером.", ephemeral=True)
    try:
        when = datetime.datetime.strptime(f"{date} {time}", "%d.%m.%Y %H:%M").replace(tzinfo=WIPE_TZ)
    except ValueError:
        return await interaction.response.send_message("Дата/время должны быть в формате DD.MM.YYYY и HH:MM.", ephemeral=True)
    if not title.strip() or len(title) > 256 or not description.strip() or len(description) > 3500 or len(server) > 100:
        return await interaction.response.send_message("Проверь длину заголовка, описания и названия сервера.", ephemeral=True)
    channel = channel or interaction.channel
    if not isinstance(channel, discord.TextChannel):
        return await interaction.response.send_message("Выбери текстовый канал.", ephemeral=True)
    image_url = None
    if image is not None:
        ct = (image.content_type or "").lower()
        if not ct.startswith("image/"):
            return await interaction.response.send_message("Прикрепи файл-картинку (jpg/png/webp/gif).", ephemeral=True)
        image_url = image.url
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        await publish_wipe(interaction.guild, channel, title.strip(), description.strip(), int(when.timestamp()), server.strip(), ask_for_reason, interaction.user.id,
                           mention_mode=mention, image_url=image_url)
    except discord.Forbidden:
        return await interaction.followup.send("У бота нет прав отправлять сообщения или встраивать ссылки в выбранном канале.", ephemeral=True)
    except discord.HTTPException:
        log.exception("Failed to publish wipe announcement")
        return await interaction.followup.send("Discord не принял объявление. Проверь текст и попробуй ещё раз.", ephemeral=True)
    await interaction.followup.send(f"Объявление о вайпе опубликовано в {channel.mention}.", ephemeral=True)

@bot.tree.command(name="wipe_news", description="Опубликовать новость о вайпе: пинги в канал и рассылка в ЛС")
@app_commands.describe(text="Текст новости", channel="Канал (по умолчанию текущий)", image="Картинка (необязательно)")
async def wipe_news_command(interaction: discord.Interaction, text: str, channel: discord.TextChannel = None,
                            image: discord.Attachment = None):
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message(
            "Недостаточно прав: нужна роль стаффа или права управления сервером.", ephemeral=True)
    text = text.strip()
    if not text or len(text) > 3500:
        return await interaction.response.send_message("Текст новости пустой или длиннее 3500 символов.", ephemeral=True)
    channel = channel or interaction.channel
    if not isinstance(channel, discord.TextChannel):
        return await interaction.response.send_message("Выбери текстовый канал.", ephemeral=True)
    image_url = None
    if image is not None:
        if not (image.content_type or "").lower().startswith("image/"):
            return await interaction.response.send_message("Прикрепи файл-картинку (jpg/png/webp/gif).", ephemeral=True)
        image_url = image.url
    await interaction.response.defer(ephemeral=True, thinking=True)
    embed = discord.Embed(title="📰 WIPE NEWS", description=text,
                          color=discord.Color.from_rgb(220, 38, 38), timestamp=discord.utils.utcnow())
    if image_url:
        embed.set_image(url=image_url)
    embed.set_footer(text=f"Опубликовал {interaction.user.display_name}")
    try:
        news = await channel.send(embed=embed)
    except discord.Forbidden:
        return await interaction.followup.send("У бота нет прав писать в этот канал.", ephemeral=True)
    except discord.HTTPException:
        log.exception("WIPE NEWS: не удалось опубликовать новость")
        return await interaction.followup.send("Discord не принял сообщение. Попробуй ещё раз.", ephemeral=True)
    asyncio.create_task(_wipe_news_pings_and_dms(interaction.guild, channel, news, text))
    await interaction.followup.send(f"📰 WIPE NEWS опубликована в {channel.mention}. Пинги 3× и рассылка в ЛС пошли.", ephemeral=True)


async def _wipe_news_pings_and_dms(guild, channel, news, text):
    try:
        clan_role_id = _config_id(guild, "clan_role", CLAN_ROLE_ID)
        clan_role = guild.get_role(clan_role_id) if clan_role_id else None
        if clan_role is None:
            clan_role = discord.utils.find(lambda r: r.name.casefold() == "clan", guild.roles)
        ping_mention = clan_role.mention if clan_role is not None else "@everyone"
        for i in range(3):
            if i:
                await asyncio.sleep(60)
            try:
                await channel.send(f"🚨 {ping_mention} **WIPE NEWS** — {news.jump_url}",
                                   allowed_mentions=discord.AllowedMentions(everyone=True, roles=True))
                log.info("WIPE NEWS: пинг %s/3 отправлен (%s), guild %s", i + 1, ping_mention, guild.id)
            except discord.HTTPException as e:
                if e.status == 429:
                    log.warning("WIPE NEWS: пинги остановлены (rate limit), guild %s", guild.id)
                else:
                    log.exception("WIPE NEWS: пинг не отправлен")
                break
        candidates = []
        if clan_role is not None:
            for m in guild.members:
                if m.bot or clan_role not in m.roles:
                    continue
                if m.status in (discord.Status.offline, discord.Status.invisible):
                    continue
                if m.voice is not None:
                    continue
                candidates.append(m)
        log.info("WIPE NEWS: ЛС-кандидатов %s, guild %s", len(candidates), guild.id)
        dm_text = f"📰 **WIPE NEWS**\n{text}\n\n{news.jump_url}"[:2000]
        sent = 0
        for idx, member in enumerate(candidates):
            if idx:
                await asyncio.sleep(15)
            try:
                await member.send(dm_text)
                sent += 1
            except discord.Forbidden:
                log.info("WIPE NEWS: ЛС закрыты у %s", member.id)
            except discord.HTTPException as e:
                if e.status == 429:
                    log.warning("WIPE NEWS: rate limit на ЛС, пауза 60 сек")
                    await asyncio.sleep(60)
                    try:
                        await member.send(dm_text)
                        sent += 1
                    except Exception:
                        log.exception("WIPE NEWS: ЛС не отправлено")
                else:
                    log.exception("WIPE NEWS: ЛС не отправлено")
            except Exception:
                log.exception("WIPE NEWS: ЛС не отправлено")
        log.info("WIPE NEWS: ЛС отправлено %s из %s, guild %s", sent, len(candidates), guild.id)
    except Exception:
        log.exception("WIPE NEWS: непредвиденная ошибка")

@bot.tree.command(name="falcons_stats", description="Обновить счётчики сервера")
async def paradox_stats(interaction):
    if interaction.guild is None:
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    if not interaction.user.guild_permissions.manage_guild:
        return await interaction.response.send_message("Нужно право «Управлять сервером».", ephemeral=True)
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        await refresh(interaction.guild)
        await interaction.followup.send("Статистика, staff и тикеты обновлены.", ephemeral=True)
    except Exception:
        log.exception("Manual refresh failed")
        await interaction.followup.send("Ошибка. Смотри логи.", ephemeral=True)

@bot.tree.command(name="clan_sync", description="Проверить клан-роли и вернуть ники ушедшим из приватки")
async def clan_sync_cmd(interaction):
    if interaction.guild is None:
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    if not has_staff_perms(interaction.user):
        return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
    await interaction.response.defer(ephemeral=True, thinking=True)
    result = await run_clan_role_sync()
    if result is None:
        return await interaction.followup.send("Не удалось проверить: нет приватки или роли. Смотри логи.", ephemeral=True)
    await interaction.followup.send(
        f"С ролью без приватки: {result['checked']}. Снято ролей: {result['removed']}. "
        f"Возвращено ников: {result['restored']}. Синхронизировано приватка->паблик: {result['synced']}.",
        ephemeral=True)

@bot.tree.command(name="players_update", description="Обновить список игроков и ролей в канале Players PRDX")
async def players_update_cmd(interaction):
    if interaction.guild is None:
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    if not has_staff_perms(interaction.user):
        return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
    await interaction.response.defer(ephemeral=True, thinking=True)
    result = await update_players_roster()
    if result is None:
        return await interaction.followup.send("Не удалось обновить: нет приватки или канала. Смотри логи.", ephemeral=True)
    await interaction.followup.send(
        f"Список игроков обновлён: {result['players']}. Сообщение: {result['message_id']}.",
        ephemeral=True)

@bot.tree.command(name="nick_migrate", description="Заменить префикс FLCN на PRDX в никах участников")
@app_commands.describe(apply="True — реально менять ники, False — только показать список")
async def nick_migrate_cmd(interaction, apply: bool = False):
    if interaction.guild is None:
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    if not interaction.user.guild_permissions.manage_guild:
        return await interaction.response.send_message("Нужны права «Управлять сервером».", ephemeral=True)
    if NICK_MIGRATION["running"]:
        return await interaction.response.send_message(
            f"Миграция уже идёт: {NICK_MIGRATION['changed']}/{NICK_MIGRATION['total']}.", ephemeral=True)
    await interaction.response.defer(ephemeral=True, thinking=True)
    asyncio.create_task(migrate_legacy_nicks(dry_run=not apply))
    mode = "запущена" if apply else "запущена в режиме проверки (без изменений)"
    await interaction.followup.send(
        f"Миграция ников {mode}. Прогресс смотри в логах или через /nick_migrate повторно.", ephemeral=True)

@bot.tree.command(name="player", description="Пробить Rust-игрока по Steam ID, ссылке или @упоминанию")
@app_commands.describe(identifier="Steam ID, vanity URL или Discord-упоминание игрока")
async def player_lookup(interaction, identifier: str):
    now = time.monotonic()
    last = _player_last_use.get(interaction.user.id, 0)
    if now - last < PLAYER_COOLDOWN_SECONDS:
        wait = int(PLAYER_COOLDOWN_SECONDS - (now - last)) + 1
        return await interaction.response.send_message(f"Подожди {wait} сек.", ephemeral=True)
    _player_last_use[interaction.user.id] = now
    await interaction.response.defer(thinking=True)
    steam_id, err, discord_user_id = await resolve_steam_input(identifier, interaction.guild)
    if err:
        return await interaction.followup.send(err, ephemeral=True)
    summary, summary_err = await steam_get_summary(steam_id)
    if summary_err:
        return await interaction.followup.send(steam_error_text(summary_err), ephemeral=True)
    try:
        visibility = int(summary.get("communityvisibilitystate") or 0)
    except (TypeError, ValueError):
        visibility = 0
    rust_game = None
    rust_err = None
    if visibility != 3:
        rust_err = "profile_private"
    else:
        rust_game = _steam_cache_get(steam_id)
        if rust_game is None:
            rust_game, rust_err = await steam_get_rust(steam_id)
            if rust_game is not None:
                _steam_cache_set(steam_id, rust_game)
    persona = clean_nick_part(summary.get("personaname")) or "Неизвестный"
    avatar = str(summary.get("avatarfull") or summary.get("avatarmedium") or "")
    profile_url = str(summary.get("profileurl") or f"https://steamcommunity.com/profiles/{steam_id}")
    record_steam_identity(steam_id, persona, avatar)
    try:
        persona_state = int(summary.get("personastate") or 0)
    except (TypeError, ValueError):
        persona_state = 0
    try:
        created = int(summary.get("timecreated") or 0)
    except (TypeError, ValueError):
        created = 0
    embed = discord.Embed(title=persona, url=profile_url, color=0x57F287,
                          timestamp=discord.utils.utcnow())
    if avatar:
        embed.set_thumbnail(url=avatar)
    embed.add_field(name="Steam ID", value=f"`{steam_id}`", inline=True)
    embed.add_field(
        name="Steam",
        value=(f"[Профиль]({profile_url})\n"
               f"{'открыт' if visibility == 3 else 'скрыт'} • "
               f"{STEAM_STATUS_LABELS.get(persona_state, 'неизвестно')}"),
        inline=True)
    if created:
        embed.add_field(name="Аккаунт",
                        value=f"с {format_date_ru(created)}\n({format_relative_ru(created)})",
                        inline=True)
    if rust_game:
        lines = [f"**{format_hours_ru(rust_game.get('playtime_forever'))}** всего"]
        two_weeks = int(rust_game.get("playtime_2weeks") or 0)
        last_played = int(rust_game.get("rtime_last_played") or 0)
        if two_weeks:
            lines.append(f"{format_hours_ru(two_weeks)} за 2 недели")
        if last_played:
            lines.append(f"Последний запуск: {format_relative_ru(last_played)}")
        embed.add_field(name="Rust", value="\n".join(lines), inline=True)
    elif rust_err == "profile_private":
        embed.add_field(name="Rust", value="Скрыто (профиль приватный)", inline=True)
    elif rust_err == "hidden":
        embed.add_field(name="Rust", value="Скрыто (детали игр закрыты)", inline=True)
    elif rust_err == "no_rust":
        embed.add_field(name="Rust", value="Rust не найден", inline=True)
    else:
        embed.add_field(name="Rust", value="Нет данных", inline=True)
    profile = get_member_profile_by_steam_id(steam_id)
    member = None
    if discord_user_id and interaction.guild:
        member = interaction.guild.get_member(int(discord_user_id))
    if profile and member is None and interaction.guild:
        member = interaction.guild.get_member(int(profile.get("user_id") or 0))
    if profile or member:
        lines = []
        if profile:
            if profile.get("steam_nick"):
                lines.append(f"Steam-ник: **{discord.utils.escape_markdown(clean_nick_part(profile['steam_nick']))}**")
            if profile.get("real_name"):
                lines.append(f"Имя: {discord.utils.escape_markdown(clean_nick_part(profile['real_name']))}")
        if member is not None:
            lines.append(f"Discord: {member.mention}")
            role_names = [r.name for r in member.roles if not r.is_default() and not r.managed]
            if role_names:
                lines.append("Роли: " + ", ".join(role_names[:6]))
        if lines:
            embed.add_field(name="PRDX", value="\n".join(lines)[:1000], inline=False)
    past = steam_past_names(steam_id, persona)
    if past:
        past_value = "\n".join(
            f"• **{discord.utils.escape_markdown(name)}** — {format_relative_ru(ts)}"
            for name, ts in past)
    else:
        past_value = "Пока пусто — история копится с этого запроса."
    embed.add_field(name="Past Names", value=past_value[:1000], inline=False)
    embed.set_footer(
        text="PARADOX • часы по Steam, не серверные" if rust_game else "PARADOX • Steam",
        icon_url=avatar or None)
    await interaction.followup.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())

@bot.tree.command(name="setup_server", description="Настроить роли и каналы бота для этого сервера")
@app_commands.describe(staff_role="Роль Ticket Staff этого сервера",
                       clan_role="Роль клана (для счётчика «Клан»)",
                       newcomer_role="Роль новичка (выдаётся при входе на сервер)",
                       main_role="Основная роль (выдаётся новичку после выбора само-роли)",
                       welcome_channel="Канал приветствий",
                       goodbye_channel="Канал прощаний",
                       transcript_channel="Канал для транскриптов тикетов",
                       log_channel="Канал для логов стаффа",
                       meeting_channel="Канал для пингов собрания")
async def setup_server(interaction,
                       staff_role: discord.Role = None,
                       clan_role: discord.Role = None,
                       newcomer_role: discord.Role = None,
                       main_role: discord.Role = None,
                       welcome_channel: discord.TextChannel = None,
                       goodbye_channel: discord.TextChannel = None,
                       transcript_channel: discord.TextChannel = None,
                       log_channel: discord.TextChannel = None,
                       meeting_channel: discord.TextChannel = None):
    if interaction.guild is None:
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    if not has_staff_perms(interaction.user):
        return await interaction.response.send_message("Нужны права стаффа (или «Управлять сервером»).", ephemeral=True)
    mapping = [("staff_role", staff_role), ("clan_role", clan_role),
               ("newcomer_role", newcomer_role), ("main_role", main_role),
               ("welcome_channel", welcome_channel), ("goodbye_channel", goodbye_channel),
               ("transcript_channel", transcript_channel), ("log_channel", log_channel),
               ("meeting_channel", meeting_channel)]
    saved = []
    for key, value in mapping:
        if value is not None:
            set_guild_config(interaction.guild.id, key, str(value.id))
            saved.append(key)
    current = _current_guild_config(interaction.guild)
    lines = []
    for key, label in (("staff_role", "Стафф-роль"), ("clan_role", "Клан-роль"),
                       ("newcomer_role", "Роль новичка"), ("main_role", "MAIN-роль"),
                       ("welcome_channel", "Приветствия"), ("goodbye_channel", "Прощания"),
                       ("transcript_channel", "Транскрипты"), ("log_channel", "Логи"),
                       ("meeting_channel", "Собрание")):
        lines.append(f"**{label}:** {current.get(key) or '— (не задано)'}")
    lines.append(f"**Само-роли:** {len(parse_guild_self_roles(interaction.guild))} шт. (добавить: /selfrole_add)")
    if saved:
        lines.append("")
        lines.append(f"Обновлено: {', '.join(saved)}")
    await interaction.response.send_message("\n".join(lines), ephemeral=True)

@bot.tree.command(name="servers", description="Обновить список серверов на сайте")
async def servers_command(interaction):
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message("Нужны права стаффа.", ephemeral=True)
    await interaction.response.defer(ephemeral=True)
    ok = await push_guilds()
    lines = [f"• **{g.name}** — {g.member_count or 0} уч." for g in bot.guilds]
    head = "✅ Список серверов обновлён на сайте." if ok else "❌ Не удалось отправить на сайт."
    await interaction.followup.send(head + "\n" + "\n".join(lines), ephemeral=True)

@bot.tree.command(name="setup_tickets", description="Создать панель заявок PRDX")
async def setup_tickets(interaction):
    if interaction.guild is None:
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message("Нужна роль Ticket Staff или права.", ephemeral=True)
    file = discord.File("assets/paradox_ticket.png", filename="paradox.png")
    await interaction.channel.send(file=file, view=build_ticket_panel_view())
    await interaction.response.send_message("Панель заявок опубликована.", ephemeral=True)

@bot.tree.command(name="setup_recruitment", description="Опубликовать PARADOX RECRUITMENT в текущем канале")
async def setup_recruitment(interaction):
    if interaction.guild is None:
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message("Нужна роль Ticket Staff или права.", ephemeral=True)

    existing = await find_recruitment_message(interaction.channel)
    file_banner = discord.File("assets/paradox_recruitment_banner.jpg", filename="paradox_recruitment_banner.jpg")
    if existing is not None:
        if existing.flags.value & (1 << 15):
            await existing.edit(view=build_recruitment_view(), attachments=[file_banner])
            return await interaction.response.send_message("PARADOX RECRUITMENT обновлён.", ephemeral=True)
        await existing.delete()
        await interaction.channel.send(view=build_recruitment_view(), file=file_banner)
        return await interaction.response.send_message(
            "Старый embed-пост удалён, PARADOX RECRUITMENT опубликован в Components V2.", ephemeral=True)

    await interaction.channel.send(view=build_recruitment_view(), file=file_banner)
    await interaction.response.send_message("PARADOX RECRUITMENT опубликован.", ephemeral=True)

@bot.tree.command(name="setup_roles", description="Опубликовать панель само-ролей")
async def setup_roles(interaction):
    if interaction.guild is None:
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
    roles = parse_guild_self_roles(interaction.guild)
    if not roles:
        return await interaction.response.send_message(
            "Само-роли для этого сервера не настроены. Добавь их командой /selfrole_add.", ephemeral=True)
    embed = discord.Embed(title="🎭 Само-роли", color=discord.Color.blurple(),
                          description=("🎭 Выбирай ТОЛЬКО ОДНУ роль — она показывает кем ты пришёл в клан.\n\n"
                                       "🛡 Роль не даёт прав. Даже «Коллер» не сможет кикать или банить.\n"
                                       "Права выдаёт только лидер вручную.\n\n"
                                       "✅ Выбрал роль → получил MAIN → ты в PARADOX."))
    await interaction.channel.send(embed=embed, view=SelfRolesView(roles))
    await interaction.response.send_message("Панель само-ролей опубликована.", ephemeral=True)

@bot.tree.command(name="selfrole_add", description="Добавить роль в панель само-ролей этого сервера")
@app_commands.describe(role="Роль, которую смогут брать участники")
async def selfrole_add(interaction, role: discord.Role):
    if interaction.guild is None:
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    if not has_staff_perms(interaction.user):
        return await interaction.response.send_message("Нужны права стаффа (или «Управлять сервером»).", ephemeral=True)
    current = get_guild_config(interaction.guild.id, "self_roles") or ""
    if not current and (not GUILD_ID or interaction.guild.id == GUILD_ID):
        current = ";".join(str(rid) for rid, _ in parse_self_roles() if interaction.guild.get_role(rid))
    parts = [p.strip() for p in current.split(";") if p.strip()]
    if str(role.id) in {p.partition(":")[0].strip() for p in parts}:
        return await interaction.response.send_message("Эта роль уже в панели.", ephemeral=True)
    if len(parts) >= 25:
        return await interaction.response.send_message("Максимум 25 ролей в панели.", ephemeral=True)
    parts.append(str(role.id))
    set_guild_config(interaction.guild.id, "self_roles", ";".join(parts))
    await interaction.response.send_message(
        f"Добавил {role.mention}. Всего: {len(parts)}. Запусти /setup_roles, чтобы опубликовать панель.", ephemeral=True)

@bot.tree.command(name="selfrole_remove", description="Убрать роль из панели само-ролей этого сервера")
@app_commands.describe(role="Роль, которую убрать из панели")
async def selfrole_remove(interaction, role: discord.Role):
    if interaction.guild is None:
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    if not has_staff_perms(interaction.user):
        return await interaction.response.send_message("Нужны права стаффа (или «Управлять сервером»).", ephemeral=True)
    current = get_guild_config(interaction.guild.id, "self_roles") or ""
    if not current and (not GUILD_ID or interaction.guild.id == GUILD_ID):
        current = ";".join(str(rid) for rid, _ in parse_self_roles() if interaction.guild.get_role(rid))
    parts = [p.strip() for p in current.split(";") if p.strip()]
    kept = [p for p in parts if p.partition(":")[0].strip() != str(role.id)]
    if len(kept) == len(parts):
        return await interaction.response.send_message("Этой роли нет в панели.", ephemeral=True)
    set_guild_config(interaction.guild.id, "self_roles", ";".join(kept))
    await interaction.response.send_message(
        f"Убрал {role.mention}. Осталось: {len(kept)}. Запусти /setup_roles, чтобы обновить панель.", ephemeral=True)

@bot.tree.command(name="ticket_add_question", description="Добавить вопрос в анкету")
@app_commands.describe(category="clan / partner / question / report / other", question="Текст вопроса")
async def ticket_add_question(interaction, category: str, question: str):
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message("Нет прав.", ephemeral=True)
    if category not in CATEGORY_QUESTIONS:
        return await interaction.response.send_message("Категория: clan, partner, question, report, other.", ephemeral=True)
    qs = load_questions(category)
    qs.append(question.strip())
    save_questions(category, qs)
    await interaction.response.send_message(f"Добавил. Всего: {len(qs)}.", ephemeral=True)

@bot.tree.command(name="ticket_remove_question", description="Удалить вопрос")
@app_commands.describe(category="clan / partner / question / report / other", number="Номер вопроса")
async def ticket_remove_question(interaction, category: str, number: int):
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message("Нет прав.", ephemeral=True)
    if category not in CATEGORY_QUESTIONS:
        return await interaction.response.send_message("Неверная категория.", ephemeral=True)
    qs = load_questions(category)
    if number < 1 or number > len(qs):
        return await interaction.response.send_message(f"Номер 1..{len(qs)}.", ephemeral=True)
    removed = qs.pop(number - 1)
    save_questions(category, qs)
    await interaction.response.send_message(f"Удалил: {removed}", ephemeral=True)

@bot.tree.command(name="ticket_questions", description="Показать вопросы категории")
@app_commands.describe(category="clan / partner / question / report / other")
async def ticket_questions(interaction, category: str):
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message("Нет прав.", ephemeral=True)
    if category not in CATEGORY_QUESTIONS:
        return await interaction.response.send_message("Неверная категория.", ephemeral=True)
    qs = load_questions(category)
    body = "\n".join(f"{i}. {q}" for i, q in enumerate(qs, 1)) or "Нет."
    await interaction.response.send_message(f"**{CATEGORY_LABELS[category]}**\n{body}"[:1950], ephemeral=True)

@bot.tree.command(name="ticket_debug", description="Проверить настройки тикетов")
async def ticket_debug(interaction):
    if interaction.guild is None:
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    if not interaction.user.guild_permissions.manage_guild:
        return await interaction.response.send_message("Нужны права.", ephemeral=True)
    guild = interaction.guild
    role = get_staff_role(guild)
    category = discord.utils.get(guild.categories, name=TICKET_CATEGORY_NAME)
    lines = [
        f"TICKET_STAFF_ROLE_ID: `{TICKET_STAFF_ROLE_ID}`",
        f"Роль найдена: {'да — ' + role.name if role else 'НЕТ'}",
        f"Категория тикетов: {'есть' if category else 'нет'}",
        f"Manage Channels: {'да' if guild.me and guild.me.guild_permissions.manage_channels else 'нет'}",
        f"CLAN_ROLE_ID: `{CLAN_ROLE_ID}`",
        f"OWNER_ID: `{OWNER_ID}`",
        f"STAFF_LOG_CHANNEL_ID: `{STAFF_LOG_CHANNEL_ID}`",
    ]
    await interaction.response.send_message("\n".join(lines), ephemeral=True)

@bot.tree.command(name="ticket_repair_permissions", description="Починить права стаффа в тикетах")
async def ticket_repair_permissions(interaction):
    if interaction.guild is None:
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    if not interaction.user.guild_permissions.manage_guild:
        return await interaction.response.send_message("Нужны права.", ephemeral=True)
    role = get_staff_role(interaction.guild)
    if role is None:
        return await interaction.response.send_message("Роль Ticket Staff не найдена.", ephemeral=True)
    category = await get_ticket_category(interaction.guild)
    repaired = 0
    for channel in category.text_channels:
        try:
            await channel.set_permissions(role, view_channel=True, send_messages=True,
                read_message_history=True, attach_files=True, embed_links=True, manage_messages=True,
                reason="Repair permissions")
            repaired += 1
        except discord.Forbidden:
            pass
    await interaction.response.send_message(f"Права обновлены в {repaired} тикетах.", ephemeral=True)

async def fetch_bm_hours(player_id):
    if not str(player_id).isdigit():
        return None
    url = f"https://api.battlemetrics.com/players/{player_id}"
    timeout = aiohttp.ClientTimeout(total=15)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as s:
            async with s.get(url) as r:
                if r.status != 200:
                    return None
                data = await r.json()
    except Exception:
        log.exception("BattleMetrics: запрос не удался")
        return None
    attrs = ((data or {}).get("data") or {}).get("attributes") or {}
    seconds = attrs.get("playtime")
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or seconds < 0:
        return None
    return int(seconds // 3600)

@bot.event
async def on_message(message):
    if message.author.bot or not message.guild:
        return
    channel = message.channel
    is_clan_ticket = (isinstance(channel, discord.TextChannel) and bool(channel.topic)
                      and any(f"{tag}|type=clan|" in channel.topic for tag in TICKET_TOPIC_TAGS))
    if is_clan_ticket:
        bm_match = re.search(r"https?://(?:www\.)?battlemetrics\.com/players/(\d+)(?:[^\s]*)?", message.content, re.IGNORECASE)
        steam_match = re.search(r"https?://(?:www\.)?steamcommunity\.com/(?:profiles/\d+|id/[^/\s?#]+)(?:[^\s]*)?", message.content, re.IGNORECASE)
        replies = []
        if steam_match:
            replies.append(f"Нашёл Steam-профиль: {steam_match.group(0).rstrip('.,)>]}')}")
        if bm_match:
            hours = await fetch_bm_hours(bm_match.group(1))
            if hours is None:
                replies.append(f"Нашёл BattleMetrics ID `{bm_match.group(1)}`, но часы не удалось получить.")
            elif hours >= RUST_MIN_HOURS:
                replies.append(f"✅ BattleMetrics: **{hours} ч** — порог {RUST_MIN_HOURS} ч пройден.")
            else:
                replies.append(f"⚠️ BattleMetrics: **{hours} ч** — меньше порога {RUST_MIN_HOURS} ч.")
        if replies:
            await message.reply("\n\n".join(replies), mention_author=False)
    await bot.process_commands(message)

def _check_secret(request):
    if not API_SECRET_KEY:
        return False
    return api_secret_matches(request)

def _get_guild_and_actor(data):
    guild = _resolve_guild(data.get("guild_id"))
    if guild is None:
        return None, None, None
    actor = guild.get_member(int(data.get("actor_id", 0)))
    channel = guild.get_channel(int(data.get("channel_id", 0)))
    return guild, actor, channel

def _resolve_guild(guild_id):
    gid = str(guild_id or "").strip()
    if gid.isascii() and gid.isdigit():
        guild = bot.get_guild(int(gid))
        if guild is not None:
            return guild
    return bot.get_guild(GUILD_ID) if GUILD_ID else (bot.guilds[0] if bot.guilds else None)

async def http_close_ticket(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    data = await request.json()
    guild, actor, channel = _get_guild_and_actor(data)
    if guild is None:
        return aiohttp_web.json_response({"ok": False, "error": "not found"}, status=404)
    if actor is None or not has_staff_perms(actor):
        return aiohttp_web.json_response({"ok": False, "error": "no perms"}, status=403)
    if channel is None:
        asyncio.create_task(push_tickets(guild))
        return aiohttp_web.json_response({"ok": True, "already_closed": True})
    t = get_ticket_by_channel(channel.id)
    try:
        await save_transcript(channel, t)
    except Exception:
        log.exception("Не удалось сохранить транскрипт с сайта")
    if not await delete_ticket_channel(channel, f"Closed from site by {actor}"):
        return aiohttp_web.json_response(
            {"ok": False, "error": "channel delete failed: check Manage Channels permission"}, status=500)
    if t and t["status"] == "open":
        record_ticket_decision(channel.id, "closed_by_site", actor)
        log_action(guild.id, "ticket_close_site", actor=actor, details=f"#{t['number']}")
    asyncio.create_task(push_tickets(guild))
    return aiohttp_web.json_response({"ok": True})

async def http_accept_ticket(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    data = await request.json()
    guild, actor, channel = _get_guild_and_actor(data)
    if guild is None:
        return aiohttp_web.json_response({"ok": False, "error": "not found"}, status=404)
    if actor is None or not has_staff_perms(actor):
        return aiohttp_web.json_response({"ok": False, "error": "no perms"}, status=403)
    if channel is None:
        return aiohttp_web.json_response({"ok": False, "error": "not found"}, status=404)
    t = get_ticket_by_channel(channel.id)
    if not t or t["status"] != "open":
        return aiohttp_web.json_response({"ok": False, "error": "already decided"}, status=409)
    clan_role = guild.get_role(CLAN_ROLE_ID) if CLAN_ROLE_ID else None
    member = guild.get_member(int(t["owner_id"]))
    if clan_role is None or member is None:
        return aiohttp_web.json_response({"ok": False, "error": "role or member missing"}, status=400)
    try:
        await member.add_roles(clan_role, reason=f"Accepted from site by {actor}")
    except discord.Forbidden:
        return aiohttp_web.json_response({"ok": False, "error": "forbidden"}, status=403)
    nick_line = await apply_accept_nick(guild, channel, member, actor, t)
    record_ticket_decision(channel.id, "accepted", actor)
    log_action(guild.id, "ticket_accept_site", actor=actor, target=member, details=f"#{t['number']}")
    try:
        await channel.send(f"✅ {member.mention} принят в клан. Решение принял {actor.mention}.{nick_line}")
    except Exception:
        log.exception("Не удалось отправить сообщение о принятии с сайта")
    try:
        await save_transcript(channel, t)
    except Exception:
        log.exception("Не удалось сохранить транскрипт принятия с сайта")
    await asyncio.sleep(2)
    if not await delete_ticket_channel(channel, "Accepted from site"):
        return aiohttp_web.json_response(
            {"ok": False, "error": "channel delete failed: check Manage Channels permission"}, status=500)
    asyncio.create_task(push_tickets(guild))
    return aiohttp_web.json_response({"ok": True})

async def http_reject_ticket(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    data = await request.json()
    reason = str(data.get("reason", "")).strip()
    if not reason:
        return aiohttp_web.json_response({"ok": False, "error": "reason required"}, status=400)
    guild, actor, channel = _get_guild_and_actor(data)
    if guild is None:
        return aiohttp_web.json_response({"ok": False, "error": "not found"}, status=404)
    if actor is None or not has_staff_perms(actor):
        return aiohttp_web.json_response({"ok": False, "error": "no perms"}, status=403)
    if channel is None:
        channel_id = str(data.get("channel_id", "")).strip()
        if channel_id.isdigit():
            record_ticket_decision(channel_id, "rejected", actor, reason)
            log_action(guild.id, "ticket_reject_site", actor=actor,
                       details=f"канал уже удалён: {reason[:200]}")
        asyncio.create_task(push_tickets(guild))
        return aiohttp_web.json_response({"ok": True, "already_closed": True})
    t = get_ticket_by_channel(channel.id)
    if not t or t["status"] != "open":
        return aiohttp_web.json_response({"ok": False, "error": "already decided"}, status=409)
    member = guild.get_member(int(t["owner_id"]))
    try:
        await channel.send(f"❌ Заявка отклонена {actor.mention}.\n**Причина:** {reason}")
    except Exception:
        log.exception("Не удалось отправить сообщение об отказе с сайта")
    if member:
        try:
            await member.send(f"Твоя заявка в PARADOX (тикет №{t['number']}) отклонена.\n**Причина:** {reason}")
        except discord.Forbidden:
            pass
        except Exception:
            log.exception("Не удалось отправить ЛС об отказе с сайта")
    try:
        await save_transcript(channel, t)
    except Exception:
        log.exception("Не удалось сохранить транскрипт отказа с сайта")
    await asyncio.sleep(2)
    deleted = await delete_ticket_channel(channel, "Rejected from site")
    record_ticket_decision(channel.id, "rejected", actor, reason)
    log_action(guild.id, "ticket_reject_site", actor=actor, target=member, details=f"#{t['number']}: {reason[:200]}")
    if not deleted:
        asyncio.create_task(push_tickets(guild))
        return aiohttp_web.json_response(
            {"ok": False, "error": "channel delete failed: check Manage Channels permission"}, status=500)
    asyncio.create_task(push_tickets(guild))
    return aiohttp_web.json_response({"ok": True})

async def http_get_questions(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    questions = {cat: load_questions(cat) for cat in CATEGORY_QUESTIONS}
    return aiohttp_web.json_response({"ok": True, "questions": questions})

async def http_set_questions(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    try:
        data = await request.json()
    except Exception:
        return aiohttp_web.json_response({"ok": False, "error": "invalid json"}, status=400)
    if not isinstance(data, dict):
        return aiohttp_web.json_response({"ok": False, "error": "invalid json"}, status=400)
    category = data.get("category")
    if category not in CATEGORY_QUESTIONS:
        return aiohttp_web.json_response({"ok": False, "error": "invalid category"}, status=400)
    raw = data.get("questions")
    if not isinstance(raw, list) or not 1 <= len(raw) <= 30:
        return aiohttp_web.json_response({"ok": False, "error": "invalid questions"}, status=400)
    questions = []
    for q in raw:
        if not isinstance(q, str):
            return aiohttp_web.json_response({"ok": False, "error": "invalid question"}, status=400)
        q = q.strip()
        if not q or len(q) > 500:
            return aiohttp_web.json_response({"ok": False, "error": "invalid question"}, status=400)
        questions.append(q)
    save_questions(category, questions)
    log.info("Анкета %s обновлена с сайта: %s вопросов", category, len(questions))
    return aiohttp_web.json_response({"ok": True, "count": len(questions)})

async def http_reload_config(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    log.info("Конфиг перезагружен с сайта")
    guild = bot.get_guild(GUILD_ID) if GUILD_ID else (bot.guilds[0] if bot.guilds else None)
    if guild is not None:
        try:
            await send_staff_log(guild, make_log_embed("🔄 Конфиг перезагружен", discord.Color.blurple(),
                [("Источник", "Панель управления (сайт)")]))
        except Exception:
            log.exception("reload_config: не удалось отправить лог")
    return aiohttp_web.json_response({"ok": True})

async def http_get_punishments(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    user_id = request.query.get("user_id", "").strip()
    if not (user_id.isascii() and user_id.isdigit()):
        return aiohttp_web.json_response({"ok": False, "error": "invalid user_id"}, status=400)
    try:
        limit = max(1, min(int(request.query.get("limit", "10")), 50))
    except (TypeError, ValueError):
        limit = 10
    guild = _resolve_guild(request.query.get("guild_id"))
    if guild is None:
        return aiohttp_web.json_response({"ok": False, "error": "guild not found"}, status=404)
    member = guild.get_member(int(user_id))
    return aiohttp_web.json_response({
        "ok": True,
        "user_name": str(member) if member else None,
        "warns": count_warns(guild.id, user_id),
        "punishments": get_user_punishments(guild.id, user_id, limit=limit),
    })

async def http_punish(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    try:
        data = await request.json()
    except Exception:
        return aiohttp_web.json_response({"ok": False, "error": "invalid json"}, status=400)
    if not isinstance(data, dict):
        return aiohttp_web.json_response({"ok": False, "error": "invalid json"}, status=400)
    action = data.get("action")
    if action not in ("warn", "timeout", "kick", "ban"):
        return aiohttp_web.json_response({"ok": False, "error": "invalid action"}, status=400)
    user_id = str(data.get("user_id", "")).strip()
    if not (user_id.isascii() and user_id.isdigit()):
        return aiohttp_web.json_response({"ok": False, "error": "invalid user_id"}, status=400)
    reason = str(data.get("reason", "")).strip()
    if not reason or len(reason) > 500:
        return aiohttp_web.json_response({"ok": False, "error": "invalid reason"}, status=400)
    duration_minutes = data.get("duration_minutes")
    if action == "timeout":
        if isinstance(duration_minutes, bool) or not isinstance(duration_minutes, int) or not 1 <= duration_minutes <= 40320:
            return aiohttp_web.json_response({"ok": False, "error": "invalid duration"}, status=400)
    else:
        duration_minutes = None
    guild, actor, _ = _get_guild_and_actor(data)
    if guild is None:
        return aiohttp_web.json_response({"ok": False, "error": "guild not found"}, status=404)
    if actor is None or not has_staff_perms(actor):
        return aiohttp_web.json_response({"ok": False, "error": "no perms"}, status=403)
    member = guild.get_member(int(user_id))
    if member is None:
        return aiohttp_web.json_response({"ok": False, "error": "member not found"}, status=400)
    if member.id == actor.id:
        return aiohttp_web.json_response({"ok": False, "error": "self"}, status=400)
    if action in ("timeout", "kick", "ban"):
        if guild.me and member.id != guild.owner_id and member.top_role >= guild.me.top_role:
            return aiohttp_web.json_response({"ok": False, "error": "role too high"}, status=403)
        if (isinstance(actor, discord.Member) and actor.id not in (guild.owner_id, OWNER_ID)
                and actor.top_role <= member.top_role):
            return aiohttp_web.json_response({"ok": False, "error": "target role higher"}, status=403)
    ok, error = await _do_punishment(guild, actor, member, action, reason, duration_minutes)
    if not ok:
        if error == "forbidden":
            return aiohttp_web.json_response({"ok": False, "error": "forbidden"}, status=403)
        return aiohttp_web.json_response({"ok": False, "error": "discord api"}, status=502)
    return aiohttp_web.json_response({"ok": True})

async def http_invite_reward(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    try:
        data = await request.json()
    except Exception:
        return aiohttp_web.json_response({"ok": False, "error": "invalid json"}, status=400)
    if not isinstance(data, dict):
        return aiohttp_web.json_response({"ok": False, "error": "invalid json"}, status=400)
    user_id = str(data.get("user_id", "")).strip()
    if not (user_id.isascii() and user_id.isdigit()):
        return aiohttp_web.json_response({"ok": False, "error": "invalid user_id"}, status=400)
    guild, actor, _ = _get_guild_and_actor(data)
    if guild is None:
        return aiohttp_web.json_response({"ok": False, "error": "guild not found"}, status=404)
    if actor is None or not has_staff_perms(actor):
        return aiohttp_web.json_response({"ok": False, "error": "no perms"}, status=403)
    member = guild.get_member(int(user_id))
    if member is None:
        return aiohttp_web.json_response({"ok": False, "error": "member not found"}, status=400)
    total = count_valid_invites(guild.id, member.id)
    awarded = await award_invite_rewards(guild, member)
    return aiohttp_web.json_response({"ok": True, "invites": total, "awarded": awarded})

async def http_bot_status(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    latency = bot.latency
    latency_ms = None
    if isinstance(latency, (int, float)) and latency == latency and latency > 0:
        latency_ms = round(latency * 1000)
    return aiohttp_web.json_response({
        "ok": True,
        "user": str(bot.user) if bot.user else None,
        "latency_ms": latency_ms,
        "guilds": [{"id": str(g.id), "name": g.name, "members": g.member_count or 0} for g in bot.guilds],
    })

def _current_settings():
    return {
        "welcome_enabled": setting_bool("welcome_enabled", True),
        "goodbye_enabled": setting_bool("goodbye_enabled", GOODBYE_ENABLED),
        "welcome_text": get_setting("welcome_text") or WELCOME_TEXT,
        "goodbye_text": get_setting("goodbye_text") or GOODBYE_TEXT,
    }

async def http_get_settings(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    return aiohttp_web.json_response({"ok": True, "settings": _current_settings()})

async def http_set_settings(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    try:
        data = await request.json()
    except Exception:
        return aiohttp_web.json_response({"ok": False, "error": "invalid json"}, status=400)
    if not isinstance(data, dict):
        return aiohttp_web.json_response({"ok": False, "error": "invalid json"}, status=400)
    updates = {}
    for key in ("welcome_enabled", "goodbye_enabled"):
        if key in data:
            if not isinstance(data[key], bool):
                return aiohttp_web.json_response({"ok": False, "error": f"invalid {key}"}, status=400)
            updates[key] = "1" if data[key] else "0"
    for key in ("welcome_text", "goodbye_text"):
        if key in data:
            value = data[key]
            if not isinstance(value, str) or len(value) > 500:
                return aiohttp_web.json_response({"ok": False, "error": f"invalid {key}"}, status=400)
            updates[key] = value.strip()
    if not updates:
        return aiohttp_web.json_response({"ok": False, "error": "no settings"}, status=400)
    for key, value in updates.items():
        set_setting(key, value)
    log.info("Настройки бота обновлены с сайта: %s", sorted(updates))
    guild = bot.get_guild(GUILD_ID) if GUILD_ID else (bot.guilds[0] if bot.guilds else None)
    if guild is not None:
        current = _current_settings()
        fields = [("Источник", "Панель управления (сайт)"),
                  ("Приветствие", "вкл" if current["welcome_enabled"] else "выкл"),
                  ("Прощание", "вкл" if current["goodbye_enabled"] else "выкл")]
        if "welcome_text" in updates:
            fields.append(("Текст приветствия", updates["welcome_text"] or "(из .env)"))
        if "goodbye_text" in updates:
            fields.append(("Текст прощания", updates["goodbye_text"] or "(из .env)"))
        try:
            await send_staff_log(guild, make_log_embed("⚙️ Настройки бота обновлены", discord.Color.blurple(), fields))
        except Exception:
            log.exception("settings: не удалось отправить лог")
    return aiohttp_web.json_response({"ok": True, "settings": _current_settings()})

async def http_clan_sync(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    result = await run_clan_role_sync()
    if result is None:
        return aiohttp_web.json_response({"ok": False, "error": "sync unavailable"}, status=503)
    return aiohttp_web.json_response({"ok": True, **result})

async def http_players_update(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    result = await update_players_roster()
    if result is None:
        return aiohttp_web.json_response({"ok": False, "error": "roster unavailable"}, status=503)
    return aiohttp_web.json_response({"ok": True, **result})

async def http_nick_migrate(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    try:
        data = await request.json()
    except Exception:
        data = {}
    dry_run = not (isinstance(data, dict) and data.get("dry_run") is False)
    if NICK_MIGRATION["running"]:
        return aiohttp_web.json_response({"ok": True, "already_running": True, **NICK_MIGRATION})
    asyncio.create_task(migrate_legacy_nicks(dry_run=dry_run))
    return aiohttp_web.json_response({"ok": True, "started": True, "dry_run": dry_run})

async def http_nick_migrate_status(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    return aiohttp_web.json_response({"ok": True, **NICK_MIGRATION})

_meetings_running = set()

async def run_meeting(guild, voice, actor):
    try:
        log.info("Собрание: старт, guild %s, войс %s", guild.id, voice.id)
        clan_role_id = _config_id(guild, "clan_role", CLAN_ROLE_ID)
        clan_role = guild.get_role(clan_role_id) if clan_role_id else None
        if clan_role is None:
            clan_role = discord.utils.find(lambda r: r.name.casefold() == "clan", guild.roles)
        ping_mention = clan_role.mention if clan_role is not None else "@everyone"
        meeting_channel_id = _config_id(guild, "meeting_channel", MEETING_CHANNEL_ID)
        meeting_channel = guild.get_channel(meeting_channel_id) if meeting_channel_id else None
        if meeting_channel is None:
            log.warning("Собрание: канал пингов не найден (id %s), guild %s", meeting_channel_id, guild.id)
        else:
            for i in range(3):
                if i:
                    await asyncio.sleep(60)
                try:
                    await meeting_channel.send(
                        f"🚨 {ping_mention} Собрание клана! Заходим в войс: 🔊 {voice.name}",
                        allowed_mentions=discord.AllowedMentions(everyone=True, roles=True))
                    log.info("Собрание: пинг %s/3 отправлен (%s), guild %s", i + 1, ping_mention, guild.id)
                except discord.HTTPException as e:
                    if e.status == 429:
                        log.warning("Собрание: пинги остановлены (rate limit), guild %s", guild.id)
                    else:
                        log.exception("Собрание: пинг не отправлен")
                    break
        candidates = []
        if clan_role is not None:
            for m in guild.members:
                if m.bot or clan_role not in m.roles:
                    continue
                if m.status in (discord.Status.offline, discord.Status.invisible):
                    continue
                if m.voice is not None:
                    continue
                candidates.append(m)
        log.info("Собрание: ЛС-кандидатов %s, guild %s", len(candidates), guild.id)
        sent = 0
        for idx, member in enumerate(candidates):
            if idx:
                await asyncio.sleep(15)
            text = f"🚨 {member.display_name}, собрание клана! Заходим в войс: 🔊 {voice.name}"
            try:
                await member.send(text)
                sent += 1
            except discord.Forbidden:
                log.info("Собрание: ЛС закрыты у %s", member.id)
            except discord.HTTPException as e:
                if e.status == 429:
                    log.warning("Собрание: rate limit на ЛС, пауза 60 сек")
                    await asyncio.sleep(60)
                    try:
                        await member.send(text)
                        sent += 1
                    except Exception:
                        log.exception("Собрание: ЛС не отправлено")
                else:
                    log.exception("Собрание: ЛС не отправлено")
            except Exception:
                log.exception("Собрание: ЛС не отправлено")
        fields = [("Войс-канал", f"🔊 {voice.name} (`{voice.id}`)"),
                  ("Запустил", f"{actor} (`{actor.id}`)"),
                  ("ЛС", f"Отправлено {sent} из {len(candidates)}")]
        log.info("Собрание: ЛС отправлено %s из %s, guild %s", sent, len(candidates), guild.id)
        await send_staff_log(guild, make_log_embed("🚨 Собрание объявлено", discord.Color.red(), fields))
    except Exception:
        log.exception("Собрание: непредвиденная ошибка")
    finally:
        _meetings_running.discard(guild.id)

async def http_meeting(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    try:
        data = await request.json()
    except Exception:
        return aiohttp_web.json_response({"ok": False, "error": "invalid json"}, status=400)
    if not isinstance(data, dict):
        return aiohttp_web.json_response({"ok": False, "error": "invalid json"}, status=400)
    guild = _resolve_guild(data.get("guild_id"))
    if guild is None:
        return aiohttp_web.json_response({"ok": False, "error": "guild not found"}, status=404)
    actor_id = str(data.get("actor_id") or "").strip()
    actor = guild.get_member(int(actor_id)) if actor_id.isdigit() else None
    if actor is None or not has_staff_perms(actor):
        return aiohttp_web.json_response({"ok": False, "error": "no perms"}, status=403)
    voice_id = str(data.get("voice_channel_id") or "").strip()
    voice = guild.get_channel(int(voice_id)) if voice_id.isdigit() else None
    if voice is None or not isinstance(voice, discord.VoiceChannel):
        return aiohttp_web.json_response({"ok": False, "error": "invalid voice_channel_id"}, status=400)
    if guild.id in _meetings_running:
        return aiohttp_web.json_response({"ok": False, "error": "meeting already running"}, status=409)
    _meetings_running.add(guild.id)
    asyncio.create_task(run_meeting(guild, voice, actor))
    log.info("Собрание запущено с сайта: guild %s, войс %s, запустил %s", guild.id, voice.id, actor.id)
    return aiohttp_web.json_response({"ok": True})

async def http_check_staff(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    try:
        data = await request.json()
    except Exception:
        data = {}
    guild = _resolve_guild(data.get("guild_id"))
    if guild is None:
        return aiohttp_web.json_response({"ok": False, "error": "guild not found"}, status=404)
    try:
        uid = int(data.get("user_id") or 0)
    except (TypeError, ValueError):
        return aiohttp_web.json_response({"ok": False, "error": "invalid user_id"}, status=400)
    member = guild.get_member(uid)
    if member is None:
        try:
            member = await guild.fetch_member(uid)
        except Exception:
            member = None
    staff = has_staff_perms(member)
    return aiohttp_web.json_response({
        "ok": True,
        "staff": bool(staff),
        "top_role": (member.top_role.name if member is not None else None),
    })

async def http_send_chat(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    data = await request.json()
    guild = _resolve_guild(data.get("guild_id"))
    if guild is None:
        return aiohttp_web.json_response({"ok": False, "error": "guild not found"}, status=404)
    actor = guild.get_member(int(data.get("actor_id", 0)))
    if not has_staff_perms(actor):
        return aiohttp_web.json_response({"ok": False, "error": "staff access required"}, status=403)
    channel = guild.get_channel(int(data.get("channel_id", 0)))
    if not isinstance(channel, discord.TextChannel):
        return aiohttp_web.json_response({"ok": False, "error": "invalid text channel"}, status=400)
    content = str(data.get("content", "")).strip()
    raw_files = data.get("files") or []
    if not content and not raw_files:
        return aiohttp_web.json_response({"ok": False, "error": "empty message"}, status=400)
    if len(content) > 2000:
        return aiohttp_web.json_response({"ok": False, "error": "message too long"}, status=400)
    if not isinstance(raw_files, list) or len(raw_files) > 10:
        return aiohttp_web.json_response({"ok": False, "error": "too many files"}, status=400)
    files = []
    total = 0
    for f in raw_files:
        if not isinstance(f, dict):
            return aiohttp_web.json_response({"ok": False, "error": "invalid file"}, status=400)
        name = str(f.get("name") or "file.png").replace("/", "_").replace("\\", "_")[:64] or "file.png"
        try:
            blob = base64.b64decode(str(f.get("data") or ""), validate=True)
        except Exception:
            return aiohttp_web.json_response({"ok": False, "error": "invalid file data"}, status=400)
        if not blob:
            return aiohttp_web.json_response({"ok": False, "error": "empty file"}, status=400)
        total += len(blob)
        if total > 24 * 1024 * 1024:
            return aiohttp_web.json_response({"ok": False, "error": "files too large (max 24MB total)"}, status=400)
        files.append(discord.File(io.BytesIO(blob), filename=name))
    try:
        message = await channel.send(content=content or None, files=files or None)
    except discord.Forbidden:
        return aiohttp_web.json_response({"ok": False, "error": "bot cannot post in that channel"}, status=403)
    except discord.HTTPException:
        log.exception("Failed to send panel chat message")
        return aiohttp_web.json_response({"ok": False, "error": "Discord rejected the message"}, status=502)
    log.info("Сообщение из панели: канал %s, автор %s, файлов %s", channel.id, actor.id, len(files))
    return aiohttp_web.json_response({"ok": True, "message_id": str(message.id)})

async def http_announce_wipe(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    data = await request.json()
    guild = _resolve_guild(data.get("guild_id"))
    if guild is None:
        return aiohttp_web.json_response({"ok": False, "error": "guild not found"}, status=404)
    actor = guild.get_member(int(data.get("actor_id", 0)))
    if not has_staff_perms(actor):
        return aiohttp_web.json_response({"ok": False, "error": "staff access required"}, status=403)
    channel = guild.get_channel(int(data.get("channel_id", 0)))
    if not isinstance(channel, discord.TextChannel):
        return aiohttp_web.json_response({"ok": False, "error": "invalid text channel"}, status=400)
    title = str(data.get("title", "")).strip()
    description = str(data.get("description", "")).strip()
    server = str(data.get("server", "")).strip()
    date_text = str(data.get("date", "")).strip()
    time_text = str(data.get("time", "")).strip()
    if not title or len(title) > 256 or not description or len(description) > 3500 or len(server) > 100:
        return aiohttp_web.json_response({"ok": False, "error": "invalid title, description or server"}, status=400)
    try:
        when = datetime.datetime.strptime(f"{date_text} {time_text}", "%Y-%m-%d %H:%M").replace(tzinfo=WIPE_TZ)
    except ValueError:
        return aiohttp_web.json_response({"ok": False, "error": "invalid date/time"}, status=400)
    mention_mode = str(data.get("mention", "main")).strip() or "main"
    image_url = str(data.get("image_url", "")).strip() or None
    if image_url and not image_url.lower().startswith(("http://", "https://")):
        return aiohttp_web.json_response({"ok": False, "error": "invalid image_url"}, status=400)
    try:
        message = await publish_wipe(guild, channel, title, description, int(when.timestamp()), server,
                                     bool(data.get("ask_for_reason")), actor.id, mention_mode=mention_mode, image_url=image_url)
    except discord.Forbidden:
        return aiohttp_web.json_response({"ok": False, "error": "bot cannot post in that channel"}, status=403)
    except discord.HTTPException:
        log.exception("Failed to publish wipe from panel")
        return aiohttp_web.json_response({"ok": False, "error": "Discord rejected the announcement"}, status=502)
    return aiohttp_web.json_response({"ok": True, "message_id": str(message.id)})

async def http_text_channels(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    guild = _resolve_guild(request.query.get("guild_id"))
    if guild is None:
        return aiohttp_web.json_response({"ok": False, "error": "guild not found"}, status=404)
    channels = [{"id": str(c.id), "name": c.name} for c in sorted(guild.text_channels, key=lambda c: c.position)]
    return aiohttp_web.json_response({"ok": True, "channels": channels})

async def http_voice_channels(request):
    if not _check_secret(request):
        return aiohttp_web.json_response({"ok": False, "error": "unauthorized"}, status=401)
    guild = _resolve_guild(request.query.get("guild_id"))
    if guild is None:
        return aiohttp_web.json_response({"ok": False, "error": "guild not found"}, status=404)
    channels = [{"id": str(c.id), "name": c.name} for c in sorted(guild.voice_channels, key=lambda c: c.position)]
    return aiohttp_web.json_response({"ok": True, "channels": channels})

async def start_bot_http():
    app = aiohttp_web.Application(client_max_size=64 * 1024 * 1024)
    app.router.add_post("/bot/ticket/close", http_close_ticket)
    app.router.add_post("/bot/ticket/accept", http_accept_ticket)
    app.router.add_post("/bot/ticket/reject", http_reject_ticket)
    app.router.add_get("/bot/questions", http_get_questions)
    app.router.add_post("/bot/questions", http_set_questions)
    app.router.add_post("/bot/reload_config", http_reload_config)
    app.router.add_get("/bot/punishments", http_get_punishments)
    app.router.add_post("/bot/punish", http_punish)
    app.router.add_post("/bot/invites/reward", http_invite_reward)
    app.router.add_post("/bot/clan-sync", http_clan_sync)
    app.router.add_post("/bot/players-update", http_players_update)
    app.router.add_post("/bot/nick-migrate", http_nick_migrate)
    app.router.add_get("/bot/nick-migrate", http_nick_migrate_status)
    app.router.add_get("/bot/status", http_bot_status)
    app.router.add_get("/bot/settings", http_get_settings)
    app.router.add_post("/bot/settings", http_set_settings)
    app.router.add_post("/bot/meeting", http_meeting)
    app.router.add_get("/bot/voice-channels", http_voice_channels)
    app.router.add_post("/bot/wipe", http_announce_wipe)
    app.router.add_get("/bot/check-staff", http_check_staff)
    app.router.add_post("/bot/check-staff", http_check_staff)
    app.router.add_post("/bot/chat", http_send_chat)
    app.router.add_get("/bot/text-channels", http_text_channels)
    runner = aiohttp_web.AppRunner(app)
    await runner.setup()
    site = aiohttp_web.TCPSite(runner, BOT_HTTP_HOST, BOT_HTTP_PORT)
    await site.start()
    log.info("Bot HTTP API запущен на %s:%s", BOT_HTTP_HOST, BOT_HTTP_PORT)

MOD_ACTION_LABELS = {"warn": "Предупреждение", "timeout": "Таймаут", "untimeout": "Снятие таймаута",
                     "kick": "Кик", "ban": "Бан", "unban": "Разбан"}
MOD_EMBED_TITLES = {"warn": "⚠️ Предупреждение", "timeout": "⏳ Таймаут",
                    "kick": "👢 Кик", "ban": "🔨 Бан"}
MOD_EMBED_COLORS = {"warn": discord.Color.orange(), "timeout": discord.Color.orange(),
                    "kick": discord.Color.dark_orange(), "ban": discord.Color.red()}

def add_punishment(guild_id, user_id, user_name, mod_id, mod_name, action, reason, duration=None, expires_at=None):
    with _db() as conn:
        conn.execute(
            "INSERT INTO punishments(guild_id, user_id, user_name, mod_id, mod_name, action, reason, duration, ts, expires_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (str(guild_id), str(user_id), user_name, str(mod_id) if mod_id else None,
             mod_name, action, reason, duration, int(time.time()), expires_at))

def get_user_punishments(guild_id, user_id, limit=10):
    with _db() as conn:
        rows = conn.execute(
            "SELECT action, reason, mod_name, ts, duration, expires_at FROM punishments WHERE guild_id=? AND user_id=? ORDER BY ts DESC LIMIT ?",
            (str(guild_id), str(user_id), limit)).fetchall()
        return [dict(r) for r in rows]

async def log_mod_action(guild, title, color, target_text, mod, reason, duration_text=None):
    fields = [("Игрок", target_text),
              ("Модератор", f"{mod} (`{mod.id}`)"),
              ("Причина", reason or "—")]
    if duration_text:
        fields.append(("Длительность", duration_text))
    await send_staff_log(guild, make_log_embed(title, color, fields))

async def _do_punishment(guild, mod, member, action, reason, duration_minutes=None, title=None):
    duration = None
    expires_at = None
    duration_text = None
    if action == "timeout":
        duration = int(duration_minutes) * 60
        expires_at = int(time.time()) + duration
        duration_text = f"{duration_minutes} мин"
    dm_messages = {
        "warn": f"Ты получил предупреждение на сервере PARADOX.\n**Причина:** {reason}",
        "timeout": f"Тебе выдан таймаут на {duration_minutes} мин на сервере PARADOX.\n**Причина:** {reason}",
        "kick": f"Ты кикнут с сервера PARADOX.\n**Причина:** {reason}",
        "ban": f"Ты забанен на сервере PARADOX.\n**Причина:** {reason}",
    }
    try:
        await member.send(dm_messages[action])
    except (discord.Forbidden, discord.HTTPException):
        pass
    try:
        if action == "timeout":
            await member.timeout(datetime.timedelta(minutes=duration_minutes), reason=f"{reason} | {mod}")
        elif action == "kick":
            await member.kick(reason=f"{reason} | {mod}")
        elif action == "ban":
            await member.ban(reason=f"{reason} | {mod}")
    except discord.Forbidden:
        return False, "forbidden"
    except discord.HTTPException:
        log.exception("moderation action failed")
        return False, "api"
    add_punishment(guild.id, member.id, str(member), mod.id, str(mod), action, reason, duration, expires_at)
    log_action(guild.id, f"mod_{action}", actor=mod, target=member, details=reason)
    await log_mod_action(guild, title or MOD_EMBED_TITLES[action],
                         discord.Color.orange() if title else MOD_EMBED_COLORS[action],
                         f"{member} (`{member.id}`)", mod, reason, duration_text)
    if action == "warn":
        asyncio.create_task(check_auto_punish(guild, member))
    return True, None

async def apply_punishment(interaction, action, target_id, reason, duration_minutes=None):
    guild = interaction.guild
    mod = interaction.user
    member = guild.get_member(int(target_id))
    if member is None:
        return await interaction.response.send_message("Игрок не найден на сервере.", ephemeral=True)
    if member.id == mod.id:
        return await interaction.response.send_message("Нельзя применить наказание к себе.", ephemeral=True)
    if action in ("timeout", "kick", "ban"):
        if guild.me and member.id != guild.owner_id and member.top_role >= guild.me.top_role:
            return await interaction.response.send_message("Не могу: роль игрока выше или равна роли бота.", ephemeral=True)
        if (isinstance(mod, discord.Member) and mod.id not in (guild.owner_id, OWNER_ID)
                and mod.top_role <= member.top_role):
            return await interaction.response.send_message("Нельзя наказать игрока с ролью выше или равной твоей.", ephemeral=True)
    ok, error = await _do_punishment(guild, mod, member, action, reason, duration_minutes)
    if not ok:
        if error == "forbidden":
            return await interaction.response.send_message("Не удалось выполнить действие: нет прав у бота.", ephemeral=True)
        return await interaction.response.send_message("Ошибка Discord API, действие не выполнено.", ephemeral=True)
    await interaction.response.send_message(f"✅ {MOD_ACTION_LABELS[action]} применён к {member.mention}.", ephemeral=True)

async def check_auto_punish(guild, member):
    warns = count_warns(guild.id, member.id)
    if warns not in (WARN_TIMEOUT_COUNT, WARN_KICK_COUNT):
        return
    if member.bot or member.id in (getattr(guild, "owner_id", 0), OWNER_ID) or has_staff_perms(member):
        return
    if guild.me and member.top_role >= guild.me.top_role:
        return
    reason = f"Авто-наказание: {warns} предупреждений"
    if warns == WARN_TIMEOUT_COUNT:
        action, minutes, title = "timeout", WARN_TIMEOUT_MINUTES, "⏳ Авто-наказание: таймаут"
    else:
        action, minutes, title = "kick", None, "👢 Авто-наказание: кик"
    ok, error = await _do_punishment(guild, bot.user, member, action, reason, minutes, title)
    if not ok:
        log.warning("Авто-наказание не выполнено (%s): %s", error, member.id)
        return
    log_action(guild.id, "auto_punish", target=member, details=reason)

class PunishReasonModal(discord.ui.Modal):
    TITLES = {"warn": "Причина предупреждения", "timeout": "Причина таймаута",
              "kick": "Причина кика", "ban": "Причина бана"}

    def __init__(self, action, target_id, duration_minutes=None):
        super().__init__(title=self.TITLES.get(action, "Причина"), timeout=600)
        self.action = action
        self.target_id = target_id
        self.duration_minutes = duration_minutes
        self.reason = discord.ui.TextInput(label="Причина", style=discord.TextStyle.paragraph,
                                           required=True, min_length=1, max_length=500,
                                           placeholder="Причина наказания (игрок получит её в ЛС)")
        self.add_item(self.reason)

    async def on_submit(self, interaction):
        if not is_staff_interaction(interaction):
            return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
        await apply_punishment(interaction, self.action, self.target_id,
                               str(self.reason.value).strip(), self.duration_minutes)

@bot.tree.command(name="warn", description="Выдать предупреждение игроку")
@app_commands.describe(member="Игрок, которому выносится предупреждение")
async def warn_command(interaction: discord.Interaction, member: discord.Member):
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
    await interaction.response.send_modal(PunishReasonModal("warn", member.id))

@bot.tree.command(name="warnings", description="Показать последние наказания игрока")
@app_commands.describe(member="Игрок")
async def warnings_command(interaction: discord.Interaction, member: discord.Member):
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
    rows = get_user_punishments(interaction.guild.id, member.id, limit=10)
    if not rows:
        return await interaction.response.send_message(f"У {member.mention} нет наказаний.", ephemeral=True)
    lines = []
    for r in rows:
        dt = time.strftime("%d.%m.%Y %H:%M", time.localtime(r["ts"]))
        line = (f"`{dt}` · {MOD_ACTION_LABELS.get(r['action'], r['action'])} · "
                f"{r['reason'] or 'без причины'} · мод: {r['mod_name'] or '?'}")
        if r["duration"]:
            line += f" · {int(r['duration']) // 60} мин"
        lines.append(line)
    text = f"**Наказания {member.mention} (последние {len(rows)})**\n" + "\n".join(lines)
    await interaction.response.send_message(text[:1950], ephemeral=True)

@bot.tree.command(name="timeout", description="Выдать таймаут игроку")
@app_commands.describe(member="Игрок", minutes="Длительность таймаута в минутах")
async def timeout_command(interaction: discord.Interaction, member: discord.Member,
                          minutes: app_commands.Range[int, 1, 40320]):
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
    await interaction.response.send_modal(PunishReasonModal("timeout", member.id, duration_minutes=minutes))

@bot.tree.command(name="untimeout", description="Снять таймаут с игрока")
@app_commands.describe(member="Игрок")
async def untimeout_command(interaction: discord.Interaction, member: discord.Member):
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
    try:
        await member.timeout(None, reason=f"Untimeout by {interaction.user}")
    except discord.Forbidden:
        return await interaction.response.send_message("Не удалось снять таймаут: нет прав у бота.", ephemeral=True)
    except discord.HTTPException:
        log.exception("untimeout failed")
        return await interaction.response.send_message("Ошибка Discord API, действие не выполнено.", ephemeral=True)
    add_punishment(interaction.guild.id, member.id, str(member), interaction.user.id,
                   str(interaction.user), "untimeout", "Таймаут снят модератором")
    log_action(interaction.guild.id, "mod_untimeout", actor=interaction.user, target=member)
    await log_mod_action(interaction.guild, "✅ Таймаут снят", discord.Color.green(),
                         f"{member} (`{member.id}`)", interaction.user, "Таймаут снят модератором")
    await interaction.response.send_message(f"✅ Таймаут с {member.mention} снят.", ephemeral=True)

@bot.tree.command(name="kick", description="Кикнуть игрока с сервера")
@app_commands.describe(member="Игрок")
async def kick_command(interaction: discord.Interaction, member: discord.Member):
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
    await interaction.response.send_modal(PunishReasonModal("kick", member.id))

@bot.tree.command(name="ban", description="Забанить игрока на сервере")
@app_commands.describe(member="Игрок")
async def ban_command(interaction: discord.Interaction, member: discord.Member):
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
    await interaction.response.send_modal(PunishReasonModal("ban", member.id))

@bot.tree.command(name="unban", description="Разбанить пользователя по ID")
@app_commands.describe(user_id="Discord ID пользователя")
async def unban_command(interaction: discord.Interaction, user_id: str):
    if not is_staff_interaction(interaction):
        return await interaction.response.send_message("Недостаточно прав.", ephemeral=True)
    user_id = user_id.strip()
    if not (user_id.isascii() and user_id.isdigit()):
        return await interaction.response.send_message("Некорректный ID.", ephemeral=True)
    try:
        await interaction.guild.unban(discord.Object(id=int(user_id)), reason=f"Unban by {interaction.user}")
    except discord.NotFound:
        return await interaction.response.send_message("Этот пользователь не забанен.", ephemeral=True)
    except discord.Forbidden:
        return await interaction.response.send_message("Не удалось разбанить: нет прав у бота.", ephemeral=True)
    target_name = f"ID {user_id}"
    try:
        fetched = await bot.fetch_user(int(user_id))
        target_name = str(fetched)
    except Exception:
        pass
    add_punishment(interaction.guild.id, user_id, target_name, interaction.user.id,
                   str(interaction.user), "unban", "Разбан")
    log_action(interaction.guild.id, "mod_unban", actor=interaction.user, details=target_name)
    await log_mod_action(interaction.guild, "✅ Разбан", discord.Color.green(),
                         f"{target_name} (`{user_id}`)", interaction.user, "Разбан")
    await interaction.response.send_message(f"✅ {target_name} разбанен.", ephemeral=True)

def replace_invite_cache(guild_id, uses_by_code):
    with _db() as conn:
        conn.execute("DELETE FROM invites_cache WHERE guild_id=?", (str(guild_id),))
        for code, uses in uses_by_code.items():
            conn.execute("INSERT INTO invites_cache(guild_id, code, uses) VALUES(?,?,?)",
                         (str(guild_id), str(code), int(uses)))

def get_invite_cache(guild_id):
    with _db() as conn:
        rows = conn.execute("SELECT code, uses FROM invites_cache WHERE guild_id=?",
                            (str(guild_id),)).fetchall()
    return {r["code"]: r["uses"] for r in rows}

def add_invite(guild_id, inviter_id, invited_id, code):
    with _db() as conn:
        conn.execute(
            "INSERT INTO invites(guild_id, inviter_id, invited_id, code, joined_at, left_at) VALUES(?,?,?,?,?,NULL)",
            (str(guild_id), str(inviter_id), str(invited_id), str(code), int(time.time())))

def mark_invite_left(guild_id, invited_id):
    with _db() as conn:
        conn.execute(
            "UPDATE invites SET left_at=? WHERE guild_id=? AND invited_id=? AND left_at IS NULL",
            (int(time.time()), str(guild_id), str(invited_id)))

def invite_stats(guild_id, inviter_id):
    with _db() as conn:
        row = conn.execute(
            "SELECT"
            " SUM(CASE WHEN left_at IS NULL OR left_at - joined_at > ? THEN 1 ELSE 0 END) AS total,"
            " SUM(CASE WHEN left_at IS NULL THEN 1 ELSE 0 END) AS active,"
            " SUM(CASE WHEN left_at IS NOT NULL AND left_at - joined_at > ? THEN 1 ELSE 0 END) AS gone"
            " FROM invites WHERE guild_id=? AND inviter_id=?",
            (INVITE_FAKE_SECONDS, INVITE_FAKE_SECONDS, str(guild_id), str(inviter_id))).fetchone()
    return (row["total"] or 0, row["active"] or 0, row["gone"] or 0)

def count_valid_invites(guild_id, inviter_id):
    total, _, _ = invite_stats(guild_id, inviter_id)
    return total

def top_recruiters(guild_id, limit=10):
    with _db() as conn:
        rows = conn.execute(
            "SELECT inviter_id,"
            " SUM(CASE WHEN left_at IS NULL OR left_at - joined_at > ? THEN 1 ELSE 0 END) AS invites,"
            " SUM(CASE WHEN left_at IS NULL THEN 1 ELSE 0 END) AS active"
            " FROM invites WHERE guild_id=?"
            " GROUP BY inviter_id HAVING invites > 0"
            " ORDER BY active DESC, invites DESC LIMIT ?",
            (INVITE_FAKE_SECONDS, str(guild_id), int(limit))).fetchall()
    return [dict(r) for r in rows]

_invite_perm_warned = False

def _has_invite_perms(guild):
    global _invite_perm_warned
    if guild.me is None or not guild.me.guild_permissions.manage_guild:
        if not _invite_perm_warned:
            log.warning("Учёт инвайтов: у бота нет права Manage Server — отслеживание отключено")
            _invite_perm_warned = True
        return False
    return True

async def collect_invites(guild):
    if not _has_invite_perms(guild):
        return
    try:
        invites = await guild.invites()
    except (discord.Forbidden, discord.HTTPException):
        log.exception("Не удалось загрузить инвайты сервера")
        return
    replace_invite_cache(guild.id, {inv.code: (inv.uses or 0) for inv in invites})

async def find_used_invite(guild):
    if not _has_invite_perms(guild):
        return None, None
    try:
        fresh = await guild.invites()
    except (discord.Forbidden, discord.HTTPException):
        log.exception("Не удалось получить инвайты при заходе")
        return None, None
    fresh_map = {inv.code: (inv.uses or 0) for inv in fresh}
    cached = get_invite_cache(guild.id)
    if not cached:
        return None, fresh_map
    used = None
    best_delta = 0
    for inv in fresh:
        delta = (inv.uses or 0) - cached.get(inv.code, 0)
        if delta > best_delta:
            used = inv
            best_delta = delta
    return used, fresh_map

async def award_invite_rewards(guild, inviter):
    total = count_valid_invites(guild.id, inviter.id)
    awarded = []
    for threshold, role_id in INVITE_REWARDS:
        if not role_id or total < threshold:
            continue
        role = guild.get_role(role_id)
        if role is None:
            log.warning("Награда за инвайты: роль %s (порог %s) не найдена", role_id, threshold)
            continue
        if role in inviter.roles:
            continue
        try:
            await inviter.add_roles(role, reason=f"PRDX: {threshold} приглашений")
        except (discord.Forbidden, discord.HTTPException):
            log.exception("Не удалось выдать награду за инвайты")
            continue
        awarded.append(role.name)
        log_action(guild.id, "invite_reward", target=inviter, details=f"{threshold}: {role.name}")
        await send_staff_log(guild, make_log_embed("🏆 Награда за приглашения", discord.Color.gold(),
            [("Кто", f"{inviter} (`{inviter.id}`)"),
             ("Порог", f"{threshold} приглашений (всего {total})"),
             ("Роль", role.mention)]))
    return awarded

async def handle_invite_join(member):
    guild = member.guild
    used, fresh_map = await find_used_invite(guild)
    if fresh_map is None:
        return
    replace_invite_cache(guild.id, fresh_map)
    if used is None or used.inviter is None:
        return
    inviter = used.inviter
    if inviter.id == member.id:
        log_action(guild.id, "invite_self_skipped", target=member, details=used.code)
        return
    add_invite(guild.id, inviter.id, member.id, used.code)
    log_action(guild.id, "invite_join", actor=inviter, target=member, details=used.code)
    await send_staff_log(guild, make_log_embed("📨 Приглашение", discord.Color.green(),
        [("Пригласил", f"{inviter} (`{inviter.id}`)"),
         ("Пришёл", f"{member} (`{member.id}`)"),
         ("Код инвайта", used.code)]))
    inviter_member = guild.get_member(inviter.id)
    if inviter_member is not None:
        await award_invite_rewards(guild, inviter_member)

def _format_member_text(template, member, fallback):
    try:
        return template.format(mention=member.mention, name=member.display_name,
                               username=member.name, server=member.guild.name)
    except (KeyError, IndexError, ValueError):
        return fallback

async def send_welcome(member):
    if not setting_bool("welcome_enabled", True):
        return
    channel_id = _config_id(member.guild, "welcome_channel", WELCOME_CHANNEL_ID)
    if not channel_id:
        return
    channel = member.guild.get_channel(channel_id)
    if channel is None:
        log.warning("welcome_channel=%s не найден", channel_id)
        return
    template = get_setting("welcome_text") or WELCOME_TEXT
    text = _format_member_text(template, member, f"Добро пожаловать, {member.mention}!")
    embed = discord.Embed(description=text, color=discord.Color.green())
    try:
        embed.set_thumbnail(url=member.display_avatar.url)
    except Exception:
        pass
    try:
        await channel.send(content=member.mention, embed=embed)
    except (discord.Forbidden, discord.HTTPException):
        log.exception("Не удалось отправить приветствие")

async def send_goodbye(member):
    if not setting_bool("goodbye_enabled", GOODBYE_ENABLED):
        return
    channel_id = _config_id(member.guild, "goodbye_channel", GOODBYE_CHANNEL_ID)
    if not channel_id:
        return
    channel = member.guild.get_channel(channel_id)
    if channel is None:
        log.warning("goodbye_channel=%s не найден", channel_id)
        return
    template = get_setting("goodbye_text") or GOODBYE_TEXT
    text = _format_member_text(template, member, f"{member.display_name} покинул сервер PARADOX.")
    embed = discord.Embed(description=text, color=discord.Color.dark_gray())
    try:
        await channel.send(embed=embed)
    except (discord.Forbidden, discord.HTTPException):
        log.exception("Не удалось отправить прощание")

async def push_invites(guild):
    if not API_SECRET_KEY:
        return
    try:
        top = []
        for row in top_recruiters(guild.id, limit=20):
            member = guild.get_member(int(row["inviter_id"]))
            user_name = str(member)[:100] if member else f"ID: {row['inviter_id']}"
            top.append({"user_id": row["inviter_id"], "user_name": user_name,
                        "invites": int(row["invites"]), "active": int(row["active"])})
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(timeout=timeout) as s:
            async with s.post(f"{WEBSITE_URL}/api/update-invites",
                              json={"guild_id": str(guild.id), "top": top, "complete": True},
                              headers=api_auth_headers()) as r:
                if r.status != 200:
                    log.error("update-invites HTTP %s", r.status)
    except Exception:
        log.exception("push_invites failed")

@bot.tree.command(name="invites", description="Показать статистику приглашений")
@app_commands.describe(user="Участник (смотреть других может только Ticket Staff)")
async def invites_command(interaction: discord.Interaction, user: discord.Member = None):
    if interaction.guild is None:
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    target = user or interaction.user
    if target.id != interaction.user.id and not is_staff_interaction(interaction):
        return await interaction.response.send_message("Смотреть приглашения других может только Ticket Staff.", ephemeral=True)
    total, active, gone = invite_stats(interaction.guild.id, target.id)
    lines = [f"**Приглашения {target.mention}**",
             f"Всего зашло: **{total}**",
             f"Активных: **{active}**",
             f"Ушло: **{gone}**"]
    for threshold, role_id in INVITE_REWARDS:
        if role_id and total < threshold:
            lines.append(f"До награды за {threshold}: ещё **{threshold - total}**")
            break
    await interaction.response.send_message("\n".join(lines)[:1900], ephemeral=True)

@bot.tree.command(name="top_recruiters", description="Топ-10 рекрутеров по активным приглашениям")
async def top_recruiters_command(interaction: discord.Interaction):
    if interaction.guild is None:
        return await interaction.response.send_message("Только на сервере.", ephemeral=True)
    rows = top_recruiters(interaction.guild.id, limit=10)
    if not rows:
        return await interaction.response.send_message("Данных о приглашениях пока нет.", ephemeral=True)
    lines = []
    for i, row in enumerate(rows, 1):
        member = interaction.guild.get_member(int(row["inviter_id"]))
        name = member.mention if member else f"`ID: {row['inviter_id']}`"
        lines.append(f"{i}. {name} — активных: **{row['active']}**, всего: **{row['invites']}**")
    await interaction.response.send_message("**Топ рекрутеров**\n" + "\n".join(lines)[:1900], ephemeral=True)

@bot.tree.command(name="invite_rewards", description="Показать награды за приглашения")
async def invite_rewards_command(interaction: discord.Interaction):
    lines = []
    for threshold, role_id in INVITE_REWARDS:
        if not role_id:
            lines.append(f"**{threshold}** приглашений — не настроено")
            continue
        role = interaction.guild.get_role(role_id) if interaction.guild else None
        lines.append(f"**{threshold}** приглашений — {role.mention if role else 'роль не найдена'}")
    await interaction.response.send_message("**Награды за приглашения**\n" + "\n".join(lines), ephemeral=True)

_spam_tracker = {}

@bot.listen("on_message")
async def antispam_listener(message: discord.Message):
    if message.author.bot or message.guild is None:
        return
    if not GUILD_ID or message.guild.id != GUILD_ID:
        return
    if not isinstance(message.author, discord.Member) or has_staff_perms(message.author):
        return
    channel = message.channel
    if isinstance(channel, discord.TextChannel) and channel.topic and any(tag in channel.topic for tag in TICKET_TOPIC_TAGS):
        return
    now = time.monotonic()
    stamps = _spam_tracker.setdefault(message.author.id, [])
    stamps.append(now)
    cutoff = now - SPAM_WINDOW_SECONDS
    while stamps and stamps[0] < cutoff:
        stamps.pop(0)
    if len(stamps) < SPAM_MESSAGE_LIMIT:
        return
    stamps.clear()
    reason = f"Авто-модерация: {SPAM_MESSAGE_LIMIT}+ сообщений за {int(SPAM_WINDOW_SECONDS)} сек"
    try:
        await message.author.timeout(datetime.timedelta(minutes=SPAM_TIMEOUT_MINUTES), reason=reason)
    except (discord.Forbidden, discord.HTTPException):
        log.exception("Антиспам: не удалось выдать таймаут")
        return
    duration = SPAM_TIMEOUT_MINUTES * 60
    add_punishment(message.guild.id, message.author.id, str(message.author), bot.user.id,
                   str(bot.user), "timeout", reason, duration, int(time.time()) + duration)
    log_action(message.guild.id, "antispam_timeout", target=message.author, details=reason)
    await log_mod_action(message.guild, "⏳ Антиспам: таймаут", discord.Color.orange(),
                         f"{message.author} (`{message.author.id}`)", bot.user, reason,
                         f"{SPAM_TIMEOUT_MINUTES} мин")

if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("DISCORD_TOKEN не задан в .env")
    init_db()
    bot.run(TOKEN, log_handler=None)

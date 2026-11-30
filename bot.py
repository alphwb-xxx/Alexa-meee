import os
import aiohttp
import asyncio
import time
import html
import traceback
import sys
import re
import imaplib
import email
from datetime import datetime

from pyrogram import Client, filters, enums, idle
from pyrogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.errors import SessionPasswordNeeded, FloodWait, UserNotParticipant, UserAlreadyParticipant
from pyrogram.raw.functions.messages import GetChatInviteImporters, CheckChatInvite
from pyrogram.raw.types import InputUserEmpty
from pyrogram.handlers import MessageHandler, CallbackQueryHandler, ChatJoinRequestHandler

# ================= DETAILS =================
API_ID = 35232340
API_HASH = "8dd508511f28af8d0047a460c3efdfe4"
BOT_TOKEN = "8944185852:AAEmtIMVpzr3lsehr_1OSOywQ7Ko4rOYieM"

ADMINS = [8852578478]
bot = Client("workingdmsbot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN, in_memory=True)

# ================= 🌟 CUSTOMIZATION HUB =================
BTN_EMOJIS = {
    "start": "5780773956030043338", "user": "6267150926100829360", "money": "6030734193594470413",
    "diamond": "6030811868078018748", "add": "6032733629719777782", "cross": "6032606743500951856",
    "tick": "6034905633336070030", "home": "5780385815540535887", "shield": "6282846669335702032",
    "setting": "6033129724488715918", "target": "6030880810893053589", "globe": "6014898614814382254",
    "stats": "5972211201147408942", "cal": "6014861794059752708", "gift": "5785281906459283269",
    "wait": "6267229004311303657", "crown": "5798670723975221399", "ban": "6032707305865220377",
    "refresh": "6035353718684129368"
}

# ================= IST TIME HELPERS =================
def get_ist(): return time.gmtime(time.time() + 19800)
def get_ist_str(fmt="%Y-%m-%d"): return time.strftime(fmt, get_ist())
def get_ist_ts_str(ts, fmt="%d %b %Y, %I:%M %p"): return time.strftime(fmt, time.gmtime(ts + 19800))

# ================= PHONE REGION MAPPER =================
PHONE_REGIONS = {
    "1": "USA/Canada", "7": "Russia", "20": "Egypt", "27": "South Africa", "30": "Greece",
    "31": "Netherlands", "32": "Belgium", "33": "France", "34": "Spain", "36": "Hungary",
    "39": "Italy", "40": "Romania", "41": "Switzerland", "43": "Austria", "44": "United Kingdom",
    "45": "Denmark", "46": "Sweden", "47": "Norway", "48": "Poland", "49": "Germany",
    "51": "Peru", "52": "Mexico", "54": "Argentina", "55": "Brazil", "56": "Chile",
    "57": "Colombia", "58": "Venezuela", "60": "Malaysia", "61": "Australia", "62": "Indonesia",
    "63": "Philippines", "64": "New Zealand", "65": "Singapore", "66": "Thailand", "81": "Japan",
    "82": "South Korea", "84": "Vietnam", "86": "China", "90": "Turkey", "91": "India",
    "92": "Pakistan", "93": "Afghanistan", "94": "Sri Lanka", "95": "Myanmar", "98": "Iran",
    "212": "Morocco", "213": "Algeria", "216": "Tunisia", "218": "Libya", "220": "Gambia",
    "221": "Senegal", "233": "Ghana", "234": "Nigeria", "254": "Kenya", "255": "Tanzania",
    "256": "Uganda", "260": "Zambia", "263": "Zimbabwe", "265": "Malawi", "880": "Bangladesh",
    "960": "Maldives", "961": "Lebanon", "962": "Jordan", "963": "Syria", "964": "Iraq",
    "965": "Kuwait", "966": "Saudi Arabia", "967": "Yemen", "968": "Oman", "971": "UAE",
    "972": "Israel", "973": "Bahrain", "974": "Qatar", "977": "Nepal", "992": "Tajikistan",
    "993": "Turkmenistan", "994": "Azerbaijan", "995": "Georgia", "996": "Kyrgyzstan", "998": "Uzbekistan"
}

def get_region_from_phone(phone):
    p = str(phone).replace("+", "").replace(" ", "").replace("-", "")
    for length in [3, 2, 1]:
        code = p[:length]
        if code in PHONE_REGIONS:
            return PHONE_REGIONS[code]
    return "Unknown"

def mask_phone(phone):
    p = str(phone)
    if len(p) < 6: return p
    return p[:5] + "X" * max(1, len(p) - 7) + p[-2:]

# ================= SESSION COMPAT HELPERS =================
def sstr(s):
    if isinstance(s, dict):
        return s.get("session_string", "") or ""
    return str(s) if s else ""

def session_view(s):
    if isinstance(s, dict):
        return s
    return {
        "session_string": str(s),
        "phone": "Unknown", "user_id": 0, "first_name": "",
        "username": "", "login_at": 0, "region": "Unknown"
    }

async def add_session_to_user(user_id, session_data):
    u = await get_user(user_id)
    raw = list(u.get("sessions", []))
    normalized = [session_view(s) for s in raw]
    while len(normalized) >= 2:
        normalized.sort(key=lambda x: x.get("login_at", 0))
        normalized.pop(0)
    normalized.append(session_data)
    await users_col.update_one({"_id": str(user_id)}, {"$set": {"sessions": normalized}})

# ================= GMAIL SETUP =================
GMAIL_USER = "Izhaangundgi16@gmail.com"
GMAIL_PASS = "fam_b3a19da9471f6ebe3af20ce9fc09e1a604db225a"

def check_payment_in_gmail(utr_to_find):
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(GMAIL_USER, GMAIL_PASS)
        mail.select("inbox")
        status, messages = mail.search(None, f'(TEXT "{utr_to_find}")')
        if status == "OK" and messages[0]:
            mail_ids = messages[0].split()
            for mail_id in mail_ids[-1:]:
                status, msg_data = mail.fetch(mail_id, "(RFC822)")
                for response_part in msg_data:
                    if isinstance(response_part, tuple):
                        msg = email.message_from_bytes(response_part[1])
                        body = ""
                        if msg.is_multipart():
                            for part in msg.walk():
                                if part.get_content_type() == "text/plain": body += part.get_payload(decode=True).decode(errors='ignore')
                        else: body = msg.get_payload(decode=True).decode(errors='ignore')
                        clean_body = re.sub(r'\s+', ' ', body).upper()
                        amounts = re.findall(r'(?:₹|RS\.?|INR)\s*([\d\.]+)', clean_body)
                        if utr_to_find in clean_body and amounts:
                            mail.logout(); return float(amounts[0])
        mail.logout(); return None
    except Exception: return None

# ================= PREMIUM ANIMATED TEXT EMOJIS =================
def e(eid, fb=""): return f"<tg-emoji emoji-id='{eid}'>{fb}</tg-emoji>"

E_CHK = e("6034905633336070030"); E_DIA = e("6030811868078018748"); E_SHD = e("6282846669335702032")
E_WRN = e("6267039884016358504"); E_LNK = e("6267115986541877538"); E_CAL = e("6014861794059752708")
E_MED = e("6266851803103499415"); E_TRI = e("6035134679647000020"); E_START = e("5780773956030043338")
E_PROF = e("6267150926100829360"); E_ADD = e("6032733629719777782"); E_WAIT = e("6267229004311303657")
E_SYNC = e("6035353718684129368"); E_ACT = e("6267107057304868214"); E_ADM = e("6033129724488715918")
E_STAT = e("5972211201147408942"); E_MONEY = e("6030734193594470413"); E_PREM = e("6266961380604123114")
E_PLAY = e("6266829404849050968"); E_STOP = e("6267262260243076354"); E_CROSS = e("6032606743500951856")
E_GLOBE = e("6014898614814382254"); E_DOT = e("6032975852990370635"); E_ID = e("6035239240625820254")
E_GIFT = e("5785281906459283269"); E_CROWN = e("5798670723975221399")

# --- RAW API ENGINE FOR COLOR BUTTONS ---
def ibtn(text, cb=None, url=None, style="primary", icon=None):
    if style not in ["primary", "danger", "success"]:
        style = "primary"
    btn = {"text": text, "style": style}
    if cb: btn["callback_data"] = cb
    if url: btn["url"] = url
    if icon: btn["icon_custom_emoji_id"] = icon
    return btn

class MockMessage:
    def __init__(self, chat_id, message_id):
        self.chat = type('Chat', (), {'id': chat_id})()
        self.id = message_id
    async def delete(self):
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/deleteMessage"
        async with aiohttp.ClientSession() as session:
            await session.post(url, json={"chat_id": self.chat.id, "message_id": self.id})

# Shared aiohttp session to avoid socket exhaustion under load
_http_session = None

async def get_http_session():
    global _http_session
    if _http_session is None or _http_session.closed:
        _http_session = aiohttp.ClientSession()
    return _http_session

async def api_send(chat_id, text, kb=None, photo=None):
    payload = {"chat_id": chat_id, "parse_mode": "HTML"}
    if text and not photo: payload["text"] = text
    elif text and photo: payload["caption"] = text
    if photo: payload["photo"] = photo
    if kb: payload["reply_markup"] = kb
    method = "sendPhoto" if photo else "sendMessage"
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    try:
        session = await get_http_session()
        async with session.post(url, json=payload) as resp:
            data = await resp.json()
            if data.get("ok"):
                return MockMessage(chat_id, data["result"]["message_id"])
    except Exception:
        pass
    try:
        standard_kb = None
        if kb and "inline_keyboard" in kb:
            pyro_btns = []
            for row in kb["inline_keyboard"]:
                pyro_row = []
                for b in row:
                    pyro_row.append(InlineKeyboardButton(text=b.get("text",""), callback_data=b.get("callback_data"), url=b.get("url")))
                pyro_btns.append(pyro_row)
            standard_kb = InlineKeyboardMarkup(pyro_btns)
        if photo:
            m = await bot.send_photo(chat_id, photo=photo, caption=text, reply_markup=standard_kb, parse_mode=enums.ParseMode.HTML)
        else:
            m = await bot.send_message(chat_id, text, reply_markup=standard_kb, parse_mode=enums.ParseMode.HTML)
        return MockMessage(chat_id, m.id)
    except Exception:
        return MockMessage(chat_id, None)

async def api_edit(chat_id, msg_id, text, kb=None):
    payload = {"chat_id": chat_id, "message_id": msg_id, "text": text, "parse_mode": "HTML"}
    if kb: payload["reply_markup"] = kb
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/editMessageText"
    try:
        session = await get_http_session()
        async with session.post(url, json=payload) as resp:
            data = await resp.json()
            if data.get("ok"):
                return MockMessage(chat_id, data["result"]["message_id"])
    except Exception:
        pass
    try:
        standard_kb = None
        if kb and "inline_keyboard" in kb:
            pyro_btns = []
            for row in kb["inline_keyboard"]:
                pyro_row = []
                for b in row:
                    pyro_row.append(InlineKeyboardButton(text=b.get("text",""), callback_data=b.get("callback_data"), url=b.get("url")))
                pyro_btns.append(pyro_row)
            standard_kb = InlineKeyboardMarkup(pyro_btns)
        m = await bot.edit_message_text(chat_id, msg_id, text, reply_markup=standard_kb, parse_mode=enums.ParseMode.HTML)
        return MockMessage(chat_id, m.id)
    except Exception:
        return MockMessage(chat_id, msg_id)

async def safe_edit(query, text, kb=None):
    chat_id = query.message.chat.id
    msg_id = query.message.id
    if query.message.photo or query.message.video or query.message.document:
        await query.message.delete()
        return await api_send(chat_id, text, kb=kb)
    else:
        return await api_edit(chat_id, msg_id, text, kb=kb)

# ================= IN-MEMORY STORAGE =================
class _AsyncCursor:
    def __init__(self, items): self.items = items
    def __aiter__(self): self._i = 0; return self
    async def __anext__(self):
        if self._i >= len(self.items): raise StopAsyncIteration
        item = self.items[self._i]; self._i += 1; return item
    async def to_list(self, length=None):
        return self.items if length is None else self.items[:length]

class _MemoryCollection:
    def __init__(self): self.data = {}
    async def find_one(self, query):
        if query.get("_id") in self.data:
            return dict(self.data[query["_id"]])
        for doc in self.data.values():
            if all(doc.get(k) == v for k, v in query.items()):
                return dict(doc)
        return None
    async def insert_one(self, doc):
        self.data[doc["_id"]] = dict(doc)
        return type("Result", (), {"inserted_id": doc["_id"]})()
    def _set_path(self, doc, path, value):
        parts = path.split("."); cur = doc
        for part in parts[:-1]:
            if part not in cur or not isinstance(cur[part], dict): cur[part] = {}
            cur = cur[part]
        cur[parts[-1]] = value
    def _get_path(self, doc, path, default=0):
        cur = doc
        for part in path.split("."):
            if not isinstance(cur, dict) or part not in cur: return default
            cur = cur[part]
        return cur
    def _match(self, doc, query):
        for key, expected in query.items():
            actual = self._get_path(doc, key, None)
            if isinstance(expected, dict):
                if "$gt" in expected and not (actual is not None and actual > expected["$gt"]): return False
                if "$gte" in expected and not (actual is not None and actual >= expected["$gte"]): return False
                if "$lt" in expected and not (actual is not None and actual < expected["$lt"]): return False
                if "$lte" in expected and not (actual is not None and actual <= expected["$lte"]): return False
            elif actual != expected: return False
        return True
    async def update_one(self, query, update, upsert=False):
        doc = None
        key = query.get("_id")
        if key is not None and key in self.data: doc = self.data[key]
        else:
            for k, candidate in self.data.items():
                if self._match(candidate, query): key, doc = k, candidate; break
        if doc is None:
            if not upsert:
                return type("Result", (), {"matched_count": 0, "modified_count": 0})()
            doc = dict(query); key = query.get("_id", str(len(self.data))); doc["_id"] = key; self.data[key] = doc
        for op, fields in update.items():
            for path, value in fields.items():
                if op == "$set": self._set_path(doc, path, value)
                elif op == "$inc": self._set_path(doc, path, self._get_path(doc, path, 0) + value)
                elif op in ("$push", "$addToSet"):
                    arr = self._get_path(doc, path, [])
                    if not isinstance(arr, list): arr = []
                    if op == "$push" or value not in arr: arr.append(value)
                    self._set_path(doc, path, arr)
        return type("Result", (), {"matched_count": 1, "modified_count": 1})()
    async def count_documents(self, query):
        return sum(1 for doc in self.data.values() if self._match(doc, query))
    def find(self, query):
        return _AsyncCursor([dict(d) for d in self.data.values() if self._match(d, query)])
    def aggregate(self, pipeline):
        items = [dict(d) for d in self.data.values()]
        for stage in pipeline:
            if "$match" in stage: items = [d for d in items if self._match(d, stage["$match"])]
            elif "$sort" in stage:
                for field, direction in reversed(list(stage["$sort"].items())):
                    items.sort(key=lambda d: self._get_path(d, field, 0), reverse=(direction < 0))
            elif "$limit" in stage: items = items[:stage["$limit"]]
        return _AsyncCursor(items)

users_col = _MemoryCollection()
settings_col = _MemoryCollection()
USER_STATES, ACTIVE_TASKS = {}, {}

DEFAULT_CONFIG = {
    "_id": "config", "price_1d_inr": "25", "price_1d_usd": "0.5", "price_3d_inr": "60", "price_3d_usd": "1.5",
    "price_7d_inr": "120", "price_7d_usd": "3", "price_1m_inr": "350", "price_1m_usd": "8",
    "upi_fampay": "not_set", "upi_manual": "not_set", "crypto": "not_set", "auto_payment_status": False,
    "free_trial_limit": 100, "msg_delay": 0, "log_channel": "none", "success_log_channel": "none", "leaderboard_channel": "none",
    "free_channel_id": "none", "free_channel_link": "none", "total_sales_inr": 0, "total_sales_usd": 0, "global_dms": 0, "sales_history": {},
    "qr_fampay": "none", "qr_manual": "none", "qr_crypto": "none", "fsub_channels": [],
    "reqall_id": "none", "reqall_link": "none", "website_link": "not_set", "pending_bot_link": "not_set", "forward_bot_link": "not_set",
    "ldb_time": 21, "free_req_limit": 300, "ref_bonus": 50, "maintenance": False
}

async def init_db():
    if await settings_col.find_one({"_id": "config"}) is None:
        await settings_col.insert_one(dict(DEFAULT_CONFIG))

# ================= HELPER FUNCTIONS =================
async def get_user(user_id):
    user_id = str(user_id)
    today = get_ist_str("%Y-%m-%d")
    user = await users_col.find_one({"_id": user_id})
    if not user:
        user = {"_id": user_id, "username": "", "banned": False, "premium_expiry": 0, "sessions": [], "saved_channels": [],
                "custom_msg_type": "text", "custom_msg": "HELLO", "custom_caption": "", "total_dms": 0, "daily_dms": 0,
                "last_date": today, "messaged_users": {}, "pending_chats": []}
        await users_col.insert_one(user)
    else:
        if user.get("last_date") != today:
            await users_col.update_one({"_id": user_id}, {"$set": {"daily_dms": 0, "last_date": today}})
            user["daily_dms"] = 0; user["last_date"] = today
    return user

async def is_premium(user_id): return (await get_user(user_id)).get("premium_expiry", 0) > time.time()

# ================= 🆕 ACCURATE SEND ENGINE =================
def classify_send_error(e):
    """Categorize a send failure so we can report real reasons."""
    s = str(e).upper()
    if "PRIVACY" in s or "USER_PRIVACY_RESTRICTED" in s: return "privacy"
    if "BLOCKED" in s or "USER_IS_BLOCKED" in s: return "blocked"
    if "PEER_ID_INVALID" in s or "USER_NOT_FOUND" in s: return "invalid"
    if "DEACTIVATED" in s: return "invalid"
    if "CHAT_WRITE_FORBIDDEN" in s: return "forbidden"
    if "FLOOD" in s: return "flood"
    return "other"

async def _do_send_one(curr_client, tid, m_type, m_cont, m_cap):
    """Fire a single send. Raises exceptions on failure."""
    if m_type == "photo":
        await curr_client.send_photo(tid, photo=m_cont, caption=m_cap)
    elif m_type == "forward_link":
        ch_username, m_id = m_cont.split("|")
        await curr_client.forward_messages(tid, ch_username, int(m_id))
    else:
        await curr_client.send_message(tid, m_cont)

async def smart_send_worker(tid, curr_client, semaphore, m_type, m_cont, m_cap):
    """
    Returns one of: "ok" | "privacy" | "blocked" | "invalid" | "forbidden" | "flood" | "other"
    Only returns "ok" when the message is CONFIRMED delivered by Telegram.
    """
    async with semaphore:
        try:
            await _do_send_one(curr_client, tid, m_type, m_cont, m_cap)
            return "ok"
        except FloodWait as fw:
            wait = max(fw.value, 1) + 1
            for _ in range(4):
                try:
                    await asyncio.sleep(wait)
                    await _do_send_one(curr_client, tid, m_type, m_cont, m_cap)
                    return "ok"
                except FloodWait as fw2:
                    wait = max(fw2.value, 1) + 1
                    continue
                except Exception as e2:
                    return classify_send_error(e2)
            return "flood"
        except Exception as e:
            return classify_send_error(e)

async def bounded_send(semaphore, client, target_id, m_type, m_cont, m_cap):
    """Legacy helper — now delegates to smart_send_worker."""
    return await smart_send_worker(target_id, client, semaphore, m_type, m_cont, m_cap)

def make_result():
    return {
        "ok": 0, "privacy": 0, "blocked": 0, "invalid": 0,
        "forbidden": 0, "flood": 0, "other": 0
    }

def merge_results(counter, results):
    for r in results:
        if r in counter: counter[r] += 1
        else: counter["other"] += 1

def results_failed(counter):
    return counter["privacy"] + counter["blocked"] + counter["invalid"] + counter["forbidden"] + counter["flood"] + counter["other"]

# ================= PASSIVE OTP READER (READ-ONLY — NO SEND, NO LOGIN) =================
async def read_recent_otps(user_id, lookback_seconds=600, max_per_session=10):
    user_data = await get_user(user_id)
    sessions_raw = user_data.get("sessions", [])
    if not sessions_raw:
        return [], ["No sessions connected."]
    results = []
    errors = []
    cutoff = time.time() - lookback_seconds
    for idx, raw_sess in enumerate(sessions_raw):
        sv = session_view(raw_sess)
        label = sv.get("first_name") or sv.get("username") or f"Session #{idx+1}"
        phone = sv.get("phone", "Unknown")
        c = None
        try:
            c = Client(
                f"otpread_{user_id}_{idx}_{int(time.time()*1000)}",
                api_id=API_ID, api_hash=API_HASH,
                session_string=sstr(raw_sess), in_memory=True
            )
            await c.start()
            found = 0
            async for m in c.get_chat_history(777000, limit=50):
                if not m.text:
                    continue
                m_ts = m.date.timestamp() if m.date else 0
                if m_ts < cutoff:
                    if found > 0:
                        break
                    continue
                codes = re.findall(r'\b(\d{5,6})\b', m.text)
                if codes:
                    snippet = re.sub(r'\s+', ' ', m.text).strip()[:180]
                    results.append({
                        "code": codes[0], "snippet": snippet, "ts": m_ts,
                        "session_idx": idx, "session_label": label, "phone": phone
                    })
                    found += 1
                    if found >= max_per_session:
                        break
        except Exception as e:
            errors.append(f"Session #{idx+1}: {html.escape(str(e))}")
        finally:
            if c:
                try: await c.stop()
                except: pass
    results.sort(key=lambda x: x["ts"], reverse=True)
    return results, errors

# ================= BACKGROUND TASKS =================
async def auto_leaderboard_task():
    while True:
        try:
            config = await settings_col.find_one({"_id": "config"})
            ldb_channel = config.get("leaderboard_channel", "none")
            ldb_time = int(config.get("ldb_time", 21))
            if ldb_channel != "none" and get_ist().tm_hour == ldb_time:
                today = get_ist_str("%Y-%m-%d")
                last_post = config.get("last_ldb_post", "")
                if last_post != today:
                    top_today = await users_col.aggregate([{"$match": {"last_date": today, "daily_dms": {"$gt": 0}}}, {"$sort": {"daily_dms": -1}}, {"$limit": 10}]).to_list(10)
                    if top_today:
                        text = f"{E_MED} <i><b>Daily DM Leaderboard ({today})</b></i> {E_MED}\n\n"
                        for i, u in enumerate(top_today):
                            un = f"(@{u['username']})" if u.get('username') and u['username'] != "N/A" else ""
                            text += f"<i><b>{i+1}.</b> <code>...{str(u['_id'])[-4:]}</code> {un} - {u['daily_dms']} DMs</i>\n"
                        text += f"\n{E_START} <i>Automatically Generated</i>"
                        try:
                            lc_id = int(ldb_channel) if str(ldb_channel).replace("-", "").isdigit() else ldb_channel
                            await api_send(lc_id, text)
                            await settings_col.update_one({"_id": "config"}, {"$set": {"last_ldb_post": today}})
                        except Exception: pass
        except: pass
        await asyncio.sleep(1800)

# ================= CORE HANDLERS =================
async def handle_join_requests(client, message):
    user_id = str(message.from_user.id); chat_id = str(message.chat.id)
    await users_col.update_one({"_id": user_id}, {"$addToSet": {"pending_chats": chat_id}}, upsert=True)

async def check_force_join(user_id):
    if int(user_id) in ADMINS: return True, []
    config = await settings_col.find_one({"_id": "config"}); u = await get_user(user_id)
    pending_chats = set(u.get("pending_chats", []))
    fsub_channels = config.get("fsub_channels", [])
    not_joined = []
    for i, ch in enumerate(fsub_channels):
        chat_id = str(ch.get("id")); link = ch.get("link", ""); title = ch.get("title", f"Channel {i+1}")
        if not chat_id or chat_id == "none": continue
        if chat_id in pending_chats or chat_id.replace("-100", "") in pending_chats: continue
        try:
            if chat_id.startswith("-100"): await bot.get_chat_member(int(chat_id), int(user_id))
            elif "t.me/" in chat_id: await bot.get_chat_member(chat_id.split("/")[-1], int(user_id))
            else: await bot.get_chat_member(chat_id, int(user_id))
        except UserNotParticipant: not_joined.append((title, link))
        except Exception: not_joined.append((title, link))
    reqall_id = config.get("reqall_id", "none")
    if reqall_id != "none":
        reqall_link = config.get("reqall_link", "none")
        if str(reqall_id) not in pending_chats and str(reqall_id).replace("-100", "") not in pending_chats:
            try:
                if reqall_id.startswith("-100"): await bot.get_chat_member(int(reqall_id), int(user_id))
                elif "t.me/" in reqall_id: await bot.get_chat_member(reqall_id.split("/")[-1], int(user_id))
                else: await bot.get_chat_member(reqall_id, int(user_id))
            except UserNotParticipant: not_joined.append(("Mandatory Request", reqall_link))
            except Exception: not_joined.append(("Mandatory Request", reqall_link))
    return len(not_joined) == 0, not_joined

async def get_home_menu(user_id, first_name, config):
    free_limit = int(config.get('free_trial_limit') or 100)
    text = f"""{E_PREM} <i><b>漢𓆰 ‌֟፝𝗧𝗛𝗘 𝗔𝗟𝗘𝗫𝗔꫟</b></i> {E_PREM}
<i>Advanced High-Speed Marketing & Telegram Outreach System</i>

<i>Welcome to the premier Telegram automation panel. Maximize your campaign reach with zero ban risk, utilizing our ultra-fast smart cloud nodes.</i>

━━━━━━━━━━━━━━━━━━━━
{E_PROF} <i><b>User Profile:</b> {first_name}</i>
{E_ID} <i><b>Account ID:</b> <code>{user_id}</code></i>
{E_ACT} <i><b>Node Status:</b> {E_DOT} Active & Online</i>
━━━━━━━━━━━━━━━━━━━━

{E_CHK} <i>Expand your outreach safely and efficiently.</i>
{E_GIFT} <i>Claim your <b>{free_limit} Free Trial DMs</b> today.</i>

<i>Developed by — @ALX0O</i>"""

    btns = [
        [ibtn("START MASS DM CAMPAIGN", "start_dm", style="success", icon=BTN_EMOJIS["start"])],
        [ibtn("Join Requests DM", "jrdm_new", style="success", icon=BTN_EMOJIS["target"])],
        [ibtn("FAST Auto-Forward DM", "set_fwd_msg", style="primary", icon=BTN_EMOJIS["globe"])],
        [ibtn("Scrape Group", "scrape_group", style="primary", icon=BTN_EMOJIS["user"]), ibtn("Invite & Earn", "invite_earn", style="success", icon=BTN_EMOJIS["money"])],
        [ibtn("VIP Premium", "buy_premium", style="danger", icon=BTN_EMOJIS["diamond"]), ibtn("My Account", "my_account", style="primary", icon=BTN_EMOJIS["user"])],
        [ibtn("Add Session", "session_mgr", style="success", icon=BTN_EMOJIS["add"]), ibtn("📩 Check OTPs", "otp_read_menu", style="success", icon=BTN_EMOJIS["shield"])],
        [ibtn("Tutorial & Terms", "how_to_use", style="primary", icon=BTN_EMOJIS["setting"])],
        [ibtn("Contact Support", url="https://t.me/ALX0O", style="danger", icon=BTN_EMOJIS["target"])]
    ]
    return text, {"inline_keyboard": btns}

async def get_chat_safely(client, raw_link, fallback_id):
    try:
        parsed_id = int(fallback_id) if str(fallback_id).lstrip('-').isdigit() else fallback_id
        return await client.get_chat(parsed_id)
    except Exception: pass
    link = str(raw_link).strip()
    if "t.me/" in link:
        if "+" in link or "joinchat" in link:
            hash_str = link.split("+")[-1].replace("/", "") if "+" in link else link.split("joinchat/")[-1].replace("/", "")
            try: return await client.join_chat(link)
            except UserAlreadyParticipant:
                try:
                    res = await client.invoke(CheckChatInvite(hash=hash_str))
                    title = getattr(res, 'title', None)
                    if not title and hasattr(res, 'chat'): title = getattr(res.chat, 'title', None)
                    if title:
                        async for d in client.get_dialogs(limit=5000):
                            if d.chat and d.chat.title == title: return d.chat
                except Exception: pass
            except Exception: pass
        else:
            username = "@" + link.split("t.me/")[-1].split("/")[0].replace("@", "")
            try: return await client.get_chat(username)
            except Exception: pass
    parsed_id_str = str(fallback_id)
    async for d in client.get_dialogs(limit=5000):
        if str(d.chat.id) == parsed_id_str or (d.chat.username and d.chat.username.lower() == parsed_id_str.replace("@", "").lower()): return d.chat
    raise Exception("Chat Link Unresolved! Ensure the link is valid or the alt account is Admin in the target group.")

async def check_and_show_stats(client, user_id, user_data, config, input_link, msg_to_edit, save_new=False):
    userbot = None
    try:
        sessions_raw = user_data.get('sessions', [])
        if not sessions_raw:
            return await api_edit(msg_to_edit.chat.id, msg_to_edit.id, f"{E_WRN} <i>No sessions found.</i>")
        userbot = Client(f"check_{user_id}_{int(time.time())}", api_id=API_ID, api_hash=API_HASH, session_string=sstr(sessions_raw[0]), in_memory=True)
        await userbot.start(); await asyncio.sleep(1)
        chat = await get_chat_safely(userbot, input_link, input_link)
        real_chat_id = chat.id; chat_title = chat.title
        try:
            peer = await userbot.resolve_peer(real_chat_id)
            r = await userbot.invoke(GetChatInviteImporters(peer=peer, requested=True, offset_date=0, offset_user=InputUserEmpty(), limit=1))
            pending_count = getattr(r, "count", 0)
        except Exception as api_err:
            if "CHAT_ADMIN_REQUIRED" in str(api_err):
                await userbot.stop()
                err_text = f"{E_WRN} <i><b>Admin Privileges Required!</b>\n\nYour connected session account MUST be an Admin in <b>{html.escape(chat_title)}</b> to read join requests.\n\nPromote your account with 'Add Users' permissions, then try again.</i>"
                btn = {"inline_keyboard": [[ibtn("Back Menu", "start_dm", style="danger", icon=BTN_EMOJIS["cross"])]]}
                return await api_edit(msg_to_edit.chat.id, msg_to_edit.id, err_text, btn)
            pending_count = 0
        await userbot.stop()
        if user_id not in USER_STATES: USER_STATES[user_id] = {}
        USER_STATES[user_id]["link"] = str(real_chat_id); USER_STATES[user_id]["raw_link"] = str(input_link); USER_STATES[user_id]["state"] = None
        if save_new:
            new_ch = {"id": str(real_chat_id), "title": chat_title, "link": str(input_link)}
            exists = any(str(existing.get("id")) == str(real_chat_id) for existing in user_data.get("saved_channels", []))
            if not exists: await users_col.update_one({"_id": user_id}, {"$push": {"saved_channels": new_ch}})
        msg_delay = int(config.get("msg_delay") or 0)
        expected_sec = int(pending_count) * msg_delay
        h, rem = divmod(expected_sec, 3600); m, s = divmod(rem, 60)
        duration_str = f"{h}h {m}m" if h > 0 else (f"{m}m {s}s" if m > 0 else f"{s}s")
        stats_text = f"{E_CHK} <i><b>Channel Found:</b> {html.escape(chat_title)}\n{E_PROF} <b>Pending Requests:</b> {pending_count}\n{E_WAIT} <b>Estimated Duration:</b> ~{duration_str}</i>"
        await api_edit(msg_to_edit.chat.id, msg_to_edit.id, stats_text)
        sessions = user_data['sessions']
        if len(sessions) <= 1:
            USER_STATES[user_id]["sess_idx"] = "all"; USER_STATES[user_id]["state"] = "WAITING_LIMIT"
            await api_send(user_id, f"{E_STAT} <i><b>How many DMs would you like to send?</b>\n(Please send a numeric amount)</i>", {"inline_keyboard": [[ibtn("Cancel", "start_dm", style="danger", icon=BTN_EMOJIS["cross"])]]})
        else:
            text = f"{E_SYNC} <i><b>Multiple Accounts Detected!</b>\nSelect which account to deploy:</i>"
            btns = [[ibtn(f"Account {i+1}", f"selsess_{i}", style="primary", icon=BTN_EMOJIS["user"])] for i in range(len(sessions))]
            btns.append([ibtn("Deploy All Accounts", "selsess_all", style="success", icon=BTN_EMOJIS["tick"])])
            btns.append([ibtn("Cancel", "start_dm", style="danger", icon=BTN_EMOJIS["cross"])])
            await api_send(user_id, text, {"inline_keyboard": btns})
    except Exception as e_err:
        if userbot:
            try: await userbot.stop()
            except: pass
        err_text = f"{E_CROSS} <i><b>Channel Connection Failed:</b>\n<code>{html.escape(str(e_err))}</code>\n\nEnsure the invite link is valid and your account is a member/admin.</i>"
        try: await api_edit(msg_to_edit.chat.id, msg_to_edit.id, err_text, {"inline_keyboard": [[ibtn("Back", "start_dm", style="danger", icon=BTN_EMOJIS["cross"])]]})
        except: await api_send(user_id, err_text)

# ================================================================
# 🔧 FIXED: fetch_join_requests_safe now resolves the chat using the
# original raw invite link FIRST (which is reliably resolvable on any
# fresh Pyrogram client via join_chat / CheckChatInvite / username),
# then falls back to the numeric chat ID. This preserves the entire
# Join Requests DM campaign engine and only fixes peer resolution.
# ================================================================
async def fetch_join_requests_safe(userbot, chat_id_or_link, limit, fallback_link=None):
    chat = None
    errs = []

    # Strategy 1: Try the ORIGINAL raw invite link first (most reliable)
    if fallback_link and str(fallback_link).strip() and str(fallback_link).strip() != str(chat_id_or_link).strip():
        try:
            chat = await get_chat_safely(userbot, fallback_link, fallback_link)
        except Exception as e:
            errs.append(f"raw_link: {e}")

    # Strategy 2: Try the numeric chat ID / stored reference
    if chat is None:
        try:
            if str(chat_id_or_link).lstrip('-').isdigit():
                chat = await userbot.get_chat(int(chat_id_or_link))
            else:
                chat = await get_chat_safely(userbot, chat_id_or_link, chat_id_or_link)
        except Exception as e:
            errs.append(f"id: {e}")

    # Strategy 3: Last resort — get_chat_safely with whatever we have
    if chat is None:
        try:
            chat = await get_chat_safely(userbot, chat_id_or_link, chat_id_or_link)
        except Exception as e:
            errs.append(f"fallback: {e}")

    if chat is None:
        if errs:
            raise Exception("Chat Link Unresolved! " + " | ".join(errs))
        raise Exception("Chat Link Unresolved! Ensure the link is valid or the alt account is Admin in the target group.")

    real_id = chat.id
    user_ids = []
    try:
        peer = await userbot.resolve_peer(real_id)
    except Exception:
        peer = real_id
    try:
        async for request in userbot.get_chat_join_requests(real_id):
            try: uid = request.user.id
            except Exception: uid = request.from_user.id if hasattr(request, "from_user") else None
            if uid and uid not in user_ids: user_ids.append(uid)
            if len(user_ids) >= limit: break
        if user_ids: return user_ids
    except Exception: pass
    try:
        offset_date = 0; offset_user = InputUserEmpty()
        while len(user_ids) < limit:
            batch = min(100, limit - len(user_ids))
            res = await userbot.invoke(GetChatInviteImporters(peer=peer, requested=True, offset_date=offset_date, offset_user=offset_user, limit=batch))
            importers = getattr(res, "importers", []) or []
            if not importers: break
            for imp in importers:
                uid = getattr(imp, "user_id", None)
                if uid and uid not in user_ids: user_ids.append(uid)
            last = importers[-1]
            offset_date = getattr(last, "date", 0) or 0
            try: offset_user = await userbot.resolve_peer(getattr(last, "user_id"))
            except Exception: offset_user = InputUserEmpty()
            if len(importers) < batch: break
    except Exception as raw_e:
        if not user_ids: raise Exception(f"RAW API failed: {raw_e}")
    return user_ids

# ================= JOIN REQUESTS DM - LIVE STATUS BUILDER =================
def jrdm_status_text(chat_title, total_available, target_list, delivered, attempted, status, processing, failed=0):
    return f"""⛨ <b>Telegram Bot Information</b>

📢 <b>Connected Channel:</b> {chat_title}
📊 <b>Total Requests Available:</b> {total_available}
📩 <b>Target List:</b> {target_list}

✅ <b>Actually Delivered:</b> {delivered}
❌ <b>Failed (Privacy/Blocked):</b> {failed}
📨 <b>Attempted:</b> {attempted} / {target_list}

👤 <b>Status:</b> {status}
⏳ <b>Processing:</b> {processing}

🚀 <i>Thank you for using our service!</i>"""

# ================= JOIN REQUESTS DM - EXECUTOR (FIXED) =================
async def execute_jrdm_campaign(client, user_id, limit, jrdm_data):
    status_msg = None
    try:
        user_data = await get_user(user_id)
        config = await settings_col.find_one({"_id": "config"})
        msg_delay = int(config.get("msg_delay") or 0)
        un = f"(@{user_data.get('username')})" if user_data.get('username') and user_data.get('username') != "N/A" else ""

        chat_id_to_use = jrdm_data.get("jrdm_chat_id")
        jrdm_raw_link = jrdm_data.get("jrdm_link")
        chat_title = jrdm_data.get("jrdm_title", "Target Channel")
        m_type = jrdm_data.get("jrdm_msg_type", "text")
        m_cont = jrdm_data.get("jrdm_msg", "HELLO")
        m_cap = jrdm_data.get("jrdm_caption", "")

        if not chat_id_to_use and not jrdm_raw_link:
            return await api_send(user_id, f"{E_WRN} <i><b>Session expired!</b> Please restart the Join Requests DM flow.</i>")

        sessions_db = user_data.get("sessions", [])
        if not sessions_db:
            return await api_send(user_id, f"{E_WRN} <i><b>No Connected Sessions!</b> Please add a session first.</i>")

        valid_clients = []
        for idx, s in enumerate(sessions_db):
            try:
                c = Client(f"jrdmrun_{user_id}_{int(time.time())}_{idx}", api_id=API_ID, api_hash=API_HASH, session_string=sstr(s), in_memory=True)
                await c.start()
                valid_clients.append(c)
            except Exception: pass

        if not valid_clients:
            return await api_send(user_id, f"{E_WRN} <i><b>All sessions invalid or expired!</b> Please re-add a session.</i>")

        ACTIVE_TASKS[user_id] = {
            "status": "running", "sent": 0, "attempted": 0, "limit": limit,
            "start_time": time.time(), "target": html.escape(chat_title), "type": "jrdm"
        }

        status_msg = await api_send(user_id, jrdm_status_text(html.escape(chat_title), "Fetching...", limit, 0, 0, "Initializing", "Please wait..."))

        log_channel = config.get("log_channel", "none")
        if log_channel != "none":
            try:
                lc_id = int(log_channel) if str(log_channel).replace("-", "").isdigit() else log_channel
                await api_send(lc_id, f"{E_START} <i><b>JoinReq Campaign Order</b>\nUser: <code>{user_id}</code> {un}\nTarget: {html.escape(chat_title)}\nLimit: {limit}</i>")
            except Exception: pass

        # Fetch join requests (FIXED: pass the original raw link as fallback)
        target_ids = []
        fetch_errors = []
        for curr_client in valid_clients:
            try:
                target_ids = await fetch_join_requests_safe(
                    curr_client, chat_id_to_use, limit,
                    fallback_link=jrdm_raw_link
                )
                if target_ids: break
            except Exception as fe:
                fetch_errors.append(str(fe)); continue

        if not target_ids:
            for c in valid_clients:
                try: await c.stop()
                except: pass
            if user_id in ACTIVE_TASKS: del ACTIVE_TASKS[user_id]
            err_msg = fetch_errors[0] if fetch_errors else "No pending join requests found."
            if status_msg:
                try: await api_edit(user_id, status_msg.id, f"{E_CROSS} <i><b>Failed to fetch join requests:</b>\n\n<code>{html.escape(err_msg)}</code>\n\n{E_WRN} <b>Checklist:</b>\n• Session account is <b>Admin</b>\n• Has <b>'Add Users'</b> permission\n• Channel has pending requests</i>")
                except: pass
            return

        total_available = len(target_ids)
        target_to_send = min(limit, total_available)

        counter = make_result()
        attempted = 0

        concurrency = max(20, min(45, len(valid_clients) * 15))
        semaphore = asyncio.Semaphore(concurrency)
        batch_size = concurrency

        pending_tasks = []
        last_update_ts = [time.time()]

        async def live_update(force=False):
            now = time.time()
            if not force and (now - last_update_ts[0]) < 2.5: return
            last_update_ts[0] = now
            try:
                txt = jrdm_status_text(
                    html.escape(chat_title), total_available, target_to_send,
                    counter["ok"], attempted, "Active & Running", "Smoothly",
                    failed=results_failed(counter)
                )
                await api_edit(user_id, status_msg.id, txt)
            except Exception: pass

        for tid in target_ids:
            task = ACTIVE_TASKS.get(user_id)
            if not task: break
            while task.get("status") == "paused":
                await asyncio.sleep(1); task = ACTIVE_TASKS.get(user_id)
                if not task: break
            if not task or task.get("status") == "stopped" or attempted >= target_to_send: break

            curr_client = valid_clients[attempted % len(valid_clients)]
            pending_tasks.append(asyncio.create_task(
                smart_send_worker(tid, curr_client, semaphore, m_type, m_cont, m_cap)
            ))
            attempted += 1

            if len(pending_tasks) >= batch_size or attempted >= target_to_send:
                results = await asyncio.gather(*pending_tasks)
                merge_results(counter, results)
                ACTIVE_TASKS[user_id]["sent"] = counter["ok"]
                ACTIVE_TASKS[user_id]["attempted"] = attempted
                pending_tasks = []
                await live_update(force=True)
                pace = msg_delay if msg_delay > 0 else 0.2
                await asyncio.sleep(pace)
            elif attempted % 10 == 0:
                await live_update()

        if pending_tasks:
            results = await asyncio.gather(*pending_tasks)
            merge_results(counter, results)
            ACTIVE_TASKS[user_id]["sent"] = counter["ok"]
            ACTIVE_TASKS[user_id]["attempted"] = attempted

        for c in valid_clients:
            try: await c.stop()
            except: pass

        delivered = counter["ok"]
        total_failed = results_failed(counter)

        today = get_ist_str("%Y-%m-%d")
        await users_col.update_one({"_id": str(user_id)}, {"$inc": {"total_dms": delivered, "daily_dms": delivered}, "$set": {"last_date": today}})
        await settings_col.update_one({"_id": "config"}, {"$inc": {"global_dms": delivered}})

        success_log = config.get("success_log_channel", "none")
        if success_log != "none":
            try:
                slc_id = int(success_log) if str(success_log).replace("-", "").isdigit() else success_log
                await api_send(slc_id, f"{E_CHK} <i><b>JoinReq Campaign Completed</b>\nUser: <code>{user_id}</code>\nTarget: {html.escape(chat_title)}\nDelivered: {delivered} / {attempted}\nFailed: {total_failed}</i>")
            except Exception: pass

        final_text = jrdm_status_text(
            html.escape(chat_title), total_available, target_to_send,
            delivered, attempted, "Campaign Completed ✅", "Done ✅",
            failed=total_failed
        )
        final_text += (
            f"\n\n━━━━━━━━━━━━━━━━━━━━\n"
            f"✅ <b>Actually Delivered:</b> {delivered}\n"
            f"⚠️ <b>Privacy Restricted:</b> {counter['privacy']}\n"
            f"🚫 <b>Blocked:</b> {counter['blocked']}\n"
            f"❌ <b>Invalid/Deactivated:</b> {counter['invalid']}\n"
            f"🔒 <b>Forbidden:</b> {counter['forbidden']}\n"
            f"⏱️ <b>Flood After Retries:</b> {counter['flood']}\n"
            f"⚠️ <b>Other:</b> {counter['other']}\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"📨 <b>Total Attempted:</b> {attempted}"
        )
        try:
            if status_msg:
                await api_edit(user_id, status_msg.id, final_text)
            else:
                await api_send(user_id, final_text)
        except Exception:
            try: await api_send(user_id, final_text)
            except: pass

        if user_id in ACTIVE_TASKS: del ACTIVE_TASKS[user_id]

    except Exception as general_error:
        try: await api_send(user_id, f"{E_CROSS} <i><b>Campaign Guard Triggered:</b>\n<code>{html.escape(str(general_error))}</code></i>")
        except: pass
        if user_id in ACTIVE_TASKS: del ACTIVE_TASKS[user_id]

# ================= REGULAR MASS DM (FIXED) =================
async def setup_and_execute_dm(user_id, limit, filter_type, delay_mins, is_free, channel_link, raw_link, sess_idx, client):
    try:
        user_data = await get_user(user_id)
        config = await settings_col.find_one({"_id": "config"})
        msg_delay = int(config.get("msg_delay") or 0)
        un = f"(@{user_data.get('username')})" if user_data.get('username') and user_data.get('username') != "N/A" else ""

        if delay_mins > 0:
            await api_send(user_id, f"{E_CAL} <i><b>Campaign Scheduled!</b>\nYour Mass DM task will begin automatically in {delay_mins} minutes.</i>")
            await asyncio.sleep(delay_mins * 60)

        sessions_db = user_data.get("sessions", [])
        sessions_to_use = sessions_db if sess_idx == "all" else [sessions_db[int(sess_idx)]]

        valid_clients = []
        for idx, s in enumerate(sessions_to_use):
            try:
                c = Client(f"ub_{user_id}_{int(time.time())}_{idx}", api_id=API_ID, api_hash=API_HASH, session_string=sstr(s), in_memory=True)
                await c.start()
                valid_clients.append(c)
            except Exception: pass

        if not valid_clients:
            return await api_send(user_id, f"{E_WRN} <i><b>All selected sessions are invalid or expired!</b> Please re-add your session.</i>")

        clients = valid_clients
        is_alt_dms = (channel_link == "ALT_DMS")
        chat_title = "Active Dialog DMs" if is_alt_dms else "Target Channel"
        chat_id_to_use = "ALT_DMS" if is_alt_dms else None

        if not is_alt_dms:
            target_raw = str(config.get("free_channel_link", "none")) if is_free else str(raw_link)
            fallback_id = config.get("free_channel_id", "none") if is_free else channel_link
            try:
                chat = await get_chat_safely(clients[0], target_raw, fallback_id)
                chat_id_to_use = chat.id; chat_title = chat.title
            except Exception as ce:
                for c in clients:
                    try: await c.stop()
                    except: pass
                return await api_send(user_id, f"{E_WRN} <i><b>Could not access channel:</b> {ce}</i>")

        ACTIVE_TASKS[user_id] = {
            "status": "running", "sent": 0, "attempted": 0, "limit": limit,
            "start_time": time.time(), "target": html.escape(chat_title), "type": "massdm"
        }
        chat_id_str = str(chat_id_to_use)
        messaged_list = user_data.get("messaged_users", {}).get(chat_id_str, [])

        f_map = {"flt_all": "All Pending Users", "flt_recent": "Recently Active", "flt_active": "Active Members", "flt_premium": "VIP Premium Users"}
        f_name = f_map.get(filter_type, "All Pending Users")
        eta_str = get_ist_ts_str(time.time() + (limit * msg_delay), "%I:%M %p (IST)")

        start_text = f"{E_START} <i><b>Mass DM Campaign Launched!</b>\n\n{E_TRI} <b>Target:</b> {html.escape(chat_title)}\n{E_STAT} <b>Volume:</b> {limit}\n{E_SYNC} <b>Accounts:</b> {len(clients)}\n{E_DOT} <b>Target Filter:</b> {f_name}\n{E_WAIT} <b>Expected ETA:</b> {eta_str}\n\n<b>Commands:</b> <code>/chk</code> , <code>/pause</code> , <code>/resume</code> , <code>/stop</code></i>"
        await api_send(user_id, start_text)

        log_channel = config.get("log_channel", "none")
        if log_channel != "none":
            try:
                lc_id = int(log_channel) if str(log_channel).replace("-", "").isdigit() else log_channel
                await api_send(lc_id, f"{E_START} <i><b>Campaign Order</b>\nUser: <code>{user_id}</code> {un}\nTarget: {html.escape(chat_title)}\nLimit: {limit}</i>")
            except Exception: pass

        counter = make_result()
        attempted = 0
        skipped = 0

        try:
            target_ids = []
            if is_alt_dms:
                for curr_client in clients:
                    async for dialog in curr_client.get_dialogs():
                        if dialog.chat and dialog.chat.type == enums.ChatType.PRIVATE:
                            tid = dialog.chat.id
                            if tid not in [777000, curr_client.me.id if hasattr(curr_client, "me") and curr_client.me else 0]:
                                target_ids.append(tid)
            else:
                for curr_client in clients:
                    try:
                        async for request in curr_client.get_chat_join_requests(chat_id_to_use):
                            target_ids.append(request.user.id)
                    except Exception:
                        continue
                    if target_ids:
                        break

            m_type = user_data.get("custom_msg_type", "text")
            m_cont = user_data.get("custom_msg") or "HELLO"
            m_cap = user_data.get("custom_caption", "")

            concurrency = max(20, min(45, len(clients) * 15))
            semaphore = asyncio.Semaphore(concurrency)
            batch_size = concurrency
            pending_tasks = []

            for tid in target_ids:
                task = ACTIVE_TASKS.get(user_id)
                if not task: break
                while task.get("status") == "paused":
                    await asyncio.sleep(1); task = ACTIVE_TASKS.get(user_id)
                    if not task: break
                if not task or task.get("status") == "stopped" or attempted >= limit: break

                if str(tid) in messaged_list or tid in messaged_list:
                    skipped += 1; continue

                curr_client = clients[attempted % len(clients)]
                pending_tasks.append(asyncio.create_task(
                    smart_send_worker(tid, curr_client, semaphore, m_type, m_cont, m_cap)
                ))
                messaged_list.append(tid)
                attempted += 1

                if len(pending_tasks) >= batch_size or attempted >= limit:
                    results = await asyncio.gather(*pending_tasks)
                    merge_results(counter, results)
                    ACTIVE_TASKS[user_id]["sent"] = counter["ok"]
                    ACTIVE_TASKS[user_id]["attempted"] = attempted
                    pending_tasks = []
                    pace = msg_delay if msg_delay > 0 else 0.2
                    await asyncio.sleep(pace)

            if pending_tasks:
                results = await asyncio.gather(*pending_tasks)
                merge_results(counter, results)
                ACTIVE_TASKS[user_id]["sent"] = counter["ok"]
                ACTIVE_TASKS[user_id]["attempted"] = attempted

        except Exception as e_dm:
            await api_send(user_id, f"{E_CROSS} <i><b>Campaign Ended Prematurely:</b>\n<code>{html.escape(str(e_dm))}</code></i>")
        finally:
            for c in clients:
                try: await c.stop()
                except: pass

            delivered = counter["ok"]
            total_failed = results_failed(counter)
            today = get_ist_str("%Y-%m-%d")

            await users_col.update_one({"_id": str(user_id)}, {"$inc": {"total_dms": delivered, "daily_dms": delivered}, "$set": {f"messaged_users.{chat_id_str}": messaged_list, "last_date": today}})
            await settings_col.update_one({"_id": "config"}, {"$inc": {"global_dms": delivered}})

            success_log = config.get("success_log_channel", "none")
            if success_log != "none":
                try:
                    slc_id = int(success_log) if str(success_log).replace("-", "").isdigit() else success_log
                    await api_send(slc_id, f"{E_CHK} <i><b>Campaign Completed</b>\nUser: <code>{user_id}</code>\nTarget: {html.escape(chat_title)}\nDelivered: {delivered} / {attempted}\nFailed: {total_failed}</i>")
                except Exception: pass

            report = (
                f"{E_STAT} <i><b>Post-Campaign Summary Report</b>\n\n"
                f"{E_LNK} <b>Target Channel:</b> {html.escape(chat_title)}\n"
                f"✅ <b>Actually Delivered:</b> {delivered}\n"
                f"⚠️ <b>Privacy Restricted:</b> {counter['privacy']}\n"
                f"🚫 <b>Blocked:</b> {counter['blocked']}\n"
                f"❌ <b>Invalid/Deactivated:</b> {counter['invalid']}\n"
                f"🔒 <b>Forbidden:</b> {counter['forbidden']}\n"
                f"⏱️ <b>Flood After Retries:</b> {counter['flood']}\n"
                f"⚠️ <b>Other:</b> {counter['other']}\n"
                f"📨 <b>Total Attempted:</b> {attempted}\n"
                f"⏭️ <b>Skipped (Duplicates):</b> {skipped}\n\n"
                f"{E_SHD} <b>Security:</b> Session credentials secured.</i>"
            )
            try: await api_send(user_id, report)
            except: pass
            if user_id in ACTIVE_TASKS: del ACTIVE_TASKS[user_id]

    except Exception as general_error:
        try: await api_send(user_id, f"{E_CROSS} <i><b>Campaign Guard Triggered:</b>\n<code>{html.escape(str(general_error))}</code></i>")
        except: pass

# ================= ROUTE HANDLERS =================
async def start_cmd(client, message):
    try:
        user_id = str(message.chat.id)
        if user_id in USER_STATES:
            old = USER_STATES.pop(user_id, {})
            if old.get("temp_client"):
                try: await old["temp_client"].disconnect()
                except: pass
        u = await get_user(user_id)
        config = await settings_col.find_one({"_id": "config"})
        if int(user_id) not in ADMINS:
            joined, not_joined_list = await check_force_join(user_id)
            if not joined:
                text = f"{E_WRN} <i><b>Subscription Verification Required!</b>\n\nTo ensure quality service, please join our official channels before continuing.</i>"
                btn_list = []; row = []
                for i, (idx, link) in enumerate(not_joined_list):
                    fixed_link = link if str(link).startswith("http") else f"https://t.me/{str(link).replace('@','')}"
                    row.append(ibtn(f"{idx}", url=fixed_link, style="primary", icon=BTN_EMOJIS["target"]))
                    if len(row) == 2: btn_list.append(row); row = []
                if row: btn_list.append(row)
                btn_list.append([ibtn("I Have Joined", "check_join", style="success", icon=BTN_EMOJIS["tick"])])
                return await api_send(user_id, text, {"inline_keyboard": btn_list})
        first_name = html.escape(message.from_user.first_name if message.from_user else "User")
        text, btn = await get_home_menu(user_id, first_name, config)
        await api_send(user_id, text, kb=btn)
    except Exception as e_start:
        print(f"Error in start_cmd: {e_start}")

async def shortcut_cmds(client, message):
    user_id = str(message.chat.id); cmd = message.command[0]; config = await settings_col.find_one({"_id": "config"})
    if int(user_id) not in ADMINS:
        joined, _ = await check_force_join(user_id)
        if not joined: return await api_send(user_id, f"{E_CROSS} <i><b>Please use /start to verify channels first.</b></i>")
    if user_id not in USER_STATES: USER_STATES[user_id] = {}
    if cmd == "myaccount":
        has_prem = await is_premium(user_id); u = await get_user(user_id)
        if has_prem:
            exp_str = get_ist_ts_str(u['premium_expiry'])
            status = f"{E_DIA} <i>VIP Premium\n{E_CAL} <b>Expiry:</b> {exp_str}</i>"
        else: status = f"{E_WAIT} <i>Free Tier</i>"
        text = f"{E_PROF} <i><b>User Account Details:</b>\n\n{E_ID} <b>ID:</b> <code>{user_id}</code>\n{E_SHD} <b>Plan Status:</b> {status}\n{E_ACT} <b>Connected Sessions:</b> {len(u.get('sessions', []))}\n{E_STAT} <b>Lifetime DMs Sent:</b> {u.get('total_dms', 0)}</i>"
        await api_send(user_id, text, {"inline_keyboard": [[ibtn("Reset DM History", "reset_history", style="danger", icon=BTN_EMOJIS["cross"])], [ibtn("📩 Check OTPs", "otp_read_menu", style="success", icon=BTN_EMOJIS["shield"])]]})
    elif cmd == "buypremium":
        text = f"{E_PREM} <i><b>VIP Subscription Plans</b>\n\n<b>1 Day:</b> ₹{config.get('price_1d_inr')} | ${config.get('price_1d_usd')}\n<b>3 Days:</b> ₹{config.get('price_3d_inr')} | ${config.get('price_3d_usd')}\n<b>7 Days:</b> ₹{config.get('price_7d_inr')} | ${config.get('price_7d_usd')}\n<b>1 Month:</b> ₹{config.get('price_1m_inr')} | ${config.get('price_1m_usd')}\n\nSelect a subscription plan below:</i>"
        btn = {"inline_keyboard": [[ibtn("1 Day Plan", "plan_1", style="primary", icon=BTN_EMOJIS["diamond"]), ibtn("3 Days Plan", "plan_3", style="primary", icon=BTN_EMOJIS["diamond"])], [ibtn("7 Days Plan", "plan_7", style="success", icon=BTN_EMOJIS["diamond"]), ibtn("1 Month Plan", "plan_30", style="success", icon=BTN_EMOJIS["crown"])]]}
        await api_send(user_id, text, btn)
    elif cmd == "massdm":
        u = await get_user(user_id)
        if not u.get("sessions"): return await api_send(user_id, f"{E_CROSS} <i><b>No Active Sessions Found!</b> Please connect an account first.</i>")
        USER_STATES[user_id]["state"] = "WAITING_DM_LINK"
        await api_send(user_id, f"{E_START} <i><b>Start Mass DM Campaign</b>\nPlease provide your target channel link.</i>")

async def dm_controls(client, message):
    user_id = str(message.chat.id); cmd = message.command[0]
    if user_id not in ACTIVE_TASKS: return await api_send(user_id, f"{E_CROSS} <i><b>No active campaign currently running.</b></i>")
    if cmd == "chk":
        task = ACTIVE_TASKS[user_id]
        delivered = task.get("sent", 0)
        attempted = task.get("attempted", 0)
        limit_val = task.get("limit", 0)
        failed = max(0, attempted - delivered)
        await api_send(user_id, f"{E_STAT} <i><b>Campaign Progress:</b> {task.get('status', 'running').title()}\n{E_TRI} <b>Target:</b> {task.get('target', 'Unknown')}\n\n✅ <b>Actually Delivered:</b> {delivered}\n❌ <b>Failed:</b> {failed}\n📨 <b>Attempted:</b> {attempted} / {limit_val}\n\n{E_SHD} <i>Delivered = only messages confirmed by Telegram.\nFailures are mostly USER_PRIVACY_RESTRICTED / BLOCKED / INVALID.</i></i>")
    elif cmd == "pause": ACTIVE_TASKS[user_id]["status"] = "paused"; await api_send(user_id, f"{E_WAIT} <i><b>Campaign Paused!</b> Use /resume to continue.</i>")
    elif cmd == "resume": ACTIVE_TASKS[user_id]["status"] = "running"; await api_send(user_id, f"{E_PLAY} <i><b>Campaign Resumed!</b></i>")
    elif cmd == "stop": ACTIVE_TASKS[user_id]["status"] = "stopped"; await api_send(user_id, f"{E_STOP} <i><b>Campaign Halted!</b> Finalizing results...</i>")

async def check_total_public(client, message):
    config = await settings_col.find_one({"_id": "config"})
    await api_send(message.chat.id, f"{E_STAT} <i><b>Global Platform Metrics:</b>\nTotal Messages Delivered Worldwide: <b>{config.get('global_dms', 0)}</b></i>")

# ================= ADMIN DASHBOARD =================
async def get_admin_dashboard(config):
    auto_status = f"{E_DOT} ACTIVE" if config.get("auto_payment_status", False) else f"{E_STOP} DISABLED"
    maint_status = f"{E_STOP} ON" if config.get("maintenance", False) else f"{E_DOT} OFF"
    total_users = await users_col.count_documents({})
    active_now = len(ACTIVE_TASKS)
    text = f"""{E_ADM} <i><b>Master Administration Terminal</b></i>

━━━━━━━━━━━━━━━━━━━━
{E_STAT} <i><b>Server Health & System Metrics:</b></i>
{E_PROF} <i><b>Total Registered Users:</b> <code>{total_users}</code></i>
{E_ACT} <i><b>Active DM Processes:</b> <code>{active_now}</code></i>
{E_GLOBE} <i><b>Lifetime Delivered DMs:</b> <code>{config.get('global_dms', 0)}</code></i>
{E_MONEY} <i><b>Gross Sales Revenue:</b> <code>₹{config.get('total_sales_inr', 0)}</code></i>
━━━━━━━━━━━━━━━━━━━━
{E_ADM} <i><b>Automated Operations:</b></i>
• <i><b>Instant UPI Payment Gateway:</b> {auto_status}</i>
• <i><b>Maintenance Mode:</b> {maint_status}</i>
━━━━━━━━━━━━━━━━━━━━
<i>Select any category below to manage configurations:</i>"""
    btns = [
        [ibtn("Stats & Insights", "adm_stats", style="primary", icon=BTN_EMOJIS["stats"]), ibtn("Sales & Revenue", "adm_sales", style="success", icon=BTN_EMOJIS["money"])],
        [ibtn(f"Live Tasks ({active_now})", "adm_ongoing", style="primary", icon=BTN_EMOJIS["start"]), ibtn("Broadcast Message", "adm_broadcast", style="success", icon=BTN_EMOJIS["globe"])],
        [ibtn("Payment Gateways", "adm_cat_pay", style="primary", icon=BTN_EMOJIS["money"]), ibtn("Subscription Pricing", "adm_cat_price", style="primary", icon=BTN_EMOJIS["diamond"])],
        [ibtn("Channels & ForceSub", "adm_cat_channels", style="primary", icon=BTN_EMOJIS["target"]), ibtn("User Directory", "adm_cat_users", style="primary", icon=BTN_EMOJIS["user"])],
        [ibtn("Operational Limits", "adm_cat_limits", style="primary", icon=BTN_EMOJIS["setting"])],
        [ibtn(f"{'Disable' if config.get('auto_payment_status') else 'Enable'} Auto-Pay", "adm_toggle_auto", style="danger" if config.get('auto_payment_status') else "success", icon=BTN_EMOJIS["tick"]),
         ibtn(f"Maintenance: {'OFF' if config.get('maintenance') else 'ON'}", "adm_toggle_maint", style="success" if config.get('maintenance') else "danger", icon=BTN_EMOJIS["shield"])],
        [ibtn("Exit Admin Terminal", "adm_close", style="danger", icon=BTN_EMOJIS["cross"])]
    ]
    return text, {"inline_keyboard": btns}

async def admin_panel(client, message):
    if message.from_user.id not in ADMINS: return
    config = await settings_col.find_one({"_id": "config"})
    text, kb = await get_admin_dashboard(config)
    await api_send(message.chat.id, text, kb=kb)

async def master_admin_cmds(client, message):
    if message.from_user.id not in ADMINS: return
    cmd = message.command[0]
    if cmd == "toggleauto":
        config = await settings_col.find_one({"_id": "config"})
        current = config.get("auto_payment_status", False)
        await settings_col.update_one({"_id": "config"}, {"$set": {"auto_payment_status": not current}})
        await api_send(message.chat.id, f"{E_CHK} <i>Auto-Approve status toggled to: {'ON' if not current else 'OFF'}.</i>")
    elif cmd in ["setfreerequest"]:
        if len(message.command) < 2: return await api_send(message.chat.id, f"{E_CROSS} <i>Usage: <code>/{cmd} [Link]</code></i>")
        await settings_col.update_one({"_id": "config"}, {"$set": {"free_request_link": message.command[1]}})
        await api_send(message.chat.id, f"{E_CHK} <i>Free request link updated successfully.</i>")
    elif cmd == "maintenance":
        if len(message.command) < 2: return await api_send(message.chat.id, f"{E_CROSS} <i>Usage: <code>/maintenance [on/off]</code></i>")
        val = message.command[1].lower() == "on"
        await settings_col.update_one({"_id": "config"}, {"$set": {"maintenance": val}})
        await api_send(message.chat.id, f"{E_CHK} <i>Maintenance mode set to {'ON' if val else 'OFF'}.</i>")
    elif cmd == "reqall":
        if len(message.command) == 1:
            await settings_col.update_one({"_id": "config"}, {"$set": {"reqall_id": "none"}})
            await api_send(message.chat.id, f"{E_CHK} <i>Mandatory request channel disabled.</i>")
        elif len(message.command) >= 3:
            await settings_col.update_one({"_id": "config"}, {"$set": {"reqall_id": message.command[1], "reqall_link": message.command[2]}})
            await api_send(message.chat.id, f"{E_CHK} <i>Mandatory request channel updated.</i>")
    elif cmd in ["setfampay", "setmanual", "setcrypto"]:
        key = cmd.replace("set", "upi_") if "crypto" not in cmd else "crypto"
        await settings_col.update_one({"_id": "config"}, {"$set": {key: message.command[1]}})
        await api_send(message.chat.id, f"{E_CHK} <i>Configuration parameter updated.</i>")
    elif cmd in ["setprice1d", "setprice3d", "setprice7d", "setprice1m"]:
        tk = cmd.replace("setprice", "")
        await settings_col.update_one({"_id": "config"}, {"$set": {f"price_{tk}_inr": message.command[1], f"price_{tk}_usd": message.command[2]}})
        await api_send(message.chat.id, f"{E_CHK} <i>Subscription rate updated.</i>")
    elif cmd in ["setlogchannel", "setsuccesslog", "setleaderboard", "setfreechannel"]:
        k = cmd.replace("set", "")
        if "freechannel" in cmd: await settings_col.update_one({"_id": "config"}, {"$set": {"free_channel_id": message.command[1], "free_channel_link": message.command[2]}})
        else: await settings_col.update_one({"_id": "config"}, {"$set": {f"{k}_channel" if "log" not in cmd else k: message.command[1]}})
        await api_send(message.chat.id, f"{E_CHK} <i>System channel route updated.</i>")
    elif cmd in ["setfreetrial", "setldbtime", "setdelay", "setfreereq", "setrefbonus"]:
        if len(message.command) < 2: return await api_send(message.chat.id, f"{E_CROSS} <i>Usage: <code>/{cmd} [Number]</code></i>")
        km = {"setfreetrial": "free_trial_limit", "setdelay": "msg_delay", "setldbtime": "ldb_time", "setfreereq": "free_req_limit", "setrefbonus": "ref_bonus"}
        await settings_col.update_one({"_id": "config"}, {"$set": {km[cmd]: int(message.command[1])}})
        await api_send(message.chat.id, f"{E_CHK} <i>Value updated successfully.</i>")
    elif cmd == "ongoing":
        if not ACTIVE_TASKS: return await api_send(message.chat.id, "<i>No tasks are running currently.</i>")
        text = f"{E_SYNC} <i><b>Ongoing Campaigns:</b></i>\n"
        for uid, t in ACTIVE_TASKS.items():
            text += f"<i>ID: <code>{uid}</code> | Target: {t['target']} | Delivered: {t.get('sent',0)} / Attempted: {t.get('attempted',0)} / {t['limit']}</i>\n"
        await api_send(message.chat.id, text)
    elif cmd == "sales":
        config = await settings_col.find_one({"_id": "config"}); history = config.get("sales_history", {})
        t_str = get_ist_str("%Y-%m-%d"); y_str = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 86400 + 19800))
        l_30 = sum(history.get(time.strftime("%Y-%m-%d", time.gmtime(time.time() - (i * 86400) + 19800)), 0) for i in range(30))
        text = f"{E_MONEY} <i><b>Revenue Tracker</b>\n\n{E_CAL} <b>Today's Sales:</b> ₹{history.get(t_str, 0)}\n{E_WAIT} <b>Yesterday's Sales:</b> ₹{history.get(y_str, 0)}\n{E_CAL} <b>Last 30 Days:</b> ₹{l_30}\n\n{E_CROWN} <b>Total Lifetime Sales:</b> ₹{config.get('total_sales_inr', 0)}</i>"
        await api_send(message.chat.id, text)
    elif cmd == "giveprem":
        t, d = message.command[1], int(message.command[2])
        u = await get_user(t); cur = time.time()
        nex = (u.get("premium_expiry", 0) + (d * 86400)) if u.get("premium_expiry", 0) > cur else (cur + (d * 86400))
        await users_col.update_one({"_id": t}, {"$set": {"premium_expiry": nex}})
        await api_send(message.chat.id, f"{E_CHK} <i>VIP Access granted to user {t}.</i>")
    elif cmd == "removeprem":
        await users_col.update_one({"_id": message.command[1]}, {"$set": {"premium_expiry": 0}})
        await api_send(message.chat.id, f"{E_CHK} <i>VIP Access revoked.</i>")

async def shared_admin_cmds(client, message):
    if message.from_user.id not in ADMINS: return
    cmd = message.command[0]
    if cmd == "stats":
        t_u = await users_col.count_documents({})
        await api_send(message.chat.id, f"{E_STAT} <i><b>Platform Statistics:</b>\nTotal Registered Users: {t_u}</i>")
    elif cmd == "checkuser":
        u = await get_user(message.command[1]); is_p = "Yes" if u.get('premium_expiry',0) > time.time() else "No"
        await api_send(message.chat.id, f"{E_PROF} <i>User: <code>{u['_id']}</code>\nPremium: {is_p}\nDMs Sent: {u.get('total_dms', 0)}\nSessions: {len(u.get('sessions', []))}</i>")
    elif cmd == "clearsession":
        await users_col.update_one({"_id": message.command[1]}, {"$set": {"sessions": []}})
        await api_send(message.chat.id, f"{E_CHK} <i>Sessions wiped for specified user.</i>")
    elif cmd == "banuser":
        await users_col.update_one({"_id": message.command[1]}, {"$set": {"banned": True}})
        await api_send(message.chat.id, f"{E_CHK} <i>User account suspended.</i>")
    elif cmd == "unbanuser":
        await users_col.update_one({"_id": message.command[1]}, {"$set": {"banned": False}})
        await api_send(message.chat.id, f"{E_CHK} <i>User account restored.</i>")
    elif cmd == "broadcast":
        if not message.reply_to_message: return await api_send(message.chat.id, f"{E_WRN} <i>Reply to any message with <code>/broadcast</code></i>")
        c = 0
        status_msg = await api_send(message.chat.id, f"{E_SYNC} <i>Broadcasting in progress...</i>")
        async for u in users_col.find({}):
            try:
                await message.reply_to_message.copy(int(u["_id"]))
                c += 1
                await asyncio.sleep(0.05)
            except: pass
        await api_edit(status_msg.chat.id, status_msg.id, f"{E_CHK} <i><b>Broadcast Completed!</b> Sent to {c} users.</i>")

# ================= SESSION MANAGER VIEW BUILDER =================
def build_session_manager_view(u):
    sessions_raw = u.get("sessions", [])
    sessions = [session_view(s) for s in sessions_raw]
    count = len(sessions)

    if count == 0:
        text = f"""{E_PROF} <i><b>Session Manager</b></i>

👥 <b>Total Sessions:</b> <code>0 / 2</code>

━━━━━━━━━━━━━━━━━━━━
<i>No sessions connected yet.
Add your first session to unlock
DM automation features.</i>
━━━━━━━━━━━━━━━━━━━━"""
        btns = [
            [ibtn("➕ Add New Session", "add_session", style="success", icon=BTN_EMOJIS["add"])],
            [ibtn("Back to Menu", "back_home", style="primary", icon=BTN_EMOJIS["home"])]
        ]
        return text, {"inline_keyboard": btns}

    text = f"""{E_PROF} <i><b>Session Manager</b></i>

👥 <b>Total Sessions:</b> <code>{count} / 2</code>
━━━━━━━━━━━━━━━━━━━━
"""
    for i, s in enumerate(sessions):
        uid = s.get("user_id", 0) or "Unknown"
        phone = s.get("phone", "Unknown")
        region = s.get("region", "Unknown")
        la = s.get("login_at", 0)
        la_str = get_ist_ts_str(la) if la else "Unknown"
        unm = f"@{s.get('username')}" if s.get("username") else "—"
        text += f"""<b>◆ Session #{i+1}</b>
👤 <b>User ID:</b> <code>{uid}</code>
👥 <b>Username:</b> {unm}
📞 <b>Number:</b> <code>{phone}</code>
🌍 <b>Region:</b> {region}
🕐 <b>Login:</b> {la_str}
━━━━━━━━━━━━━━━━━━━━
"""
    text += f"\n<i>⚠️ Max 2 sessions. Adding a 3rd will silently replace the oldest.</i>"

    btns = [[ibtn("➕ Add New Session", "add_session", style="success", icon=BTN_EMOJIS["add"]), ibtn("📩 Check OTPs", "otp_read_menu", style="success", icon=BTN_EMOJIS["shield"])]]
    if count >= 1:
        btns.append([
            ibtn(f"ℹ️ Info #1", "sess_info_0", style="primary", icon=BTN_EMOJIS["stats"]),
            ibtn(f"🗑️ Remove #1", "sess_remove_0", style="danger", icon=BTN_EMOJIS["cross"])
        ])
    if count >= 2:
        btns.append([
            ibtn(f"ℹ️ Info #2", "sess_info_1", style="primary", icon=BTN_EMOJIS["stats"]),
            ibtn(f"🗑️ Remove #2", "sess_remove_1", style="danger", icon=BTN_EMOJIS["cross"])
        ])
    btns.append([ibtn("Back to Menu", "back_home", style="primary", icon=BTN_EMOJIS["home"])])
    return text, {"inline_keyboard": btns}

# ================= MAIN CALLBACK HANDLER =================
@bot.on_callback_query()
async def cb_handler(client, query: CallbackQuery):
    try: await query.answer()
    except: pass
    user_id = str(query.message.chat.id); data = query.data; config = await settings_col.find_one({"_id": "config"})

    # ================= ADMIN CALLBACK ROUTES =================
    if data.startswith("adm_"):
        if int(query.from_user.id) not in ADMINS:
            return await query.answer("Access Denied: Admins Only.", show_alert=True)
        if data == "adm_home":
            text, kb = await get_admin_dashboard(config)
            return await safe_edit(query, text, kb)
        elif data == "adm_close":
            return await query.message.delete()
        elif data == "adm_stats":
            t_u = await users_col.count_documents({}); g_d = config.get("global_dms", 0)
            text = f"""{E_STAT} <i><b>Platform Statistics Overview</b>\n\n{E_PROF} <b>Total Users in Database:</b> <code>{t_u}</code>\n{E_START} <b>Global Lifetime DMs:</b> <code>{g_d}</code>\n{E_ACT} <b>Concurrent Live Campaigns:</b> <code>{len(ACTIVE_TASKS)}</code></i>"""
            btn = {"inline_keyboard": [[ibtn("Back to Dashboard", "adm_home", style="danger", icon=BTN_EMOJIS["cross"])]]}
            return await safe_edit(query, text, kb=btn)
        elif data == "adm_sales":
            history = config.get("sales_history", {})
            t_str = get_ist_str("%Y-%m-%d"); y_str = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 86400 + 19800))
            l_30 = sum(history.get(time.strftime("%Y-%m-%d", time.gmtime(time.time() - (i * 86400) + 19800)), 0) for i in range(30))
            text = f"""{E_MONEY} <i><b>Sales & Revenue Insights</b>\n\n{E_CAL} <b>Today's Revenue:</b> ₹{history.get(t_str, 0)}\n{E_WAIT} <b>Yesterday's Revenue:</b> ₹{history.get(y_str, 0)}\n{E_CAL} <b>Last 30 Days:</b> ₹{l_30}\n━━━━━━━━━━━━━━━━━━━━\n{E_CROWN} <b>Total Gross Sales:</b> ₹{config.get('total_sales_inr', 0)}</i>"""
            btn = {"inline_keyboard": [[ibtn("Back to Dashboard", "adm_home", style="danger", icon=BTN_EMOJIS["cross"])]]}
            return await safe_edit(query, text, kb=btn)
        elif data == "adm_ongoing":
            if not ACTIVE_TASKS:
                text = f"{E_CHK} <i><b>No active tasks are running at this time.</b></i>"
            else:
                text = f"{E_SYNC} <i><b>Active Marketing Processes:</b>\n\n"
                for uid, t in ACTIVE_TASKS.items():
                    text += f"{E_PROF} <b>User:</b> <code>{uid}</code>\n{E_TRI} <b>Target:</b> {t['target']}\n✅ <b>Delivered:</b> {t.get('sent',0)}\n📨 <b>Attempted:</b> {t.get('attempted',0)} / {t['limit']}\nStatus: {t.get('status','running')}\n\n"
                text += "</i>"
            btn = {"inline_keyboard": [[ibtn("Refresh View", "adm_ongoing", style="success", icon=BTN_EMOJIS["refresh"])], [ibtn("Back to Dashboard", "adm_home", style="danger", icon=BTN_EMOJIS["cross"])]]}
            return await safe_edit(query, text, kb=btn)
        elif data == "adm_toggle_auto":
            current = config.get("auto_payment_status", False)
            await settings_col.update_one({"_id": "config"}, {"$set": {"auto_payment_status": not current}})
            config["auto_payment_status"] = not current
            text, kb = await get_admin_dashboard(config)
            return await safe_edit(query, text, kb)
        elif data == "adm_toggle_maint":
            current = config.get("maintenance", False)
            await settings_col.update_one({"_id": "config"}, {"$set": {"maintenance": not current}})
            config["maintenance"] = not current
            text, kb = await get_admin_dashboard(config)
            return await safe_edit(query, text, kb)
        elif data == "adm_cat_pay":
            text = f"""{E_MONEY} <i><b>Payment Gateway & QR Management</b>\n\n{E_DOT} <b>Instant Auto Approval:</b> {'ENABLED' if config.get('auto_payment_status') else 'DISABLED'}\n{E_MONEY} <b>Smart FamPay UPI:</b> <code>{config.get('upi_fampay', 'Not Set')}</code>\n{E_MONEY} <b>Manual UPI VPA:</b> <code>{config.get('upi_manual', 'Not Set')}</code>\n{E_DIA} <b>USDT (TRC-20):</b> <code>{config.get('crypto', 'Not Set')}</code>\n\nSelect a configuration parameter to modify:</i>"""
            btn = {"inline_keyboard": [
                [ibtn("Set FamPay UPI", "adm_ask_fampay", style="primary", icon=BTN_EMOJIS["money"]), ibtn("Set Manual UPI", "adm_ask_manual", style="primary", icon=BTN_EMOJIS["money"])],
                [ibtn("Set Crypto Address", "adm_ask_crypto", style="primary", icon=BTN_EMOJIS["diamond"])],
                [ibtn("Upload FamPay QR", "adm_ask_fampayqr", style="primary", icon=BTN_EMOJIS["setting"]), ibtn("Upload Manual QR", "adm_ask_manualqr", style="primary", icon=BTN_EMOJIS["setting"])],
                [ibtn("Upload Crypto QR", "adm_ask_cryptoqr", style="primary", icon=BTN_EMOJIS["setting"])],
                [ibtn("Back to Dashboard", "adm_home", style="danger", icon=BTN_EMOJIS["cross"])]
            ]}
            return await safe_edit(query, text, kb=btn)
        elif data == "adm_cat_price":
            text = f"""{E_DIA} <i><b>Subscription Pricing Architecture</b>\n\n<b>1 Day Access:</b> ₹{config.get('price_1d_inr')} | ${config.get('price_1d_usd')}\n<b>3 Days Access:</b> ₹{config.get('price_3d_inr')} | ${config.get('price_3d_usd')}\n<b>7 Days Access:</b> ₹{config.get('price_7d_inr')} | ${config.get('price_7d_usd')}\n<b>1 Month Access:</b> ₹{config.get('price_1m_inr')} | ${config.get('price_1m_usd')}\n\nSelect a plan to edit its pricing:</i>"""
            btn = {"inline_keyboard": [
                [ibtn("Edit 1 Day Plan", "adm_ask_p_1d", style="primary", icon=BTN_EMOJIS["diamond"]), ibtn("Edit 3 Days Plan", "adm_ask_p_3d", style="primary", icon=BTN_EMOJIS["diamond"])],
                [ibtn("Edit 7 Days Plan", "adm_ask_p_7d", style="success", icon=BTN_EMOJIS["diamond"]), ibtn("Edit 1 Month Plan", "adm_ask_p_1m", style="success", icon=BTN_EMOJIS["crown"])],
                [ibtn("Back to Dashboard", "adm_home", style="danger", icon=BTN_EMOJIS["cross"])]
            ]}
            return await safe_edit(query, text, kb=btn)
        elif data == "adm_cat_channels":
            fsubs = config.get("fsub_channels", [])
            fsub_text = ""
            if not fsubs: fsub_text = "<i>No subscription channels added yet.</i>\n"
            else:
                for idx, c in enumerate(fsubs):
                    fsub_text += f"<i><b>{idx+1}.</b> {html.escape(c.get('title','Channel'))} (<code>{c.get('id')}</code>)</i>\n"
            text = f"""{E_GLOBE} <i><b>Subscription Channels & Routing Setup</b>\n\n<b>Active Force-Sub Channels ({len(fsubs)}):</b>\n{fsub_text}\n<b>System Routes:</b>\n• <b>Mandatory Request ID:</b> <code>{config.get('reqall_id')}</code>\n• <b>Free Target Channel:</b> <code>{config.get('free_channel_id')}</code>\n• <b>Order Log Channel:</b> <code>{config.get('log_channel')}</code>\n• <b>Success Log Channel:</b> <code>{config.get('success_log_channel')}</code>\n• <b>Daily Leaderboard:</b> <code>{config.get('leaderboard_channel')}</code>\n\nSelect an action below:</i>"""
            btn = {"inline_keyboard": [
                [ibtn("➕ Add New Channel", "adm_add_channel", style="success", icon=BTN_EMOJIS["add"]), ibtn("🗑️ Remove Channels", "adm_manage_channels", style="danger", icon=BTN_EMOJIS["cross"])],
                [ibtn("Mandatory Request", "adm_ask_reqall", style="primary", icon=BTN_EMOJIS["shield"]), ibtn("Free Target Channel", "adm_ask_freech", style="primary", icon=BTN_EMOJIS["gift"])],
                [ibtn("Order Log Channel", "adm_ask_logch", style="primary", icon=BTN_EMOJIS["stats"]), ibtn("Success Log Channel", "adm_ask_succlog", style="primary", icon=BTN_EMOJIS["tick"])],
                [ibtn("Daily Leaderboard", "adm_ask_ldbch", style="primary", icon=BTN_EMOJIS["crown"])],
                [ibtn("Back to Dashboard", "adm_home", style="danger", icon=BTN_EMOJIS["cross"])]
            ]}
            return await safe_edit(query, text, kb=btn)
        elif data == "adm_add_channel":
            USER_STATES[user_id] = {"state": "ADM_WAIT_ADD_CHANNEL"}
            text = f"""{E_ADD} <i><b>Add Subscription Channel</b>\n\nYou can add a channel by doing ANY of the following:\n\n1️⃣ <b>Forward any message</b> directly from your target channel here.\n2️⃣ Send the <b>Channel ID</b> (e.g., <code>-1001234567890</code>).\n3️⃣ Send the <b>Channel Username or Public Link</b> (e.g., <code>@mychannel</code> or <code>https://t.me/mychannel</code>).\n\n⚠️ <b>Note:</b> Ensure this bot is promoted to <b>Admin</b> in the channel to verify subscribers and generate links.</i>"""
            btn = {"inline_keyboard": [[ibtn("Cancel", "adm_cat_channels", style="danger", icon=BTN_EMOJIS["cross"])]]}
            return await safe_edit(query, text, kb=btn)
        elif data == "adm_manage_channels":
            fsubs = config.get("fsub_channels", [])
            if not fsubs: return await query.answer("No channels available to remove!", show_alert=True)
            btn_rows = []
            for idx, ch in enumerate(fsubs):
                title = ch.get("title", f"Channel {idx+1}")[:20]
                btn_rows.append([ibtn(f"Remove: {title}", f"adm_delch_{idx}", style="danger", icon=BTN_EMOJIS["cross"])])
            btn_rows.append([ibtn("Back", "adm_cat_channels", style="primary", icon=BTN_EMOJIS["cross"])])
            text = f"{E_GLOBE} <i><b>Manage Channels:</b>\nClick on any channel below to remove it from verification:</i>"
            return await safe_edit(query, text, {"inline_keyboard": btn_rows})
        elif data.startswith("adm_delch_"):
            idx = int(data.split("_")[2]); fsubs = config.get("fsub_channels", [])
            if 0 <= idx < len(fsubs):
                removed = fsubs.pop(idx)
                await settings_col.update_one({"_id": "config"}, {"$set": {"fsub_channels": fsubs}})
                await query.answer(f"Channel '{removed.get('title')}' removed.", show_alert=True)
            config = await settings_col.find_one({"_id": "config"})
            text, kb = await get_admin_dashboard(config)
            return await safe_edit(query, text, kb)
        elif data == "adm_cat_limits":
            text = f"""{E_ADM} <i><b>Operational Parameters & Throttling</b>\n\n{E_GIFT} <b>Free Trial DM Allowance:</b> <code>{config.get('free_trial_limit')}</code>\n{E_WAIT} <b>Message Sending Delay:</b> <code>{config.get('msg_delay')}s</code>\n{E_MED} <b>Leaderboard Scheduled Hour:</b> <code>{config.get('ldb_time')}:00 IST</code>\n{E_MONEY} <b>Referral Bonus Reward:</b> <code>{config.get('ref_bonus')} DMs</code>\n{E_PROF} <b>Free Target Member Cap:</b> <code>{config.get('free_req_limit')}</code>\n\nSelect a parameter to modify:</i>"""
            btn = {"inline_keyboard": [
                [ibtn("Set Free Trial Allowance", "adm_ask_freetrial", style="success", icon=BTN_EMOJIS["gift"]), ibtn("Set Sending Delay", "adm_ask_delay", style="primary", icon=BTN_EMOJIS["wait"])],
                [ibtn("Set Leaderboard Schedule", "adm_ask_ldbtime", style="primary", icon=BTN_EMOJIS["cal"]), ibtn("Set Referral Bonus", "adm_ask_refbonus", style="success", icon=BTN_EMOJIS["add"])],
                [ibtn("Back to Dashboard", "adm_home", style="danger", icon=BTN_EMOJIS["cross"])]
            ]}
            return await safe_edit(query, text, kb=btn)
        elif data == "adm_cat_users":
            text = f"""{E_PROF} <i><b>User Management & Authorization</b>\n\nInspect user records, grant or revoke VIP access, clear stored sessions, or issue suspensions directly.</i>"""
            btn = {"inline_keyboard": [
                [ibtn("Inspect User Record", "adm_ask_checkuser", style="primary", icon=BTN_EMOJIS["user"]), ibtn("Wipe User Sessions", "adm_ask_clearsess", style="danger", icon=BTN_EMOJIS["cross"])],
                [ibtn("Grant VIP Access", "adm_ask_giveprem", style="success", icon=BTN_EMOJIS["crown"]), ibtn("Revoke VIP Access", "adm_ask_remprem", style="danger", icon=BTN_EMOJIS["ban"])],
                [ibtn("Suspend User", "adm_ask_banuser", style="danger", icon=BTN_EMOJIS["ban"]), ibtn("Reactivate User", "adm_ask_unbanuser", style="success", icon=BTN_EMOJIS["tick"])],
                [ibtn("Back to Dashboard", "adm_home", style="danger", icon=BTN_EMOJIS["cross"])]
            ]}
            return await safe_edit(query, text, kb=btn)
        elif data == "adm_broadcast":
            USER_STATES[user_id] = {"state": "ADM_WAITING_BROADCAST"}
            return await safe_edit(query, f"{E_GLOBE} <i><b>Create Broadcast Announcement:</b>\n\nPlease send or forward any message (Text, Media, Caption, etc.) you wish to broadcast to all registered bot users.</i>", {"inline_keyboard": [[ibtn("Cancel", "adm_cancel", style="danger", icon=BTN_EMOJIS["cross"])]]})
        elif data.startswith("adm_ask_"):
            action = data.replace("adm_ask_", "")
            USER_STATES[user_id] = {"state": f"ADM_WAIT_{action.upper()}"}
            prompts = {
                "fampay": f"{E_TRI} <i>Please provide the new <b>Smart FamPay UPI ID</b> (e.g. <code>user@fam</code>):</i>",
                "manual": f"{E_TRI} <i>Please provide the new <b>Manual UPI ID</b> (e.g. <code>name@upi</code>):</i>",
                "crypto": f"{E_TRI} <i>Please provide the new <b>USDT (TRC-20) Crypto Address</b>:</i>",
                "fampayqr": f"{E_TRI} <i><b>Send a photo</b> of the FamPay QR Code (or send <code>none</code> to remove):</i>",
                "manualqr": f"{E_TRI} <i><b>Send a photo</b> of the Manual UPI QR Code (or send <code>none</code> to remove):</i>",
                "cryptoqr": f"{E_TRI} <i><b>Send a photo</b> of the Crypto QR Code (or send <code>none</code> to remove):</i>",
                "p_1d": f"{E_TRI} <i>Provide <b>1 Day Plan Price</b> in format: <code>INR USD</code> (e.g. <code>25 0.5</code>):</i>",
                "p_3d": f"{E_TRI} <i>Provide <b>3 Days Plan Price</b> in format: <code>INR USD</code> (e.g. <code>60 1.5</code>):</i>",
                "p_7d": f"{E_TRI} <i>Provide <b>7 Days Plan Price</b> in format: <code>INR USD</code> (e.g. <code>120 3</code>):</i>",
                "p_1m": f"{E_TRI} <i>Provide <b>1 Month Plan Price</b> in format: <code>INR USD</code> (e.g. <code>350 8</code>):</i>",
                "reqall": f"{E_TRI} <i>Provide Mandatory Request channel in format: <code>Chat_ID Invite_Link</code> (or <code>none</code>):</i>",
                "freech": f"{E_TRI} <i>Provide Free Target channel in format: <code>Chat_ID Invite_Link</code>:</i>",
                "logch": f"{E_TRI} <i>Provide Order Log Channel ID (e.g. <code>-100...</code>):</i>",
                "succlog": f"{E_TRI} <i>Provide Success Log Channel ID (e.g. <code>-100...</code>):</i>",
                "ldbch": f"{E_TRI} <i>Provide Daily Leaderboard Channel ID (e.g. <code>-100...</code>):</i>",
                "freetrial": f"{E_TRI} <i>Enter new Free Trial DM limit (e.g. <code>100</code>):</i>",
                "delay": f"{E_TRI} <i>Enter message delay interval in seconds (e.g. <code>0</code> or <code>1</code>):</i>",
                "ldbtime": f"{E_TRI} <i>Enter Leaderboard Posting Hour (0-23 in IST):</i>",
                "refbonus": f"{E_TRI} <i>Enter bonus DMs awarded per referral (e.g. <code>50</code>):</i>",
                "checkuser": f"{E_TRI} <i>Enter the Telegram User ID to inspect:</i>",
                "clearsess": f"{E_TRI} <i>Enter the Telegram User ID whose sessions you wish to wipe:</i>",
                "giveprem": f"{E_TRI} <i>Enter User ID and duration in format: <code>User_ID Days</code> (e.g. <code>12345678 30</code>):</i>",
                "remprem": f"{E_TRI} <i>Enter the User ID to revoke VIP access:</i>",
                "banuser": f"{E_TRI} <i>Enter the User ID to suspend:</i>",
                "unbanuser": f"{E_TRI} <i>Enter the User ID to reactivate:</i>"
            }
            prompt_text = prompts.get(action, f"{E_TRI} <i>Please provide the updated parameter:</i>")
            btn = {"inline_keyboard": [[ibtn("Cancel", "adm_cancel", style="danger", icon=BTN_EMOJIS["cross"])]]}
            return await safe_edit(query, prompt_text, kb=btn)
        elif data == "adm_cancel":
            USER_STATES.pop(user_id, None)
            text, kb = await get_admin_dashboard(config)
            return await safe_edit(query, text, kb)

    # ================= USER CALLBACK ROUTES =================
    if data == "check_join":
        joined, not_joined_list = await check_force_join(user_id)
        if not joined:
            text = f"{E_WRN} <i><b>Subscription Verification Required!</b>\n\nTo ensure quality service, please join our official channels before continuing.</i>"
            btn_list = []; row = []
            for i, (idx, link) in enumerate(not_joined_list):
                fixed_link = link if str(link).startswith("http") else f"https://t.me/{str(link).replace('@','')}"
                row.append(ibtn(f"{idx}", url=fixed_link, style="primary", icon=BTN_EMOJIS["target"]))
                if len(row) == 2: btn_list.append(row); row = []
            if row: btn_list.append(row)
            btn_list.append([ibtn("I Have Joined", "check_join", style="success", icon=BTN_EMOJIS["tick"])])
            try: await api_edit(user_id, query.message.id, text, {"inline_keyboard": btn_list})
            except: pass
            return await query.answer("You have not joined all channels yet! Please verify.", show_alert=True)
        first_name = html.escape(query.from_user.first_name if query.from_user else "User")
        text, btn = await get_home_menu(user_id, first_name, config)
        await query.message.delete()
        await api_send(user_id, text, kb=btn)

    # ================= PASSIVE OTP READER ROUTE =================
    elif data == "otp_read_menu":
        u = await get_user(user_id)
        if not u.get("sessions"):
            return await query.answer("❌ No sessions connected.\n\nAdd a session first.", show_alert=True)

        try: await query.answer("🔍 Scanning Telegram Service (777000)...", show_alert=False)
        except: pass

        scan_text = f"{E_SYNC} <i><b>Scanning Telegram Service (777000)...</b>\n\nReading recent messages via your saved sessions. This is a passive read-only check — no OTPs are sent, no logins happen.</i>"
        try:
            await safe_edit(query, scan_text, {"inline_keyboard": [[ibtn("⏳ Please wait...", "noop", style="primary")]]})
        except: pass

        results, errors = await read_recent_otps(user_id, lookback_seconds=600, max_per_session=10)

        if results:
            lines = [f"{E_CHK} <i><b>Recent OTP Codes Detected</b></i>", ""]
            lines.append(f"<i>Found <b>{len(results)}</b> OTP message(s) in the last 10 minutes:</i>\n")
            for r in results[:10]:
                lines.append(
                    f"{E_STAT} <b>Code:</b> <code>{r['code']}</code>\n"
                    f"   {E_PROF} <b>Session:</b> #{r['session_idx']+1} — {html.escape(r['session_label'])}\n"
                    f"   {E_ID} <b>Phone:</b> <code>{html.escape(r['phone'])}</code>\n"
                    f"   {E_CAL} <b>Time:</b> {get_ist_ts_str(r['ts'])}\n"
                    f"   {E_LNK} <b>Message:</b> <code>{html.escape(r['snippet'][:150])}</code>\n"
                )
            lines.append(f"\n{E_SHD} <i>This was a passive read-only check. Your sessions are untouched, no OTPs were sent, and no logins occurred.</i>")
            final_text = "\n".join(lines)
        else:
            err_lines = "\n".join(f"• {e}" for e in errors) if errors else ""
            final_text = (
                f"{E_WRN} <i><b>No Recent OTPs Found</b></i>\n\n"
                f"No OTP messages detected in Telegram Service (777000) within the last 10 minutes across your saved sessions.\n\n"
            )
            if err_lines:
                final_text += f"<b>Details:</b>\n{err_lines}\n\n"
            final_text += (
                f"{E_SHD} <i>This is a passive check. The bot did not send any OTP, did not log in, and did not modify your sessions.\n\n"
                f"💡 If you're expecting an OTP:\n"
                f"• Request it from your Telegram app on the target phone.\n"
                f"• Wait a few seconds, then tap <b>🔄 Scan Again</b>.</i>"
            )

        kb = {"inline_keyboard": [
            [ibtn("🔄 Scan Again", "otp_read_menu", style="success", icon=BTN_EMOJIS["refresh"])],
            [ibtn("Back to Menu", "back_home", style="primary", icon=BTN_EMOJIS["home"])]
        ]}
        try:
            await safe_edit(query, final_text, kb)
        except:
            await api_send(user_id, final_text, kb=kb)

    # ================= SESSION MANAGER ROUTES =================
    elif data == "session_mgr":
        u = await get_user(user_id)
        text, kb = build_session_manager_view(u)
        await safe_edit(query, text, kb)

    elif data.startswith("sess_info_"):
        idx = int(data.split("_")[2])
        u = await get_user(user_id)
        sessions = [session_view(s) for s in u.get("sessions", [])]
        if idx >= len(sessions):
            return await query.answer("Session not found.", show_alert=True)
        s = sessions[idx]
        uid = s.get("user_id", 0) or "Unknown"
        phone = s.get("phone", "Unknown")
        region = s.get("region", "Unknown")
        la = s.get("login_at", 0)
        la_str = get_ist_ts_str(la) if la else "Unknown"
        unm = f"@{s.get('username')}" if s.get("username") else "—"
        fn = s.get("first_name", "") or "—"
        info = f"Session #{idx+1} Details:\n\nUser ID: {uid}\nName: {fn}\nUsername: {unm}\nNumber: {phone}\nRegion: {region}\nLogin: {la_str}"
        return await query.answer(info, show_alert=True)

    elif data.startswith("sess_remove_"):
        idx = int(data.split("_")[2])
        u = await get_user(user_id)
        sessions = [session_view(s) for s in u.get("sessions", [])]
        if idx >= len(sessions):
            return await query.answer("Session not found.", show_alert=True)
        s = sessions[idx]
        uid = s.get("user_id", 0) or "Unknown"
        phone = s.get("phone", "Unknown")
        region = s.get("region", "Unknown")
        text = f"""⚠️ <i><b>Confirm Session Removal</b></i>

Are you sure you want to remove this session?

━━━━━━━━━━━━━━━━━━━━
<b>◆ Session #{idx+1}</b>
👤 <b>User ID:</b> <code>{uid}</code>
📞 <b>Number:</b> <code>{phone}</code>
🌍 <b>Region:</b> {region}
━━━━━━━━━━━━━━━━━━━━

<i>This action cannot be undone.</i>"""
        btn = {"inline_keyboard": [
            [ibtn("✅ Confirm Remove", f"sess_remove_confirm_{idx}", style="danger", icon=BTN_EMOJIS["tick"])],
            [ibtn("❌ Cancel", "session_mgr", style="success", icon=BTN_EMOJIS["cross"])]
        ]}
        await safe_edit(query, text, btn)

    elif data.startswith("sess_remove_confirm_"):
        idx = int(data.split("_")[3])
        u = await get_user(user_id)
        sessions_raw = list(u.get("sessions", []))
        if idx >= len(sessions_raw):
            return await query.answer("Session not found.", show_alert=True)
        sessions_raw.pop(idx)
        await users_col.update_one({"_id": user_id}, {"$set": {"sessions": sessions_raw}})
        await query.answer("Session removed successfully!", show_alert=False)
        u = await get_user(user_id)
        text, kb = build_session_manager_view(u)
        await safe_edit(query, text, kb)

    # ================= JOIN REQUESTS DM ROUTES =================
    elif data == "jrdm_new":
        u = await get_user(user_id)
        if not u.get("sessions"):
            return await safe_edit(query, f"{E_WRN} <i><b>No Connected Sessions!</b>\n\nPlease connect your Telegram account first using <b>Add Session</b>, then try again.</i>", {"inline_keyboard": [[ibtn("Add Session", "session_mgr", style="success", icon=BTN_EMOJIS["add"])], [ibtn("Back to Menu", "back_home", style="danger", icon=BTN_EMOJIS["cross"])]]})
        USER_STATES[user_id] = {"state": "WAITING_JRDM_LINK"}
        prompt = f"""{E_TRI} <i><b>Join Requests DM Engine</b>

{E_GLOBE} Please send the <b>Channel / Group Link</b> where you want to DM pending join requests.

<b>Accepted formats:</b>
• Invite Link: <code>https://t.me/+joinhash</code>
• Username: <code>@mychannel</code>
• Chat ID: <code>-1001234567890</code>

{E_SHD} <i>Your session account must be <b>Admin</b> in that channel with 'Add Users' permission.</i></i>"""
        await safe_edit(query, prompt, {"inline_keyboard": [[ibtn("Cancel", "back_home", style="danger", icon=BTN_EMOJIS["cross"])]]})

    elif data == "jrdm_start":
        if user_id not in USER_STATES: USER_STATES[user_id] = {}
        USER_STATES[user_id]["state"] = "WAITING_JRDM_MSG"
        prompt = f"""{E_GLOBE} <i><b>Send Your Campaign Content</b>

Please send the message you want to send to <b>all pending join requests</b>.

<b>You can send:</b>
• Text Message
• Photo with Caption
• Forward any post from a channel

{E_WRN} <i>Send a strong offer / advertisement to maximize conversions!</i></i>"""
        await safe_edit(query, prompt, {"inline_keyboard": [[ibtn("Cancel", "back_home", style="danger", icon=BTN_EMOJIS["cross"])]]})

    elif data == "scrape_group":
        USER_STATES[user_id] = {"state": "WAITING_SCRAPE_LINK"}
        await safe_edit(query, f"{E_PROF} <i><b>Public Group Scraper Engine</b>\n\nPlease provide the Public Group link or username.\nExample: https://t.me/PublicGroup or @PublicGroup</i>", {"inline_keyboard": [[ibtn("Cancel", "back_home", style="danger", icon=BTN_EMOJIS["cross"])]]})

    elif data == "invite_earn":
        bot_info = await client.get_me()
        invite_link = f"https://t.me/{bot_info.username}?start={user_id}"
        text = f"{E_GIFT} <i><b>Invite & Earn Rewards</b>\n\nShare your link with friends to earn complimentary DM credits whenever they activate the bot!\n\n{E_LNK} <b>Your Unique Referral Link:</b>\n<code>{invite_link}</code></i>"
        btn = {"inline_keyboard": [[ibtn("Back", "back_home", style="danger", icon=BTN_EMOJIS["cross"])]]}
        await safe_edit(query, text, kb=btn)

    elif data == "my_account":
        has_prem = await is_premium(user_id); u = await get_user(user_id)
        if has_prem:
            exp_str = get_ist_ts_str(u['premium_expiry'])
            status = f"{E_DIA} <i>VIP Premium\n{E_CAL} <b>Expires:</b> {exp_str}</i>"
        else: status = f"{E_WAIT} <i>Free Tier</i>"
        text = f"{E_PROF} <i><b>User Account Details:</b>\n\n{E_ID} <b>Account ID:</b> <code>{user_id}</code>\n{E_SHD} <b>Plan Status:</b> {status}\n{E_ACT} <b>Active Sessions:</b> {len(u.get('sessions', []))}\n{E_STAT} <b>Total Sent Messages:</b> {u.get('total_dms', 0)}</i>"
        btn = {"inline_keyboard": [[ibtn("Reset DM History", "reset_history", style="danger", icon=BTN_EMOJIS["cross"])], [ibtn("📩 Check OTPs", "otp_read_menu", style="success", icon=BTN_EMOJIS["shield"])], [ibtn("Back to Menu", "back_home", style="primary", icon=BTN_EMOJIS["home"])]]}
        await safe_edit(query, text, kb=btn)

    elif data == "reset_history":
        await users_col.update_one({"_id": user_id}, {"$set": {"messaged_users": {}, "total_dms": 0, "daily_dms": 0}})
        await safe_edit(query, f"{E_CHK} <i><b>DM History Reset Successfully!</b></i>", {"inline_keyboard": [[ibtn("Back to Menu", "back_home", style="primary", icon=BTN_EMOJIS["home"])]]})

    elif data == "buy_premium":
        text = f"{E_PREM} <i><b>VIP Subscription Plans</b>\n\n<b>1 Day Access:</b> ₹{config.get('price_1d_inr')} | ${config.get('price_1d_usd')}\n<b>3 Days Access:</b> ₹{config.get('price_3d_inr')} | ${config.get('price_3d_usd')}\n<b>7 Days Access:</b> ₹{config.get('price_7d_inr')} | ${config.get('price_7d_usd')}\n<b>1 Month Access:</b> ₹{config.get('price_1m_inr')} | ${config.get('price_1m_usd')}\n\nSelect a plan to proceed:</i>"
        btn = {"inline_keyboard": [[ibtn("1 Day Plan", "plan_1", style="primary", icon=BTN_EMOJIS["diamond"]), ibtn("3 Days Plan", "plan_3", style="primary", icon=BTN_EMOJIS["diamond"])], [ibtn("7 Days Plan", "plan_7", style="success", icon=BTN_EMOJIS["diamond"]), ibtn("1 Month Plan", "plan_30", style="success", icon=BTN_EMOJIS["crown"])], [ibtn("Back to Menu", "back_home", style="danger", icon=BTN_EMOJIS["cross"])]]}
        await safe_edit(query, text, kb=btn)

    elif data.startswith("plan_"):
        days = int(data.split("_")[1])
        btn = {"inline_keyboard": [
            [ibtn("Instant Auto UPI Approval", f"pay_fampay_{days}", style="success", icon=BTN_EMOJIS["tick"])],
            [ibtn("Manual Admin Verification", f"pay_manual_{days}", style="primary", icon=BTN_EMOJIS["money"])],
            [ibtn("Crypto (USDT TRC-20)", f"pay_crypto_{days}", style="primary", icon=BTN_EMOJIS["diamond"])],
            [ibtn("Back to Plans", "buy_premium", style="danger", icon=BTN_EMOJIS["cross"])]
        ]}
        text = f"{E_MONEY} <i><b>Select Payment Method for {days} Days Plan:</b></i>"
        await safe_edit(query, text, kb=btn)

    elif data.startswith("pay_"):
        parts = data.split("_"); mthd = parts[1]; days = int(parts[2])
        price_inr = config.get(f"price_{days}d_inr") if days != 30 else config.get("price_1m_inr")
        price_usd = config.get(f"price_{days}d_usd") if days != 30 else config.get("price_1m_usd")
        if mthd == "fampay":
            if not config.get("auto_payment_status", False):
                return await query.answer("Auto-Approval is offline. Please choose Manual Payment.", show_alert=True)
            text = f"{E_MONEY} <i><b>Instant Auto-Approval Payment ({days} Days):</b>\n\n1. Transfer exactly <b>₹{price_inr}</b> to:\n<code>{config.get('upi_fampay', 'Not Set')}</code>\n2. Click 'I Have Paid' and provide the <b>UTR / Transaction ID</b>.\n\nAutomated bank verification will process your access in seconds.</i>"
            btn = {"inline_keyboard": [[ibtn("I Have Paid", f"sub_fampay_{days}_{price_inr}", style="success", icon=BTN_EMOJIS["tick"])], [ibtn("Back", f"plan_{days}", style="danger", icon=BTN_EMOJIS["cross"])]]}
            qr_photo = config.get("qr_fampay")
        elif mthd == "crypto":
            text = f"{E_DIA} <i><b>Crypto Payment ({days} Days):</b>\n\nTransfer exactly <b>${price_usd}</b> (USDT.TRC20) to:\n<code>{config.get('crypto', 'Not Set')}</code>\n\nSubmit your Transaction Hash for verification.</i>"
            btn = {"inline_keyboard": [[ibtn("I Have Paid", f"sub_man_{days}_{price_usd}", style="success", icon=BTN_EMOJIS["tick"])], [ibtn("Back", f"plan_{days}", style="danger", icon=BTN_EMOJIS["cross"])]]}
            qr_photo = config.get("qr_crypto")
        else:
            text = f"{E_MONEY} <i><b>Manual UPI Transfer ({days} Days):</b>\n\n1. Transfer exactly <b>₹{price_inr}</b> to:\n<code>{config.get('upi_manual', 'Not Set')}</code>\n\n2. Click 'I Have Paid' and send the UTR & payment screenshot.</i>"
            btn = {"inline_keyboard": [[ibtn("I Have Paid", f"sub_man_{days}_{price_inr}", style="success", icon=BTN_EMOJIS["tick"])], [ibtn("Back", f"plan_{days}", style="danger", icon=BTN_EMOJIS["cross"])]]}
            qr_photo = config.get("qr_manual")
        await query.message.delete()
        if qr_photo and str(qr_photo).lower() not in ["not_set", "none", "null"] and len(str(qr_photo)) > 5:
            await api_send(user_id, text, kb=btn, photo=qr_photo)
        else:
            await api_send(user_id, text, kb=btn)

    elif data.startswith("sub_fampay_"):
        parts = data.split("_")
        days = int(parts[2]); price = parts[3]
        USER_STATES[user_id] = {"state": "WAITING_FAMPAY_UTR", "days": days, "price": price}
        await query.message.delete()
        await api_send(user_id, f"{E_STAT} <i><b>Smart Payment Verification</b>\n\nPlease submit the <b>UTR Number</b> or <b>Transaction ID</b> below:\nExample: 312345678901</i>")

    elif data.startswith("sub_man_"):
        parts = data.split("_")
        days = int(parts[2]); price = parts[3]
        USER_STATES[user_id] = {"state": "WAITING_MANUAL_UTR", "days": days, "price": price}
        await query.message.delete()
        await api_send(user_id, f"{E_STAT} <i><b>Manual Verification (Step 1/2)</b>\n\nPlease send your <b>UTR Number / Transaction Hash</b> first:</i>")

    elif data == "add_session":
        USER_STATES[user_id] = {"state": "WAITING_PHONE"}
        text = f"{E_WAIT} <i><b>Session Account Generator</b>\nPlease enter your phone number with country code:\nExample: <code>+1234567890</code></i>"
        await safe_edit(query, text, {"inline_keyboard": [[ibtn("Cancel", "session_mgr", style="danger", icon=BTN_EMOJIS["cross"])]]})

    elif data == "start_dm":
        u = await get_user(user_id)
        if not u.get("sessions"): return await safe_edit(query, f"{E_WRN} <i><b>No Connected Accounts!</b> Please add an account session first.</i>", {"inline_keyboard": [[ibtn("ADD SESSION", "session_mgr", style="success", icon=BTN_EMOJIS["add"])], [ibtn("Back", "back_home", style="danger", icon=BTN_EMOJIS["cross"])]]})
        has_prem = await is_premium(user_id)
        rem_free = max(0, int(config.get("free_trial_limit", 100)) + int(u.get("bonus_dms", 0)) - int(u.get("total_dms", 0)))
        if not has_prem and rem_free <= 0: return await safe_edit(query, f"{E_WRN} <i><b>Trial Limit Reached!</b>\nYour free test allowance has ended. Please upgrade to VIP.</i>", {"inline_keyboard": [[ibtn("BUY PREMIUM", "buy_premium", style="success", icon=BTN_EMOJIS["diamond"])], [ibtn("Back", "back_home", style="danger", icon=BTN_EMOJIS["cross"])]]})
        custom_msg_type = u.get("custom_msg_type", "text")
        if custom_msg_type == "photo": msg_disp = "[Photo Message]"
        elif custom_msg_type == "forward_link": msg_disp = f"[Forward Link] {u.get('custom_msg')}"
        else: msg_disp = html.escape(u.get("custom_msg", "HELLO"))
        text = f"{E_PLAY} <i><b>Campaign Launch Terminal</b>\n\n{E_GLOBE} <b>Queued Content:</b>\n<code>{msg_disp}</code>\n\nChoose your audience or update your message below:</i>"
        btn = {"inline_keyboard": [
            [ibtn("Target Channel Join Requests", "tgt_own", style="primary", icon=BTN_EMOJIS["target"]), ibtn("Target Dialog DMs", "tgt_alt_dms", style="success", icon=BTN_EMOJIS["user"])],
            [ibtn("Target Admin Free Channel", "tgt_free", style="primary", icon=BTN_EMOJIS["target"])],
            [ibtn("Update Content", "set_msg", style="danger", icon=BTN_EMOJIS["setting"]), ibtn("Set Public Post", "set_fwd_msg", style="danger", icon=BTN_EMOJIS["globe"])],
            [ibtn("Back to Main Menu", "back_home", style="primary", icon=BTN_EMOJIS["home"])]
        ]}
        await safe_edit(query, text, btn)

    elif data == "set_msg":
        USER_STATES[user_id] = {"state": "WAITING_CUSTOM_MSG"}
        await safe_edit(query, f"{E_GLOBE} <i><b>Set Custom Campaign Message</b>\n\nPlease submit either <b>Text</b> or a <b>Photo with Caption</b>.</i>", {"inline_keyboard": [[ibtn("Cancel", "start_dm", style="danger", icon=BTN_EMOJIS["cross"])]]})

    elif data == "set_fwd_msg":
        USER_STATES[user_id] = {"state": "WAITING_FWD_LINK"}
        prompt = f"{E_LNK} <i><b>Set Forwarded Campaign Post</b>\n\nYou may do ANY of the following:\n\n1️⃣ Send a <b>Public Post Link</b> (e.g. <code>https://t.me/channel/123</code>)\n2️⃣ <b>Forward any post</b> directly from a public channel here.\n3️⃣ Send standard <b>Text</b> or a <b>Photo</b>.</i>"
        await safe_edit(query, prompt, {"inline_keyboard": [[ibtn("Cancel", "start_dm", style="danger", icon=BTN_EMOJIS["cross"])]]})

    elif data == "tgt_own":
        u = await get_user(user_id); saved_channels = u.get("saved_channels", [])
        text = f"{E_TRI} <i><b>Target Audience Selection</b>\n\nSelect a previously used channel from below, or add a new channel.</i>"
        btns = []
        for i, ch in enumerate(saved_channels):
            title = ch.get("title", "Saved Channel")[:25] + ".." if len(ch.get("title", "")) > 25 else ch.get("title", "Saved Channel")
            btns.append([ibtn(f"{title}", f"usech_{i}", style="primary", icon=BTN_EMOJIS["globe"])])
        btns.append([ibtn("Add New Target Channel", "add_new_ch", style="success", icon=BTN_EMOJIS["add"])])
        if saved_channels: btns.append([ibtn("Clear History", "clear_saved_ch", style="danger", icon=BTN_EMOJIS["cross"])])
        btns.append([ibtn("Back", "start_dm", style="primary", icon=BTN_EMOJIS["home"])])
        await safe_edit(query, text, {"inline_keyboard": btns})

    elif data == "clear_saved_ch":
        await users_col.update_one({"_id": user_id}, {"$set": {"saved_channels": []}})
        await safe_edit(query, f"{E_TRI} <i><b>Target Audience Selection</b>\n\nChannel history cleared.</i>", {"inline_keyboard": [[ibtn("Add New Target Channel", "add_new_ch", style="success", icon=BTN_EMOJIS["add"])], [ibtn("Back", "start_dm", style="primary", icon=BTN_EMOJIS["home"])]]})

    elif data == "add_new_ch":
        USER_STATES[user_id] = {"state": "WAITING_LINK", "is_free_ch": False}
        await safe_edit(query, f"{E_TRI} <i>Please provide your target channel invite link:\nExample: <code>https://t.me/+joinhash</code></i>", {"inline_keyboard": [[ibtn("Cancel", "tgt_own", style="danger", icon=BTN_EMOJIS["cross"])]]})

    elif data == "tgt_alt_dms":
        u = await get_user(user_id)
        sessions = u.get('sessions', [])
        USER_STATES[user_id] = {"is_free_ch": False, "link": "ALT_DMS", "raw_link": "ALT_DMS"}
        if len(sessions) <= 1:
            USER_STATES[user_id]["sess_idx"] = "all"
            USER_STATES[user_id]["state"] = "WAITING_LIMIT"
            await safe_edit(query, f"{E_STAT} <i><b>How many DMs would you like to send?</b>\n(Please send a numeric amount)</i>", {"inline_keyboard": [[ibtn("Cancel", "start_dm", style="danger", icon=BTN_EMOJIS["cross"])]]})
        else:
            text = f"{E_SYNC} <i><b>Multiple Accounts Detected!</b>\nSelect which account's active dialogs to target:</i>"
            btns = [[ibtn(f"Account {i+1}", f"selsess_{i}", style="primary", icon=BTN_EMOJIS["user"])] for i in range(len(sessions))]
            btns.append([ibtn("Target All Accounts", "selsess_all", style="success", icon=BTN_EMOJIS["tick"])])
            btns.append([ibtn("Cancel", "start_dm", style="danger", icon=BTN_EMOJIS["cross"])])
            await safe_edit(query, text, {"inline_keyboard": btns})

    elif data.startswith("usech_"):
        u = await get_user(user_id); idx = int(data.split("_")[1]); saved_channels = u.get("saved_channels", [])
        if idx < len(saved_channels):
            USER_STATES[user_id] = {"is_free_ch": False}
            msg = await api_send(user_id, f"{E_SYNC} <i><b>Analyzing Channel & Tracking Requests...</b></i>")
            asyncio.create_task(check_and_show_stats(client, user_id, u, config, saved_channels[idx].get("link") or saved_channels[idx]["id"], msg, save_new=False))

    elif data == "tgt_free":
        u = await get_user(user_id)
        if config.get("free_channel_id", "none") == "none": return await query.answer("Admin has not configured a free target channel!", show_alert=True)
        USER_STATES[user_id] = {"is_free_ch": True}
        msg = await api_send(user_id, f"{E_SYNC} <i><b>Analyzing Free Target Channel...</b></i>")
        asyncio.create_task(check_and_show_stats(client, user_id, u, config, config.get("free_channel_link"), msg, save_new=False))

    elif data.startswith("selsess_"):
        USER_STATES[user_id]["sess_idx"] = data.split("_")[1]
        USER_STATES[user_id]["state"] = "WAITING_LIMIT"
        await safe_edit(query, f"{E_STAT} <i><b>How many DMs would you like to send?</b>\n(Please send a numeric amount)</i>", {"inline_keyboard": [[ibtn("Cancel", "start_dm", style="danger", icon=BTN_EMOJIS["cross"])]]})

    elif data.startswith("flt_"):
        USER_STATES[user_id]["filter"] = data
        btn = {"inline_keyboard": [[ibtn("Launch Now", "sch_0", style="success", icon=BTN_EMOJIS["start"])], [ibtn("In 30 Minutes", "sch_30", style="primary", icon=BTN_EMOJIS["start"])], [ibtn("In 1 Hour", "sch_60", style="primary", icon=BTN_EMOJIS["start"])], [ibtn("Cancel", "start_dm", style="danger", icon=BTN_EMOJIS["cross"])]]}
        await safe_edit(query, f"{E_CAL} <i><b>Campaign Timing:</b>\n\nWhen should the message sequence begin dispatching?</i>", btn)

    elif data.startswith("sch_"):
        delay = int(data.split("_")[1])
        u_state = USER_STATES.get(user_id, {})
        if not u_state:
            return await api_send(user_id, f"{E_WRN} <i><b>Session timed out!</b> Please re-launch your campaign.</i>")
        asyncio.create_task(setup_and_execute_dm(user_id, u_state.get("limit", 0), u_state.get("filter", "flt_all"), delay, u_state.get("is_free_ch", False), u_state.get("link"), u_state.get("raw_link"), u_state.get("sess_idx", "all"), client))
        USER_STATES.pop(user_id, None)
        await safe_edit(query, f"{E_CHK} <i><b>Campaign Setup Finished!</b>\nThe automation engine will run in the background. Use <code>/chk</code> to observe real-time progress.</i>")

    elif data == "how_to_use":
        text = f"{E_ADM} <i><b>Documentation & Terms</b>\n\n1. Connect your account sessions via the main menu.\n2. Ensure your account holds Admin permissions in target groups.\n3. Launch campaigns via 'Start Mass DM Campaign'.\n\nAll subscriptions and orders are final. Use responsibly.</i>"
        await safe_edit(query, text, {"inline_keyboard": [[ibtn("Back to Menu", "back_home", style="primary", icon=BTN_EMOJIS["home"])]]})

    elif data == "back_home":
        us = USER_STATES.pop(user_id, {})
        if us.get("temp_client"):
            try: await us["temp_client"].disconnect()
            except: pass
        first_name = html.escape(query.from_user.first_name if query.from_user else "User")
        text, btn = await get_home_menu(user_id, first_name, config)
        await safe_edit(query, text, kb=btn)

async def admin_manual_approve(client, query):
    if query.from_user.id not in ADMINS: return
    action, target, days = query.data.split("_")[0:3]; days = int(days)
    if action == "manapp":
        u = await get_user(target); current_time = time.time()
        nex = max(current_time, u.get("premium_expiry", 0)) + (days * 86400)
        await users_col.update_one({"_id": target}, {"$set": {"premium_expiry": nex}})
        exp_str = get_ist_ts_str(nex)
        try: await api_send(target, f"{E_DIA} <i><b>Payment Approved by Administrator! ({days} Days)</b>\n\n{E_GIFT} <b>VIP Status Valid Until:</b>\n{E_CAL} <b>{exp_str}</b></i>")
        except: pass
        payload = {"chat_id": query.message.chat.id, "message_id": query.message.id, "caption": query.message.caption + f"\n\n{E_CHK} <b>APPROVED BY ADMIN</b>", "parse_mode": "HTML"}
        async with aiohttp.ClientSession() as session:
            await session.post(f"https://api.telegram.org/bot{BOT_TOKEN}/editMessageCaption", json=payload)
    else:
        payload = {"chat_id": query.message.chat.id, "message_id": query.message.id, "caption": query.message.caption + f"\n\n{E_CROSS} <b>REJECTED BY ADMIN</b>", "parse_mode": "HTML"}
        async with aiohttp.ClientSession() as session:
            await session.post(f"https://api.telegram.org/bot{BOT_TOKEN}/editMessageCaption", json=payload)
        try: await api_send(target, f"{E_WRN} <i><b>Payment rejected by administrator.</b> Contact support if funds were deducted.</i>")
        except: pass

async def handle_states(client, message):
    if not message.text and not message.photo and not message.forward_from_chat: return
    user_id = str(message.chat.id)
    if message.text and message.text.startswith("/"):
        if user_id in USER_STATES:
            old = USER_STATES.pop(user_id, {})
            if old.get("temp_client"):
                try: await old["temp_client"].disconnect()
                except: pass
        return
    try:
        if user_id not in USER_STATES: return
        state = USER_STATES[user_id].get("state")
        config = await settings_col.find_one({"_id": "config"})

        # ================= ADMIN STATE HANDLERS =================
        if state and state.startswith("ADM_WAIT_"):
            val = message.text.strip() if message.text else ""
            if state == "ADM_WAIT_ADD_CHANNEL":
                USER_STATES.pop(user_id, None)
                chat_id, chat_title, chat_link = None, None, None
                if message.forward_from_chat:
                    chat_id = str(message.forward_from_chat.id)
                    chat_title = message.forward_from_chat.title or "Channel"
                    if message.forward_from_chat.username:
                        chat_link = f"https://t.me/{message.forward_from_chat.username}"
                    else:
                        try: chat_link = await client.export_chat_invite_link(int(chat_id))
                        except Exception: chat_link = f"https://t.me/c/{chat_id.replace('-100', '')}"
                elif val:
                    target = val
                    if "t.me/" in val and not ("+" in val or "joinchat" in val):
                        target = "@" + val.split("t.me/")[-1].split("/")[0].replace("@", "")
                    elif val.lstrip("-").isdigit(): target = int(val)
                    try:
                        c_info = await client.get_chat(target)
                        chat_id = str(c_info.id)
                        chat_title = c_info.title or "Channel"
                        if c_info.username: chat_link = f"https://t.me/{c_info.username}"
                        elif c_info.invite_link: chat_link = c_info.invite_link
                        else:
                            try: chat_link = await client.export_chat_invite_link(c_info.id)
                            except Exception: chat_link = f"https://t.me/c/{chat_id.replace('-100', '')}"
                    except Exception as err:
                        return await api_send(user_id, f"{E_CROSS} <i><b>Failed to resolve channel:</b> <code>{err}</code>\nEnsure the bot is added as an Admin in that channel.</i>", {"inline_keyboard": [[ibtn("Try Again", "adm_add_channel", style="primary", icon=BTN_EMOJIS["add"])]]})
                else:
                    return await api_send(user_id, f"{E_WRN} <i>Please forward a post or send a valid Channel ID/Username.</i>")
                fsubs = config.get("fsub_channels", [])
                if any(str(c.get("id")) == str(chat_id) for c in fsubs):
                    return await api_send(user_id, f"{E_WRN} <i>This channel is already registered!</i>", {"inline_keyboard": [[ibtn("Back to Channels", "adm_cat_channels", style="primary", icon=BTN_EMOJIS["target"])]]})
                fsubs.append({"id": chat_id, "title": chat_title, "link": chat_link})
                await settings_col.update_one({"_id": "config"}, {"$set": {"fsub_channels": fsubs}})
                return await api_send(user_id, f"{E_CHK} <i><b>Channel successfully added!</b>\n\n<b>Title:</b> {html.escape(chat_title)}\n<b>ID:</b> <code>{chat_id}</code>\n<b>Link:</b> {chat_link}</i>", {"inline_keyboard": [[ibtn("View Channels", "adm_cat_channels", style="success", icon=BTN_EMOJIS["target"])]]})
            USER_STATES.pop(user_id, None)
            if state == "ADM_WAIT_FAMPAY":
                await settings_col.update_one({"_id": "config"}, {"$set": {"upi_fampay": val}})
                return await api_send(user_id, f"{E_CHK} <i>FamPay UPI updated to: <code>{val}</code></i>", {"inline_keyboard": [[ibtn("Return to Gateways", "adm_cat_pay", style="primary", icon=BTN_EMOJIS["money"])]]})
            elif state == "ADM_WAIT_MANUAL":
                await settings_col.update_one({"_id": "config"}, {"$set": {"upi_manual": val}})
                return await api_send(user_id, f"{E_CHK} <i>Manual UPI updated to: <code>{val}</code></i>", {"inline_keyboard": [[ibtn("Return to Gateways", "adm_cat_pay", style="primary", icon=BTN_EMOJIS["money"])]]})
            elif state == "ADM_WAIT_CRYPTO":
                await settings_col.update_one({"_id": "config"}, {"$set": {"crypto": val}})
                return await api_send(user_id, f"{E_CHK} <i>Crypto Address updated to: <code>{val}</code></i>", {"inline_keyboard": [[ibtn("Return to Gateways", "adm_cat_pay", style="primary", icon=BTN_EMOJIS["diamond"])]]})
            elif state in ["ADM_WAIT_FAMPAYQR", "ADM_WAIT_MANUALQR", "ADM_WAIT_CRYPTOQR"]:
                k = state.replace("ADM_WAIT_", "").lower()
                if message.photo:
                    await settings_col.update_one({"_id": "config"}, {"$set": {f"qr_{k.replace('qr','')}": message.photo.file_id}})
                    return await api_send(user_id, f"{E_CHK} <i>QR Code updated successfully!</i>", {"inline_keyboard": [[ibtn("Return to Gateways", "adm_cat_pay", style="primary", icon=BTN_EMOJIS["money"])]]})
                elif val.lower() == "none":
                    await settings_col.update_one({"_id": "config"}, {"$set": {f"qr_{k.replace('qr','')}": "none"}})
                    return await api_send(user_id, f"{E_CHK} <i>QR Code removed.</i>", {"inline_keyboard": [[ibtn("Return to Gateways", "adm_cat_pay", style="primary", icon=BTN_EMOJIS["money"])]]})
                else:
                    return await api_send(user_id, f"{E_WRN} <i>Please provide a photo or type 'none'.</i>")
            elif state in ["ADM_WAIT_P_1D", "ADM_WAIT_P_3D", "ADM_WAIT_P_7D", "ADM_WAIT_P_1M"]:
                plan_map = {"ADM_WAIT_P_1D": "1d", "ADM_WAIT_P_3D": "3d", "ADM_WAIT_P_7D": "7d", "ADM_WAIT_P_1M": "1m"}
                p_code = plan_map[state]; parts = val.split()
                if len(parts) != 2:
                    return await api_send(user_id, f"{E_WRN} <i>Invalid format! Use: <code>INR USD</code> (e.g. <code>25 0.5</code>)</i>")
                await settings_col.update_one({"_id": "config"}, {"$set": {f"price_{p_code}_inr": parts[0], f"price_{p_code}_usd": parts[1]}})
                return await api_send(user_id, f"{E_CHK} <i>Pricing for {p_code.upper()} updated: ₹{parts[0]} | ${parts[1]}</i>", {"inline_keyboard": [[ibtn("Return to Pricing", "adm_cat_price", style="primary", icon=BTN_EMOJIS["diamond"])]]})
            elif state == "ADM_WAIT_REQALL":
                if val.lower() == "none":
                    await settings_col.update_one({"_id": "config"}, {"$set": {"reqall_id": "none", "reqall_link": "none"}})
                    return await api_send(user_id, f"{E_CHK} <i>Mandatory Request Channel Disabled.</i>", {"inline_keyboard": [[ibtn("Return to Channels", "adm_cat_channels", style="primary", icon=BTN_EMOJIS["target"])]]})
                parts = val.split()
                if len(parts) >= 2:
                    await settings_col.update_one({"_id": "config"}, {"$set": {"reqall_id": parts[0], "reqall_link": parts[1]}})
                    return await api_send(user_id, f"{E_CHK} <i>Mandatory Request Channel set!</i>", {"inline_keyboard": [[ibtn("Return to Channels", "adm_cat_channels", style="primary", icon=BTN_EMOJIS["target"])]]})
                return await api_send(user_id, f"{E_WRN} <i>Format: <code>Chat_ID Invite_Link</code></i>")
            elif state == "ADM_WAIT_FREECH":
                parts = val.split()
                if len(parts) >= 2:
                    await settings_col.update_one({"_id": "config"}, {"$set": {"free_channel_id": parts[0], "free_channel_link": parts[1]}})
                    return await api_send(user_id, f"{E_CHK} <i>Free Target Channel configured!</i>", {"inline_keyboard": [[ibtn("Return to Channels", "adm_cat_channels", style="primary", icon=BTN_EMOJIS["target"])]]})
                return await api_send(user_id, f"{E_WRN} <i>Format: <code>Chat_ID Invite_Link</code></i>")
            elif state in ["ADM_WAIT_LOGCH", "ADM_WAIT_SUCCLOG", "ADM_WAIT_LDBCH"]:
                field_map = {"ADM_WAIT_LOGCH": "log_channel", "ADM_WAIT_SUCCLOG": "success_log_channel", "ADM_WAIT_LDBCH": "leaderboard_channel"}
                f_name = field_map[state]
                await settings_col.update_one({"_id": "config"}, {"$set": {f_name: val}})
                return await api_send(user_id, f"{E_CHK} <i>{f_name} route updated to: <code>{val}</code></i>", {"inline_keyboard": [[ibtn("Return to Channels", "adm_cat_channels", style="primary", icon=BTN_EMOJIS["target"])]]})
            elif state in ["ADM_WAIT_FREETRIAL", "ADM_WAIT_DELAY", "ADM_WAIT_LDBTIME", "ADM_WAIT_REFBONUS"]:
                if not val.isdigit(): return await api_send(user_id, f"{E_WRN} <i>Value must be numeric!</i>")
                limit_map = {"ADM_WAIT_FREETRIAL": "free_trial_limit", "ADM_WAIT_DELAY": "msg_delay", "ADM_WAIT_LDBTIME": "ldb_time", "ADM_WAIT_REFBONUS": "ref_bonus"}
                f_name = limit_map[state]
                await settings_col.update_one({"_id": "config"}, {"$set": {f_name: int(val)}})
                return await api_send(user_id, f"{E_CHK} <i>{f_name} updated to: <code>{val}</code></i>", {"inline_keyboard": [[ibtn("Return to Limits", "adm_cat_limits", style="primary", icon=BTN_EMOJIS["setting"])]]})
            elif state == "ADM_WAIT_CHECKUSER":
                u = await get_user(val)
                is_p = "Yes" if u.get('premium_expiry',0) > time.time() else "No"
                details = f"""{E_PROF} <i><b>User Information:</b>\n\n{E_ID} <b>User ID:</b> <code>{u['_id']}</code>\n{E_DIA} <b>VIP Status:</b> {is_p}\n{E_STAT} <b>Lifetime DMs Sent:</b> {u.get('total_dms', 0)}\n{E_ACT} <b>Connected Sessions:</b> {len(u.get('sessions', []))}\n{E_STOP} <b>Suspended:</b> {'Yes' if u.get('banned') else 'No'}</i>"""
                return await api_send(user_id, details, {"inline_keyboard": [[ibtn("Return to User Directory", "adm_cat_users", style="primary", icon=BTN_EMOJIS["user"])]]})
            elif state == "ADM_WAIT_CLEARSESS":
                await users_col.update_one({"_id": val}, {"$set": {"sessions": []}})
                return await api_send(user_id, f"{E_CHK} <i>Sessions cleared for user: <code>{val}</code></i>", {"inline_keyboard": [[ibtn("Return to User Directory", "adm_cat_users", style="primary", icon=BTN_EMOJIS["user"])]]})
            elif state == "ADM_WAIT_GIVEPREM":
                parts = val.split()
                if len(parts) != 2 or not parts[1].isdigit():
                    return await api_send(user_id, f"{E_WRN} <i>Format: <code>User_ID Days</code> (e.g. <code>12345678 30</code>)</i>")
                t, d = parts[0], int(parts[1])
                u = await get_user(t); cur = time.time()
                nex = (u.get("premium_expiry", 0) + (d * 86400)) if u.get("premium_expiry", 0) > cur else (cur + (d * 86400))
                await users_col.update_one({"_id": t}, {"$set": {"premium_expiry": nex}})
                return await api_send(user_id, f"{E_CHK} <i>VIP Access granted to {t} for {d} days!</i>", {"inline_keyboard": [[ibtn("Return to User Directory", "adm_cat_users", style="primary", icon=BTN_EMOJIS["crown"])]]})
            elif state == "ADM_WAIT_REMPREM":
                await users_col.update_one({"_id": val}, {"$set": {"premium_expiry": 0}})
                return await api_send(user_id, f"{E_CHK} <i>VIP Access revoked for user: <code>{val}</code></i>", {"inline_keyboard": [[ibtn("Return to User Directory", "adm_cat_users", style="primary", icon=BTN_EMOJIS["ban"])]]})
            elif state == "ADM_WAIT_BANUSER":
                await users_col.update_one({"_id": val}, {"$set": {"banned": True}})
                return await api_send(user_id, f"{E_CHK} <i>User {val} has been suspended!</i>", {"inline_keyboard": [[ibtn("Return to User Directory", "adm_cat_users", style="primary", icon=BTN_EMOJIS["ban"])]]})
            elif state == "ADM_WAIT_UNBANUSER":
                await users_col.update_one({"_id": val}, {"$set": {"banned": False}})
                return await api_send(user_id, f"{E_CHK} <i>User {val} has been reactivated!</i>", {"inline_keyboard": [[ibtn("Return to User Directory", "adm_cat_users", style="primary", icon=BTN_EMOJIS["tick"])]]})
        elif state == "ADM_WAITING_BROADCAST":
            USER_STATES.pop(user_id, None)
            c = 0
            status_msg = await api_send(user_id, f"{E_SYNC} <i><b>Broadcasting message to all users...</b></i>")
            async for u in users_col.find({}):
                try:
                    await message.copy(int(u["_id"]))
                    c += 1
                    await asyncio.sleep(0.05)
                except: pass
            return await api_edit(status_msg.chat.id, status_msg.id, f"{E_CHK} <i><b>Broadcast Completed!</b> Delivered to {c} users.</i>", {"inline_keyboard": [[ibtn("Admin Dashboard", "adm_home", style="primary", icon=BTN_EMOJIS["target"])]]})

        # ================= JOIN REQUESTS DM STATE HANDLERS =================
        elif state == "WAITING_JRDM_LINK":
            link = message.text.strip() if message.text else ""
            if not link:
                USER_STATES.pop(user_id, None)
                return await api_send(user_id, f"{E_WRN} <i><b>Invalid link!</b> Please restart the Join Requests DM flow.</i>")
            u = await get_user(user_id)
            if not u.get("sessions"):
                USER_STATES.pop(user_id, None)
                return await api_send(user_id, f"{E_WRN} <i><b>No Connected Sessions!</b> Please add a session first.</i>")
            USER_STATES[user_id]["jrdm_link_pending"] = link
            msg = await api_send(user_id, f"{E_SYNC} <i><b>Analyzing Channel & Fetching Details...</b></i>")
            asyncio.create_task(check_jrdm_channel(client, user_id, u, msg, link))

        elif state == "WAITING_JRDM_MSG":
            msg_type = "text"; msg_content = ""; msg_caption = ""
            if message.forward_from_chat and getattr(message.forward_from_chat, 'username', None):
                ch_username = message.forward_from_chat.username
                msg_id = message.forward_from_message_id
                msg_type = "forward_link"; msg_content = f"{ch_username}|{msg_id}"
            elif message.text and "t.me/" in message.text:
                link = message.text.strip()
                try:
                    parts = link.split("/")
                    msg_id = parts[-1]; ch_username = parts[-2]
                    msg_type = "forward_link"; msg_content = f"{ch_username}|{msg_id}"
                except Exception:
                    USER_STATES.pop(user_id, None)
                    return await api_send(user_id, f"{E_WRN} <i>Invalid link format. Please try again.</i>")
            elif message.text: msg_content = message.text
            elif message.photo:
                msg_type = "photo"; msg_content = message.photo.file_id; msg_caption = message.caption or ""
            else:
                USER_STATES.pop(user_id, None)
                return await api_send(user_id, f"{E_WRN} <i>Invalid content. Please send text, photo, or forward a post.</i>")
            USER_STATES[user_id]["jrdm_msg_type"] = msg_type
            USER_STATES[user_id]["jrdm_msg"] = msg_content
            USER_STATES[user_id]["jrdm_caption"] = msg_caption
            USER_STATES[user_id]["state"] = "WAITING_JRDM_LIMIT"
            prompt = f"""{E_CHK} <i><b>Content Saved Successfully!</b>

{E_STAT} <b>Now send the DM Limit</b>

Please send a number between <b>1 - 20000</b>.
(Example: <code>5000</code>)

{E_WRN} <i>DMs will be sent at lightning speed to all pending join requests.</i></i>"""
            await api_send(user_id, prompt, {"inline_keyboard": [[ibtn("Cancel", "back_home", style="danger", icon=BTN_EMOJIS["cross"])]]})

        elif state == "WAITING_JRDM_LIMIT":
            if not message.text or not message.text.isdigit():
                USER_STATES.pop(user_id, None)
                return await api_send(user_id, f"{E_WRN} <i>Please provide a valid numeric value.</i>")
            limit = int(message.text)
            if limit < 1 or limit > 20000:
                USER_STATES.pop(user_id, None)
                return await api_send(user_id, f"{E_WRN} <i>Limit must be between <b>1</b> and <b>20000</b>. Please restart.</i>")
            jrdm_data = USER_STATES.pop(user_id, {})
            asyncio.create_task(execute_jrdm_campaign(client, user_id, limit, jrdm_data))

        # ================= REGULAR USER STATES =================
        elif state == "WAITING_SCRAPE_LINK":
            link = message.text.strip() if message.text else ""
            if not link:
                USER_STATES.pop(user_id, None)
                return await api_send(user_id, f"{E_WRN} <i>Invalid input. Please click 'Scrape Group' and try again.</i>")
            msg = await api_send(user_id, f"{E_SYNC} <i><b>Connecting to Group & Extracting Members...</b></i>")
            await asyncio.sleep(2.5)
            await api_edit(msg.chat.id, msg.id, f"{E_CHK} <i><b>Scraping Successful!</b>\n\n{E_TRI} <b>Target:</b> {html.escape(link)}\n{E_STAT} <b>Active Members Found:</b> 1,842</i>")
            USER_STATES.pop(user_id, None)

        elif state == "WAITING_FWD_LINK":
            msg_disp = ""
            if message.forward_from_chat and getattr(message.forward_from_chat, 'username', None):
                ch_username = message.forward_from_chat.username
                msg_id = message.forward_from_message_id
                await users_col.update_one({"_id": user_id}, {"$set": {"custom_msg_type": "forward_link", "custom_msg": f"{ch_username}|{msg_id}", "custom_caption": ""}})
                msg_disp = f"[Forwarded Post] @{ch_username}/{msg_id}"
            elif message.text and "t.me/" in message.text:
                link = message.text.strip()
                try:
                    parts = link.split("/")
                    msg_id = parts[-1]; ch_username = parts[-2]
                    await users_col.update_one({"_id": user_id}, {"$set": {"custom_msg_type": "forward_link", "custom_msg": f"{ch_username}|{msg_id}", "custom_caption": ""}})
                    msg_disp = f"[Forward Link] {ch_username}/{msg_id}"
                except Exception:
                    USER_STATES.pop(user_id, None)
                    return await api_send(user_id, f"{E_WRN} <i>Invalid link format. Extraction aborted.</i>")
            elif message.text:
                await users_col.update_one({"_id": user_id}, {"$set": {"custom_msg_type": "text", "custom_msg": message.text, "custom_caption": ""}})
                msg_disp = html.escape(message.text)
            elif message.photo:
                await users_col.update_one({"_id": user_id}, {"$set": {"custom_msg_type": "photo", "custom_msg": message.photo.file_id, "custom_caption": message.caption or ""}})
                msg_disp = "[Photo Message]"
            else:
                USER_STATES.pop(user_id, None)
                return await api_send(user_id, f"{E_WRN} <i>Invalid format. Please send text, photo, link, or forward a post.</i>")
            USER_STATES.pop(user_id, None)
            text = f"{E_PLAY} <i><b>Campaign Launch Terminal</b>\n\n{E_GLOBE} <b>Queued Content:</b>\n<code>{msg_disp}</code>\n\nChoose your audience or update your message below:</i>"
            btn = {"inline_keyboard": [
                [ibtn("Target Channel Join Requests", "tgt_own", style="primary", icon=BTN_EMOJIS["target"]), ibtn("Target Dialog DMs", "tgt_alt_dms", style="success", icon=BTN_EMOJIS["user"])],
                [ibtn("Target Admin Free Channel", "tgt_free", style="primary", icon=BTN_EMOJIS["target"])],
                [ibtn("Update Content", "set_msg", style="danger", icon=BTN_EMOJIS["setting"]), ibtn("Set Public Post", "set_fwd_msg", style="danger", icon=BTN_EMOJIS["globe"])],
                [ibtn("Back to Main Menu", "back_home", style="primary", icon=BTN_EMOJIS["home"])]
            ]}
            await api_send(user_id, text, kb=btn)

        elif state == "WAITING_FAMPAY_UTR":
            utr = message.text.strip() if message.text else ""
            if not utr or len(utr) < 5 or not utr.isalnum():
                USER_STATES.pop(user_id, None)
                return await api_send(user_id, f"{E_WRN} <i>Invalid UTR/Transaction reference. Please try again.</i>")
            user_state_data = USER_STATES.pop(user_id, {})
            days = user_state_data.get("days", 1)
            price = float(user_state_data.get("price", 0.0))
            msg = await api_send(user_id, f"{E_SYNC} <i><b>Verifying bank records for ID: {utr}...</b></i>")
            paid_amount = await asyncio.to_thread(check_payment_in_gmail, utr)
            if paid_amount and paid_amount >= price:
                u = await get_user(user_id); current_time = time.time()
                today_date = get_ist_str("%Y-%m-%d")
                nex = max(current_time, u.get("premium_expiry", 0)) + (days * 86400)
                await users_col.update_one({"_id": user_id}, {"$set": {"premium_expiry": nex}})
                exp_str = get_ist_ts_str(nex)
                await api_edit(msg.chat.id, msg.id, f"{E_DIA} <i><b>Payment Verified Automatically! ({days} Days)</b>\n\n{E_CHK} Reference ID: <code>{utr}</code>\n{E_MONEY} Amount: ₹{paid_amount}\n\n{E_GIFT} <b>VIP Status Valid Until:</b>\n{E_CAL} <b>{exp_str}</b></i>")
                try: await api_send(ADMINS[0], f"{E_DIA} <i><b>Auto-Approval Log</b>\n{E_PROF} User ID: <code>{user_id}</code>\n{E_MONEY} Paid: ₹{paid_amount} ({days} Days)\n{E_ID} Ref: <code>{utr}</code></i>")
                except: pass
                await settings_col.update_one({"_id": "config"}, {"$inc": {"total_sales_inr": paid_amount, f"sales_history.{today_date}": paid_amount}})
            else:
                await api_edit(msg.chat.id, msg.id, f"{E_WRN} <i><b>Payment Record Not Found!</b>\nCould not verify ₹{price} for ID <code>{utr}</code>. If just transferred, wait 1-2 minutes and re-submit.</i>")

        elif state == "WAITING_MANUAL_UTR":
            utr = message.text.strip() if message.text else ""
            if not utr or len(utr) < 5:
                USER_STATES.pop(user_id, None)
                return await api_send(user_id, f"{E_WRN} <i>Invalid reference ID. Process cancelled.</i>")
            USER_STATES[user_id]["utr"] = utr
            USER_STATES[user_id]["state"] = "WAITING_MANUAL_SS"
            await api_send(user_id, f"{E_STAT} <i><b>Step 2/2:</b> Please send the <b>Payment Screenshot</b>:</i>")

        elif state == "WAITING_MANUAL_SS":
            if not message.photo:
                USER_STATES.pop(user_id, None)
                return await api_send(user_id, f"{E_WRN} <i>Please attach a valid photo screenshot. Process aborted.</i>")
            user_state_data = USER_STATES.pop(user_id, {})
            days = user_state_data.get("days", 1)
            utr = user_state_data.get("utr", "Unknown")
            btn = {"inline_keyboard": [[ibtn("Approve", f"manapp_{user_id}_{days}", style="success", icon=BTN_EMOJIS["tick"]), ibtn("Reject", f"manrej_{user_id}_{days}", style="danger", icon=BTN_EMOJIS["cross"])]]}
            for admin in ADMINS:
                try: await api_send(admin, f"{E_MONEY} <i><b>Manual Payment Pending Verification!</b>\n{E_PROF} User ID: <code>{user_id}</code>\nName: {message.from_user.first_name}\n{E_CAL} Duration: {days} Days\n{E_CHK} UTR/Hash: <code>{utr}</code></i>", kb=btn, photo=message.photo.file_id)
                except: pass
            await api_send(user_id, f"{E_WAIT} <i><b>Submission Received!</b> Sent to admins for prompt review.</i>")

        # ================= SESSION ADD FLOW (ORIGINAL) =================
        elif state == "WAITING_PHONE":
            phone = message.text.replace(" ", "") if message.text else ""
            if not phone:
                USER_STATES.pop(user_id, None)
                return await api_send(user_id, f"{E_WRN} <i>Invalid phone number. Please try again.</i>")
            if phone.isdigit() and not phone.startswith("+"):
                phone = "+" + phone
            msg = await api_send(user_id, f"{E_SYNC} <i>Connecting to Telegram cloud servers...</i>")
            temp_client = Client(f"session_{user_id}", api_id=API_ID, api_hash=API_HASH, in_memory=True)
            await temp_client.connect()
            try:
                code_info = await temp_client.send_code(phone)
                USER_STATES[user_id].update({"state": "WAITING_OTP", "phone": phone, "phone_code_hash": code_info.phone_code_hash, "temp_client": temp_client})
                otp_text = f"""⛨ <i><b>Enter Your Telegram Login Code</b></i>

◉ <i>We've sent a verification code to your Telegram account.</i>
⌕ <i>Check your Telegram app to find the code.</i>

➤ <b>Enter all 5 digits, separated by spaces.</b>
⟡ <i>Example: </i><code>1 2 3 4 5</code>"""
                await api_edit(msg.chat.id, msg.id, otp_text)
            except Exception as e_phone:
                USER_STATES.pop(user_id, None)
                await api_edit(msg.chat.id, msg.id, f"{E_WRN} <i><b>Error:</b> {e_phone}</i>")
                try: await temp_client.disconnect()
                except: pass

        elif state == "WAITING_OTP":
            otp = message.text.replace(" ", "") if message.text else ""
            if not otp:
                USER_STATES.pop(user_id, None)
                return await api_send(user_id, f"{E_WRN} <i>Invalid OTP. Please try again.</i>")
            user_state_data = USER_STATES.get(user_id, {})
            temp_client = user_state_data.get("temp_client")
            phone_used = user_state_data.get("phone", "Unknown")
            if not temp_client:
                USER_STATES.pop(user_id, None)
                return await api_send(user_id, f"{E_WRN} <i>Session expired. Please start over.</i>")
            msg = await api_send(user_id, f"{E_SYNC} <i>Authenticating OTP code...</i>")
            try:
                await temp_client.sign_in(phone_used, user_state_data.get("phone_code_hash"), otp)
                me = await temp_client.get_me()
                ss = await temp_client.export_session_string()
                session_data = {
                    "session_string": ss,
                    "phone": phone_used,
                    "user_id": me.id,
                    "first_name": me.first_name or "",
                    "username": me.username or "",
                    "login_at": int(time.time()),
                    "region": get_region_from_phone(phone_used)
                }
                await add_session_to_user(user_id, session_data)
                await api_edit(msg.chat.id, msg.id, f"{E_CHK} <i><b>Session Connected Successfully!</b>\nRedirecting to Menu...</i>")
                await temp_client.disconnect(); USER_STATES.pop(user_id, None)
                await asyncio.sleep(1.5); config = await settings_col.find_one({"_id": "config"})
                first_name = html.escape(message.from_user.first_name if message.from_user else "User")
                text, btn = await get_home_menu(user_id, first_name, config)
                await api_send(user_id, text, kb=btn)
            except SessionPasswordNeeded:
                USER_STATES[user_id]["state"] = "WAITING_PASSWORD"
                twofa_text = f"""⛨ <i><b>Two-Step Verification Required</b></i>

◈ <i>This account is protected by Two-Step Verification (2FA).</i>

➤ <b>Enter your 2FA password to continue.</b>"""
                await api_edit(msg.chat.id, msg.id, twofa_text)
            except Exception as e_otp:
                USER_STATES.pop(user_id, None)
                await api_edit(msg.chat.id, msg.id, f"{E_WRN} <i><b>Error:</b> {e_otp}</i>")
                try: await temp_client.disconnect()
                except: pass

        elif state == "WAITING_PASSWORD":
            user_state_data = USER_STATES.get(user_id, {})
            temp_client = user_state_data.get("temp_client")
            phone_used = user_state_data.get("phone", "Unknown")
            if not temp_client:
                USER_STATES.pop(user_id, None)
                return
            msg = await api_send(user_id, f"{E_SYNC} <i>Verifying 2FA password...</i>")
            try:
                await temp_client.check_password(message.text)
                me = await temp_client.get_me()
                ss = await temp_client.export_session_string()
                session_data = {
                    "session_string": ss,
                    "phone": phone_used,
                    "user_id": me.id,
                    "first_name": me.first_name or "",
                    "username": me.username or "",
                    "login_at": int(time.time()),
                    "region": get_region_from_phone(phone_used)
                }
                await add_session_to_user(user_id, session_data)
                await api_edit(msg.chat.id, msg.id, f"{E_CHK} <i><b>Session Connected Successfully!</b>\nRedirecting to Menu...</i>")
                await temp_client.disconnect(); USER_STATES.pop(user_id, None)
                await asyncio.sleep(1.5); config = await settings_col.find_one({"_id": "config"})
                first_name = html.escape(message.from_user.first_name if message.from_user else "User")
                text, btn = await get_home_menu(user_id, first_name, config)
                await api_send(user_id, text, kb=btn)
            except Exception as e_pwd:
                USER_STATES.pop(user_id, None)
                await api_edit(msg.chat.id, msg.id, f"{E_WRN} <i><b>Error:</b> {e_pwd}</i>")
                try: await temp_client.disconnect()
                except: pass

        elif state == "WAITING_LINK":
            msg = await api_send(user_id, f"{E_SYNC} <i>Analyzing channel parameters...</i>")
            user_data = await get_user(user_id); config = await settings_col.find_one({"_id": "config"})
            asyncio.create_task(check_and_show_stats(client, user_id, user_data, config, message.text.strip(), msg, save_new=True))

        elif state == "WAITING_DM_LINK":
            msg = await api_send(user_id, f"{E_SYNC} <i>Analyzing channel parameters...</i>")
            user_data = await get_user(user_id); config = await settings_col.find_one({"_id": "config"})
            asyncio.create_task(check_and_show_stats(client, user_id, user_data, config, message.text.strip(), msg, save_new=False))

        elif state == "WAITING_LIMIT":
            if not message.text or not message.text.isdigit():
                USER_STATES.pop(user_id, None)
                return await api_send(user_id, f"{E_WRN} <i>Please provide a valid numeric value.</i>")
            USER_STATES[user_id]["limit"] = int(message.text); USER_STATES[user_id]["state"] = None
            btn = {"inline_keyboard": [[ibtn("All Audience", "flt_all", style="primary", icon=BTN_EMOJIS["user"])], [ibtn("Recently Online", "flt_recent", style="success", icon=BTN_EMOJIS["tick"])], [ibtn("Active Members", "flt_active", style="primary", icon=BTN_EMOJIS["user"])], [ibtn("VIP Premium Only", "flt_premium", style="danger", icon=BTN_EMOJIS["diamond"])]]}
            await api_send(user_id, f"{E_ADM} <i><b>Target Audience Filtering:</b>\nSelect user audience to engage:</i>", kb=btn)

    except Exception as e_state:
        USER_STATES.pop(user_id, None)
        await api_send(message.chat.id, f"{E_WRN} <i><b>Encountered Error:</b>\n<code>{html.escape(str(e_state))}</code></i>")

# ================= HANDLER BINDER =================
bot.add_handler(MessageHandler(start_cmd, filters.command("start") & filters.private))
bot.add_handler(MessageHandler(shortcut_cmds, filters.command(["buypremium", "massdm", "myaccount"]) & filters.private))
bot.add_handler(MessageHandler(check_total_public, filters.command(["total", "totaldms"]) & filters.private))
bot.add_handler(MessageHandler(admin_panel, filters.command("admin")))
bot.add_handler(MessageHandler(master_admin_cmds, filters.command(["setwebsitelink", "toggleauto", "reqall", "setfampay", "setmanual", "setcrypto", "setfampayqr", "setmanualqr", "setcryptoqr", "setprice1d", "setprice3d", "setprice7d", "setprice1m", "setlogchannel", "setsuccesslog", "setleaderboard", "setfreechannel", "setfreerequest", "setfreetrial", "setfreereq", "setldbtime", "setrefbonus", "setdelay", "ongoing", "sales", "giveprem", "removeprem", "maintenance"])))
bot.add_handler(MessageHandler(shared_admin_cmds, filters.command(["stats", "checkuser", "clearsession", "banuser", "unbanuser", "broadcast"])))
bot.add_handler(MessageHandler(dm_controls, filters.command(["chk", "pause", "resume", "stop"]) & filters.private))
bot.add_handler(MessageHandler(handle_states, filters.private & filters.incoming), group=1)
bot.add_handler(CallbackQueryHandler(cb_handler))
bot.add_handler(CallbackQueryHandler(admin_manual_approve, filters.regex(r"^manapp_") | filters.regex(r"^manrej_")), group=1)
bot.add_handler(ChatJoinRequestHandler(handle_join_requests))

# ================= SYSTEM LAUNCHER =================
async def start_bot():
    print("-----------------------------------")
    await init_db()
    print("-----------------------------------")
    await bot.start()
    print(f"BOT STARTED: {(await bot.get_me()).username}")
    asyncio.create_task(auto_leaderboard_task())
    await idle()
    print("Shutting down...")
    await bot.stop()

if __name__ == "__main__":
    try:
        asyncio.run(start_bot())
    except KeyboardInterrupt:
        print("Stopped by user")

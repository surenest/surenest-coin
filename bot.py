"""
SureNest Private Limited - NEST Loyalty Telegram Bot
======================================================
- /start  : welcome message with an "Earn NEST" button (opens the web app)
- /earn   : Earn button again
- /enquiry: asks for name + mobile number; the reply is saved as an enquiry
- /help   : list of commands
- Any message containing a name and a 10-digit mobile number is also
  saved as an enquiry, e.g.  "Rahul Sharma, 9876543210"

The bot token is read from the TELEGRAM_BOT_TOKEN environment variable.
NEVER hard-code the token in this file. In GitHub Actions it comes from
the repository secret named TELEGRAM_BOT_TOKEN (see README.md).

Run modes:
    python bot.py          # process new messages once, then exit
                           # (used by the GitHub Actions cron workflow)
    python bot.py --poll   # keep running and reply continuously
                           # (for a local machine / VPS)

State (last processed update id) is kept in state.json so messages are
never answered twice. Enquiries are appended to enquiries.json.
Only the Python standard library is used - no pip install needed.
"""

import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
APP_URL = os.environ.get("APP_URL", "https://surenest.github.io/surenest-coin/")
BASE_DIR = Path(__file__).resolve().parent
STATE_FILE = BASE_DIR / "state.json"
ENQUIRIES_FILE = BASE_DIR / "enquiries.json"
PHONE_RE = re.compile(r"(?:\+?91[\s-]?)?([6-9]\d{9})\b")

WELCOME = (
    "🙏 Welcome to SureNest Private Limited!\n\n"
    "🪙 This is the official NEST Loyalty Program bot. "
    "Property lene par aapko NEST loyalty coins milte hain — "
    "for example, ₹1,00,000 property value = 100 NEST.\n\n"
    "Neeche diye gaye Earn button par tap karke app kholein, "
    "coin tap karein aur tasks complete karke NEST earn karein.\n\n"
    "🏠 Property enquiry ke liye /enquiry bhejein.\n\n"
    "Note: NEST is a loyalty benefit only. There is no guarantee "
    "of profit, price or returns."
)

HELP = (
    "Available commands:\n"
    "/start - Welcome message + Earn button\n"
    "/earn - Open the Earn NEST app\n"
    "/enquiry - Property enquiry (name + mobile number)\n"
    "/help - Show this help"
)


def earn_keyboard():
    return {
        "inline_keyboard": [
            [{"text": "🪙 Earn NEST", "url": APP_URL + "#earn"}],
            [
                {"text": "🎯 Tasks", "url": APP_URL + "#tasks"},
                {"text": "🏆 Leaderboard", "url": APP_URL + "#ranks"},
            ],
        ]
    }


def api(method, payload=None):
    url = f"https://api.telegram.org/bot{TOKEN}/{method}"
    data = json.dumps(payload or {}).encode("utf-8")
    request = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def send(chat_id, text, keyboard=None):
    payload = {"chat_id": chat_id, "text": text}
    if keyboard:
        payload["reply_markup"] = keyboard
    try:
        api("sendMessage", payload)
    except Exception as error:  # keep processing other messages
        print(f"sendMessage failed for chat {chat_id}: {error}")


def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def save_enquiry(name, phone, chat, sender):
    enquiries = load_json(ENQUIRIES_FILE, [])
    enquiries.append(
        {
            "name": name,
            "phone": phone,
            "chat_id": chat.get("id"),
            "telegram_username": sender.get("username", ""),
            "received_at_utc": datetime.now(timezone.utc).isoformat(),
        }
    )
    save_json(ENQUIRIES_FILE, enquiries)
    print(f"Enquiry saved: {name} / {phone}")


def extract_name(text, phone_match):
    name = (text[: phone_match.start()] + text[phone_match.end():]).strip(" ,:-|")
    name = re.sub(r"\s+", " ", name)
    return name[:80]


def handle_message(message):
    chat = message.get("chat", {})
    sender = message.get("from", {})
    chat_id = chat.get("id")
    text = (message.get("text") or "").strip()
    if not chat_id or not text:
        return

    command = text.split()[0].lower().split("@")[0]

    if command == "/start":
        send(chat_id, WELCOME, earn_keyboard())
    elif command == "/earn":
        send(chat_id, "🪙 Earn NEST — tap the button below to open the app:", earn_keyboard())
    elif command == "/help":
        send(chat_id, HELP, earn_keyboard())
    elif command == "/enquiry":
        send(
            chat_id,
            "🏠 Property Enquiry\n\n"
            "Kripya apna naam aur 10-digit mobile number ek hi message mein bhejein.\n"
            "Example: Rahul Sharma, 9876543210\n\n"
            "Hamari advisory team jald hi aapse sampark karegi.",
        )
    else:
        phone_match = PHONE_RE.search(text.replace(" ", " "))
        if phone_match:
            phone = phone_match.group(1)
            name = extract_name(text, phone_match)
            if not name:
                name = " ".join(
                    filter(None, [sender.get("first_name"), sender.get("last_name")])
                ) or "Telegram User"
            save_enquiry(name, phone, chat, sender)
            send(
                chat_id,
                f"✅ Dhanyavaad, {name}! Aapki enquiry save ho gayi hai.\n"
                f"📱 Mobile: {phone}\n"
                "SureNest ki team jald hi aapse sampark karegi.\n\n"
                "Tab tak Earn button se NEST earn karein 👇",
                earn_keyboard(),
            )
        else:
            send(
                chat_id,
                "Samajh nahi aaya 🙏\n"
                "Earn karne ke liye /start bhejein, ya property enquiry ke liye "
                "apna naam aur mobile number bhejein.\n"
                "Example: Rahul Sharma, 9876543210",
                earn_keyboard(),
            )


def process_once():
    state = load_json(STATE_FILE, {"offset": 0})
    offset = int(state.get("offset", 0))
    result = api("getUpdates", {"offset": offset, "timeout": 0, "limit": 100})
    updates = result.get("result", [])
    for update in updates:
        offset = max(offset, int(update["update_id"]) + 1)
        message = update.get("message") or update.get("edited_message")
        if message:
            handle_message(message)
    state["offset"] = offset
    save_json(STATE_FILE, state)
    print(f"Processed {len(updates)} update(s). Next offset: {offset}")
    return len(updates)


def main():
    if not TOKEN:
        print(
            "TELEGRAM_BOT_TOKEN is not set. "
            "Add it as a GitHub Actions secret (see README.md). Skipping."
        )
        return 0
    if "--poll" in sys.argv:
        print("Bot running in polling mode. Press Ctrl+C to stop.")
        while True:
            try:
                process_once()
            except Exception as error:
                print(f"Error: {error}")
            time.sleep(3)
    else:
        process_once()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

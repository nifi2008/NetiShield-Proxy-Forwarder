import asyncio
import logging
import os
import re
import requests
from pathlib import Path

from telethon import TelegramClient
from telethon.sessions import StringSession

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s | %(levelname)s | %(message)s",
)
log = logging.getLogger("netishield-forwarder")

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION_STRING = os.environ["SESSION_STRING"]
SOURCE_CHANNEL = os.environ.get("SOURCE_CHANNEL", "@ProxyMTProto")
DEST_CHANNEL = os.environ.get("DEST_CHANNEL", "@netishieldproxy")
BOT_TOKEN = os.environ["BOT_TOKEN"]
BOT_API = f"https://api.telegram.org/bot{BOT_TOKEN}"
STATE_FILE = Path("data/last_message_id.txt")

SOURCE_TAG = SOURCE_CHANNEL.lstrip("@")
DEST_TAG = DEST_CHANNEL.lstrip("@")
TAG_PATTERN = re.compile(
    rf"(?<![A-Za-z0-9_])@{re.escape(SOURCE_TAG)}(?![A-Za-z0-9_])",
    re.IGNORECASE,
)
LINK_PATTERN = re.compile(
    rf"(?i)(https?://)?t\.me/{re.escape(SOURCE_TAG)}(?=$|[/?#\s])"
)

client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)


def send_with_bot(text: str, buttons: list[list[dict]]) -> dict:
    keyboard = buttons + [[{
        "text": "خرید اشتراک ویژه",
        "url": "https://t.me/netishieldconnectixbot",
        "style": "success",
    }]]
    response = requests.post(
        f"{BOT_API}/sendMessage",
        json={
            "chat_id": DEST_CHANNEL,
            "text": text,
            "disable_web_page_preview": False,
            "reply_markup": {"inline_keyboard": keyboard},
        },
        timeout=30,
    )
    response.raise_for_status()
    result = response.json()
    if not result.get("ok"):
        raise RuntimeError(f"Telegram Bot API error: {result}")
    return result


def replace_source_tag(text: str) -> str:
    text = TAG_PATTERN.sub(f"@{DEST_TAG}", text)
    return LINK_PATTERN.sub(f"https://t.me/{DEST_TAG}", text)


def read_last_id() -> int:
    try:
        return int(STATE_FILE.read_text(encoding="utf-8").strip())
    except (FileNotFoundError, ValueError):
        return 0


def save_last_id(message_id: int) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(f"{message_id}\n", encoding="utf-8")


async def main() -> None:
    await client.connect()
    if not await client.is_user_authorized():
        raise RuntimeError(
            "SESSION_STRING is not authorized. Generate a new session string and update GitHub Secrets."
        )

    source = await client.get_entity(SOURCE_CHANNEL)
    last_id = read_last_id()

    # On the first run, establish a baseline instead of reposting the channel's history.
    if last_id == 0:
        latest = await client.get_messages(source, limit=1)
        baseline = latest[0].id if latest else 0
        save_last_id(baseline)
        log.info("Initialized message cursor at %s; new posts will be forwarded on later runs.", baseline)
        return

    test_limit = 20 if os.getenv("TEST_LAST_20", "false").lower() == "true" else (
        10 if os.getenv("TEST_LAST_10", "false").lower() == "true" else 0
    )
    if test_limit:
        messages = list(reversed(await client.get_messages(source, limit=test_limit)))
        log.info("TEST MODE: forwarding the latest %s source posts.", len(messages))
    else:
        messages = await client.get_messages(source, min_id=last_id, reverse=True, limit=100)

    try:
        if not messages:
            log.info("No new source posts.")
            return

        for msg in messages:
            if not msg.message:
                log.info("Skipping unsupported media-only post %s", msg.id)
                save_last_id(msg.id)
                continue

            updated_text = replace_source_tag(msg.message)
            original_buttons = []
            for row in (msg.buttons or []):
                url_row = []
                for button in row:
                    url = getattr(button, "url", None)
                    if url:
                        url_row.append({
                            "text": button.text,
                            "url": url,
                            "style": "primary",
                        })
                if url_row:
                    original_buttons.append(url_row)
            try:
                await asyncio.to_thread(send_with_bot, updated_text, original_buttons)
                save_last_id(msg.id)
                log.info("Forwarded source message %s.", msg.id)
            except Exception:
                log.exception("Could not forward source message %s; cursor was not advanced.", msg.id)
                raise
    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())

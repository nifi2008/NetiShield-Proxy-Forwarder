import asyncio
import logging
import os
import re
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from telethon.tl.types import MessageEntityTextUrl, MessageEntityUrl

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

# Replace only the source channel identity, leaving the rest of each post intact.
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


def replace_source_tag(text: str) -> str:
    text = TAG_PATTERN.sub(f"@{DEST_TAG}", text)
    return LINK_PATTERN.sub(f"https://t.me/{DEST_TAG}", text)


def copy_entities_with_replaced_text(message, new_text):
    # Telethon entity offsets are UTF-16 based. Reusing entities after a text
    # length change can corrupt formatting, so let Telegram parse the text.
    # This keeps the visible message content and avoids invalid offsets.
    return None


@client.on(events.NewMessage(chats=SOURCE_CHANNEL))
async def on_new_message(event):
    msg = event.message
    if not msg or not msg.message:
        log.info("Skipped non-text post %s", getattr(msg, "id", "?"))
        return

    new_text = replace_source_tag(msg.message)
    buttons = msg.buttons  # Preserve URL buttons such as the original Connect button.

    try:
        await client.send_message(
            DEST_CHANNEL,
            new_text,
            buttons=buttons,
            link_preview=bool(msg.web_preview),
            parse_mode=None,
        )
        log.info("Published source message %s to %s", msg.id, DEST_CHANNEL)
    except Exception:
        log.exception("Failed to publish source message %s", msg.id)


async def main():
    await client.start()
    me = await client.get_me()
    source = await client.get_entity(SOURCE_CHANNEL)
    dest = await client.get_entity(DEST_CHANNEL)
    log.info("Signed in as %s", getattr(me, "username", None) or me.id)
    log.info("Watching %s; publishing to %s", getattr(source, "title", SOURCE_CHANNEL),
             getattr(dest, "title", DEST_CHANNEL))
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())

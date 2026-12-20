# NetiShield Proxy Forwarder

A small Telethon listener that watches new posts in a Telegram source channel, replaces the source channel tag with the destination channel tag, and republishes the text and URL buttons.

Configured defaults:
- Source: [@ProxyMTProto](https://t.me/ProxyMTProto)
- Destination: [@netishieldproxy](https://t.me/netishieldproxy)

## Important access requirements

This project uses a Telegram MTProto **user session**, because Telegram bots do not receive posts from a channel unless they are added as administrators there. The Telegram account used to create the session must be able to read the public source channel and must be an administrator with permission to post in the destination channel.

The code does not bypass private-channel access restrictions. Use it only with channels you are authorized to read and repost.

## Setup

1. Create Telegram API credentials at https://my.telegram.org.
2. On a trusted computer, install dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Generate a session string locally:

   ```bash
   python session_generator.py
   ```

   Sign in with the Telegram account that can publish in the destination channel. Keep the printed session string secret. Anyone holding it may be able to access that Telegram account.

4. Copy `.env.example` to `.env` and fill in `API_ID`, `API_HASH`, and `SESSION_STRING`. Keep `.env` out of Git.

5. Run:

   ```bash
   set -a
   . ./.env
   set +a
   python main.py
   ```

## Behavior and limitations

- Only new text posts are handled.
- The source tag `@ProxyMTProto` is changed to `@netishieldproxy`; the rest of the text is retained.
- Existing URL buttons are passed through, including a Connect button when present.
- Media-only posts and albums are skipped in this initial version.
- The process must stay running on a VPS or other always-on host. GitHub stores the source code; it is not a 24/7 hosting service.
- Telegram may reject posting if the signed-in account lacks the necessary destination permissions.

## Security

Never commit `SESSION_STRING`, `API_HASH`, bot tokens, or a real `.env` file. If a session string is exposed, revoke the session from Telegram's active sessions immediately.

# NetiShield Proxy Forwarder

GitHub Actions-based scheduled forwarder for new MTProto proxy posts.

- Source: [@ProxyMTProto](https://t.me/ProxyMTProto)
- Destination: [@netishieldproxy](https://t.me/netishieldproxy)
- Runs every 5 minutes, and can also be started manually from the Actions tab.
- Replaces only the source channel tag/link and keeps the message text and URL buttons.

## One-time setup

### 1. Telegram API credentials

Create API credentials at https://my.telegram.org.

Generate a Telethon StringSession locally using:

```bash
pip install -r requirements.txt
python session_generator.py
```

Use a Telegram account that can read the public source channel and is an administrator with permission to post in the destination channel. The session string is highly sensitive: it grants access to the Telegram account.

### 2. Add GitHub Actions secrets

Open the repository:

**Settings → Secrets and variables → Actions → New repository secret**

Add these three secrets (names must match exactly):

| Secret name | Value |
|---|---|
| `API_ID` | Telegram API ID |
| `API_HASH` | Telegram API Hash |
| `SESSION_STRING` | StringSession printed by session_generator.py |

Do not put these values in source files or commit them to Git.

### 3. Start the workflow

Open **Actions → NetiShield Proxy Forwarder → Run workflow**.

The first run initializes a cursor at the latest message in the source channel and does not repost old history. New posts are forwarded on later runs. After that, GitHub Actions runs the job approximately every five minutes.

## Notes and limitations

- GitHub Actions is not a continuously running server. Scheduled jobs can be delayed, and GitHub may disable scheduled workflows in inactive public repositories.
- This workflow handles text posts and passes through existing URL buttons (including a Connect button). Media-only posts and albums are skipped.
- The workflow saves the last processed source message ID in `data/last_message_id.txt` and commits cursor updates automatically.
- The signed-in Telegram account must have permission to publish in the destination channel.
- Use this only for content you are authorized to republish. It does not bypass Telegram access restrictions.

## Troubleshooting

If a workflow fails, open **Actions**, select the failed run, and inspect the **Forward new proxy posts** log. Common causes are missing or incorrect secrets, an expired/revoked Telegram session, or missing destination-channel posting permissions.

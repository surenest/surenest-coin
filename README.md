# SureNest Coin (NEST) Loyalty

**SureNest Private Limited — Property Advisory**

🌐 **Live app:** https://surenest.github.io/surenest-coin/

NEST is the client loyalty programme of SureNest Private Limited. Clients earn NEST loyalty units on property purchases (illustrative rate: ₹1,00,000 property value = 100 NEST) and through member tasks in the app. NEST is a loyalty benefit only, redeemable on eligible SureNest services or discounts. There is **no guarantee of profit, price, value or returns**. Any future token launch is subject to legal compliance.

## 🤖 Telegram Bot

`bot.py` is a Telegram bot that replies to users:

| Command / message | Bot reply |
| --- | --- |
| `/start` | Welcome message with **🪙 Earn NEST** button (plus Tasks and Leaderboard buttons) |
| `/earn` | Earn button again |
| `/enquiry` | Asks for name + mobile number |
| `Rahul Sharma, 9876543210` | Saves the enquiry and confirms |
| `/help` | List of commands |

A GitHub Actions workflow (`.github/workflows/telegram-bot.yml`) runs the bot **every 5 minutes**. Each run processes new messages once and exits. Note: replies can therefore take up to ~5 minutes, and GitHub may delay scheduled runs at busy times.

### Setup (one time)

1. **Create the bot on Telegram**
   - Open Telegram and message **@BotFather**.
   - Send `/newbot`, choose a display name (e.g. `SureNest NEST`) and a username ending in `bot` (e.g. `SureNestNestBot`).
   - BotFather will give you a **bot token**. Keep it private — anyone with the token can control the bot.

2. **Add the token as a GitHub secret (never in code)**
   - In this repository go to **Settings → Secrets and variables → Actions**.
   - Click **New repository secret**.
   - Name: `TELEGRAM_BOT_TOKEN`
   - Value: paste the token from BotFather, then click **Add secret**.
   - The code reads it only from the environment: `os.environ["TELEGRAM_BOT_TOKEN"]`. Do **not** write the token in `bot.py`, the workflow file, or anywhere in the repo.

3. **Enable Actions** (if prompted)
   - Open the **Actions** tab and enable workflows for this repository.

4. **Test it**
   - Message your bot on Telegram and send `/start`.
   - In GitHub, open **Actions → Telegram Bot → Run workflow** to run it immediately instead of waiting for the 5-minute schedule.
   - You should receive the welcome message with the Earn button.
   - Send `/enquiry`, then send your name and number, e.g. `Rahul Sharma, 9876543210`, and run the workflow again — the bot confirms that the enquiry is saved.

### Where enquiries are saved

- Enquiries (name, mobile number, Telegram username, time) are written to `enquiries.json` during the workflow run.
- Because this repository is **public**, enquiries are **not committed** to the repo (that would expose clients' mobile numbers). Instead, each run uploads them as a workflow **artifact**: open **Actions → Telegram Bot → (the run) → Artifacts** and download `enquiries-<run number>` (kept for 30 days).
- Only `state.json` (the last processed Telegram update id — no personal data) is committed back, so messages are never answered twice.

### Running locally (optional, instant replies)

For continuous, instant replies on your own computer or a VPS:

```bash
export TELEGRAM_BOT_TOKEN="your-token-from-botfather"
python bot.py --poll
```

Only the Python standard library is used — no `pip install` needed. Do not run `--poll` at the same time as the GitHub Actions workflow, or messages may be processed twice.

### Troubleshooting

- **Bot does not reply:** check the secret name is exactly `TELEGRAM_BOT_TOKEN`, Actions are enabled, and look at the latest run under the **Actions** tab for errors. If the secret is missing, the run logs `TELEGRAM_BOT_TOKEN is not set` and skips safely.
- **Replies are slow:** expected with the 5-minute schedule. Use `--poll` on a server for instant replies.
- **Token leaked:** message @BotFather, send `/revoke`, and update the GitHub secret with the new token.

## 📁 Files

| File | Purpose |
| --- | --- |
| `index.html` | NEST Loyalty web app (GitHub Pages) |
| `bot.py` | Telegram bot |
| `.github/workflows/telegram-bot.yml` | Runs the bot every 5 minutes |
| `state.json` | Bot state (created automatically) |

---
© SureNest Private Limited. All rights reserved.

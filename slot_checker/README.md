# Appointment slot checker (German consulate, Rome)

Runs on GitHub Actions every 2 hours, so your PC can be off.
When the CAPTCHA appears, the image is sent to your Telegram; reply with the text and the check continues.
If slots are found, you get a Telegram message with the links.

## Setup
1. In Telegram, message @BotFather, send `/newbot`, and copy the token.
2. Send any message to your new bot, then open
   `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `message.chat.id`.
3. In GitHub: repo → Settings → Secrets and variables → Actions → add
   `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
4. Actions tab → "Check appointment slots" → Run workflow, to test it.

Change the schedule in `.github/workflows/check-slots.yml`. Keep it gentle: frequent checks can get you blocked.

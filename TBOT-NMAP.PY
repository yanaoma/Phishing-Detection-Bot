import asyncio
import subprocess
import re
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    ConversationHandler,
    filters,
)

TOKEN = "your-telegram-bot-token"  # ⚠️ Telegram bot token here
ALLOWED_USER_ID = your-telegram-id

SCAN_IP, PING_URL = range(2)


# -------------------------
# تنظيف URL
# -------------------------
def clean_url(url: str) -> str:
    url = re.sub(r"https?://", "", url)
    url = url.replace("www.", "")
    return url.strip().split("/")[0]


# -------------------------
# start
# -------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ALLOWED_USER_ID:
        await update.message.reply_text("❌ Not authorized.")
        return ConversationHandler.END

    keyboard = [["Scan IP"], ["Ping URL"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, one_time_keyboard=True)

    await update.message.reply_text(
        "Welcome! Choose an option:",
        reply_markup=reply_markup
    )
    return ConversationHandler.END


# -------------------------
# Scan IP (🔥 باستخدام subprocess)
# -------------------------
async def scan_ip_option(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Send the IP address you want to scan:")
    return SCAN_IP


async def scan_ip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ip = update.message.text.strip()
    msg = await update.message.reply_text(f"⏳ Scanning {ip} ...")

    try:
        # تشغيل nmap مباشرة مثل Kali
        process = await asyncio.to_thread(
            subprocess.run,
            ["nmap", "-F", "-T4", "-Pn", ip],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )

        output = process.stdout.decode()

        if "0 hosts up" in output or "Host seems down" in output:
            text = f"❌ Host seems down or blocked"
        else:
            text = f"✅ Scan result for {ip}:\n<pre>{output}</pre>"

    except Exception as e:
        text = f"❌ Error scanning {ip}:\n{e}"

    await msg.edit_text(text, parse_mode="HTML")
    return ConversationHandler.END


# -------------------------
# Ping
# -------------------------
async def ping_option(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Send the domain or IP:")
    return PING_URL


async def ping(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    await update.message.reply_text(f"⏳ Pinging {url} ...")

    try:
        clean = clean_url(url)

        result = await asyncio.to_thread(
            subprocess.run,
            ["ping", "-c", "4", clean],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )

        if result.returncode == 0:
            text = f"✅ Ping success:\n<code>{result.stdout.decode()}</code>"
        else:
            text = f"❌ Ping failed:\n<code>{result.stderr.decode()}</code>"

    except Exception as e:
        text = f"❌ Error:\n{e}"

    await update.message.reply_text(text, parse_mode="HTML")
    return ConversationHandler.END


# -------------------------
# تشغيل البوت
# -------------------------
app = Application.builder().token(TOKEN).build()

conv_handler = ConversationHandler(
    entry_points=[
        MessageHandler(filters.Regex("^Scan IP$"), scan_ip_option),
        MessageHandler(filters.Regex("^Ping URL$"), ping_option),
    ],
    states={
        SCAN_IP: [MessageHandler(filters.TEXT & ~filters.COMMAND, scan_ip)],
        PING_URL: [MessageHandler(filters.TEXT & ~filters.COMMAND, ping)],
    },
    fallbacks=[CommandHandler("start", start)],
)

app.add_handler(CommandHandler("start", start))
app.add_handler(conv_handler)

print("🚀 Bot is running...")
app.run_polling()

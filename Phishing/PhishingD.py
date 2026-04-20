import requests
import hashlib
import datetime
import time
from telegram import Update
from telegram.ext import (
    ApplicationBuilder, MessageHandler,
    CommandHandler, filters, ContextTypes
)

VT_API_KEY = "API Virus Total"
BOT_TOKEN = "Bot-tocken

MITRE_TECHNIQUES = {
    "clean": [],
    "suspicious": [
        {"id": "T1566.002", "name": "Phishing: Spearphishing Link", "tactic": "Initial Access"},
    ],
    "malicious": [
        {"id": "T1566.002", "name": "Phishing: Spearphishing Link",  "tactic": "Initial Access"},
        {"id": "T1204.001", "name": "User Execution: Malicious Link", "tactic": "Execution"},
        {"id": "T1189",     "name": "Drive-by Compromise",            "tactic": "Initial Access"},
    ]
}

def format_mitre(techniques):
    if not techniques:
        return "لا يوجد"
    return "\n".join(
        f"  • [{t['id']}] {t['name']} — Tactic: {t['tactic']}"
        for t in techniques
    )

def get_threat_level(positives):
    if positives == 0:
        return "clean", "✅ آمن", "🟢"
    elif positives < 5:
        return "suspicious", "⚠️ مشبوه", "🟡"
    else:
        return "malicious", "🚨 خبيث", "🔴"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🛡️ *بوت كشف الروابط الخبيثة*\n\n"
        "أرسل أي رابط وسأفحصه باستخدام:\n"
        "• VirusTotal API\n"
        "• MITRE ATT\\&CK Framework\n\n"
        "مثال: https://example.com",
        parse_mode="Markdown"
    )

async def check_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()

    if not text.startswith("http"):
        await update.message.reply_text("⚠️ أرسل رابطاً يبدأ بـ http أو https")
        return

    await update.message.reply_text("🔍 جاري الفحص... انتظر 15 ثانية")

    try:
        # خطوة 1: أرسل الرابط للفحص
        requests.post(
            "https://www.virustotal.com/vtapi/v2/url/scan",
            data={"apikey": VT_API_KEY, "url": text}
        )

        # خطوة 2: انتظر
        time.sleep(15)

        # خطوة 3: اجلب التقرير
        response = requests.get(
            "https://www.virustotal.com/vtapi/v2/url/report",
            params={"apikey": VT_API_KEY, "resource": text},
            timeout=10
        )
        result = response.json()

        positives = result.get("positives", 0)
        total     = result.get("total", 0)
        scan_date = result.get("scan_date", "غير متوفر")
        vt_link   = result.get("permalink", "")

        level, status_text, indicator = get_threat_level(positives)
        mitre     = format_mitre(MITRE_TECHNIQUES[level])
        url_hash  = hashlib.md5(text.encode()).hexdigest()[:8].upper()
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # تنبيه خاص لروابط IP Grabbing
        grabify_warning = ""
        grabify_domains = ["grabify", "iplogger", "screenshare.pics", "2no.co"]
        if any(d in text for d in grabify_domains):
            grabify_warning = (
                "\n⚠️ *تحذير:* هذا الرابط مرتبط بأدوات جمع الـ IP\n"
                "MITRE: T1592 - Gather Victim Host Information\n"
            )

        report = (
            f"{indicator} *نتيجة الفحص: {status_text}*\n"
            f"{'─'*30}\n"
            f"🔗 الرابط: `{text[:50]}`\n"
            f"🧪 الكاشفون: `{positives}/{total}`\n"
            f"📅 تاريخ الفحص: `{scan_date}`\n"
            f"🆔 Hash ID: `{url_hash}`\n"
            f"⏰ وقت الطلب: `{timestamp}`\n"
            f"{grabify_warning}\n"
            f"{'─'*30}\n"
            f"🛡️ *MITRE ATT&CK Mapping:*\n{mitre}\n\n"
            f"{'─'*30}\n"
            f"📊 [تقرير VirusTotal الكامل]({vt_link})"
        )

        await update.message.reply_text(report, parse_mode="Markdown")

    except Exception as e:
        await update.message.reply_text(f"❌ خطأ: {str(e)}")

app = ApplicationBuilder().token(BOT_TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, check_url))
app.run_polling()

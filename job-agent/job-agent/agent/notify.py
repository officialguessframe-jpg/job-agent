"""Optional Telegram alert (free). Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID secrets."""
import os, requests

def telegram(text, pdf=None):
    tok, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not (tok and chat):
        return
    requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", data={"chat_id": chat, "text": text[:4000], "disable_web_page_preview": True}, timeout=30)
    if pdf and os.path.exists(pdf):
        requests.post(f"https://api.telegram.org/bot{tok}/sendDocument", data={"chat_id": chat}, files={"document": open(pdf, "rb")}, timeout=60)

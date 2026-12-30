import asyncio
import re
import random
import json
import os
from datetime import datetime, timedelta
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from flask import Flask
import threading

API_ID = int(os.environ.get("API_ID", "30060381"))
API_HASH = os.environ.get("API_HASH", "8736f67a1e37a35a24b181c010f28e3d")
SESSION = os.environ.get("SESSION_STRING", "1ApWapzMBu2tuRso_vcFSPcMXPmezho6zQ3eN0QGR5Q-jdqla0BkM5yeaJczS4oW6QRyWWWtnzF3kvSlz4WsqA_by2iOY_LHkYGWmAm2UtTNGK0jmvBrcZy5B9sPyE-Spk6rYZViVUkZQUQww7MCq-zzplffxYOInvnXKP-AEak7eescZUeS__u_JezDbkgLkn5OF04fA-snItBbRVct5m7JpoMnXvrwjbCCQmOQTOHFl3rO2vChB1Gp_W5SgG9U32cfac6O-vfGiY4gW_SdOVUhUvY6TYWdcIdNcyP9Fb6kfvh2HuRZ4kRM0t3hT49tHD_6VklePlaCeaf-pwmEjDqtWXFG46m0=")
BOT = "@patrickstarsrobot"
CLICK_INTERVAL = 6 * 60

client = TelegramClient(StringSession(SESSION), API_ID, API_HASH)

last_click = None
balance = None
stop = False

app = Flask(name)

@app.route('/')
def health():
    return "OK"

def run_web():
    app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 10000)))

def parse_balance(t):
    global balance
    m = re.search(r'(\d+\.?\d*)\s*⭐', t)
    if m:
        balance = m.group(1)
        try:
            with open("stats.json", "r", encoding="utf-8") as f:
                d = json.load(f)
        except:
            d = {"clicks": 0, "balance": "0", "last_click": "-"}
        d["balance"] = balance
        with open("stats.json", "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)

def solve_math(t):
    m = re.search(r'(\d+\s*[\+\-/]\s\d+)', t)
    if not m:
        return None
    try:
        e = m.group(1)
        return e, eval(e, {"builtins": {}}, {})
    except Exception:
        return None

async def last_msg():
    ms = await client.get_messages(BOT, limit=1)
    return ms[0] if ms else None

async def click():
    global last_click
    ms = await client.get_messages(BOT, limit=10)
    for m in ms:
        if not m.reply_markup:
            continue
        parse_balance(m.text or "")
        for row in m.reply_markup.rows:
            for b in row.buttons:
                txt = b.text.lower()
                if "клик" in txt or "клік" in txt:
                    await m.click(text=b.text)
                    last_click = datetime.now()
                    try:
                        with open("stats.json", "r", encoding="utf-8") as f:
                            d = json.load(f)
                    except:
                        d = {"clicks": 0, "balance": "0", "last_click": "-"}
                    d["clicks"] = d.get("clicks", 0) + 1
                    d["last_click"] = last_click.strftime("%H:%M:%S")
                    with open("stats.json", "w", encoding="utf-8") as f:
                        json.dump(d, f, ensure_ascii=False)
                    await client.send_message("me", f"✅ Клік виконано\n💰 Баланс: {balance or '?'} ⭐")
                    return True
    return False

async def status():
    global balance, last_click
    while True:
        await asyncio.sleep(60)
        m = await last_msg()
        if m:
            parse_balance(m.text or "")
        if last_click:
            r = int((last_click + timedelta(seconds=CLICK_INTERVAL) - datetime.now()).total_seconds())
            if r < 0:
                r = 0
            mm, ss = divmod(r, 60)
            await client.send_message("me", f"⏰ До кліку: {mm:02d}:{ss:02d}\n💰 Баланс: {balance or '?'} ⭐")

async def loop():
    global stop
    while True:
        if stop:
            now = datetime.now()
            mid = (now + timedelta(days=1)).replace(hour=0, minute=0, second=10)
            await client.send_message("me", "🌙 Ліміт. Чекаю 00:00")
            await asyncio.sleep((mid - now).total_seconds())
            stop = False
            continue
        ok = await click()
        if not ok:
            await client.send_message("me", "⚠️ Кнопку не знайдено")
            await asyncio.sleep(180)
            continue
        await asyncio.sleep(CLICK_INTERVAL + random.randint(-15, 15))

@client.on(events.NewMessage(from_users=BOT))
async def on_msg(e):
    global stop
    t = e.message.text or ""
    parse_balance(t)
    if "більше недоступне" in t.lower() or "відновиться після 00:00" in t.lower():
        stop = True
        await client.send_message("me", "🌙 Ліміт на сьогодні")
    math = solve_math(t)
    if math:
        await client.send_message("me", f"🧮 {math[0]} = {math[1]}")
    if "завдання" in t.lower() or "задание" in t.lower():
        await client.send_message("me", f"⚠️ Завдання:\n{t[:300]}")

async def main():
    await client.start()
    print("Userbot запущено")
    asyncio.create_task(status())
    await loop()

if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    client.loop.run_until_complete(main())

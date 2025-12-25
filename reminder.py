from telegram.ext import Updater, CommandHandler
import json
from datetime import datetime
from openpyxl import Workbook, load_workbook
import os

BOT_TOKEN = "8567919558:AAHBlCoT91xQD99-8Oak1n50EjvBs3rqQFs"
CHAT_ID = 1146394300


MOTOR_FILE = "motors.json"
EXCEL_FILE = "logbook.xlsx"

# ================= EXCEL =================
def init_excel():
    if not os.path.exists(EXCEL_FILE):
        wb = Workbook()
        ws = wb.active
        ws.append(["Tanggal", "Motor ID", "Motor", "Bearing", "Keterangan"])
        wb.save(EXCEL_FILE)

def log_excel(motor, ket):
    wb = load_workbook(EXCEL_FILE)
    ws = wb.active
    ws.append([
        datetime.now().strftime("%Y-%m-%d %H:%M"),
        motor["id"],
        motor["motor"],
        motor["bearing"],
        ket
    ])
    wb.save(EXCEL_FILE)

# ================= DATA =================
def load_motors():
    with open(MOTOR_FILE, "r") as f:
        return json.load(f)

def save_motors(data):
    with open(MOTOR_FILE, "w") as f:
        json.dump(data, f, indent=2)

def umur_bulan(tanggal):
    t = datetime.strptime(tanggal, "%Y-%m-%d")
    n = datetime.now()
    return (n.year - t.year) * 12 + (n.month - t.month)

# ================= COMMAND =================
def start(update, context):
    update.message.reply_text(
        "🤖 Bot Maintenance Aktif\n\n"
        "/list → daftar motor\n"
        "/cek → status bearing\n"
        "/ganti ID → catat penggantian bearing\n"
    )

def list_motor(update, context):
    motors = load_motors()
    msg = "📋 DAFTAR MOTOR\n\n"
    for m in motors:
        msg += f"{m['id']} | {m['motor']}\n"
    update.message.reply_text(msg)

def cek(update, context):
    motors = load_motors()
    msg = "⏰ STATUS BEARING\n\n"

    for m in motors:
        umur = umur_bulan(m["last_replacement"])

        if umur >= 10:
            status = "🔴 GANTI BEARING"
        elif umur >= 8:
            status = "🟡 BELI SPAREPART"
        else:
            status = "🟢 AMAN"

        msg += (
            f"{m['id']}\n"
            f"{m['motor']}\n"
            f"Bearing: {m['bearing']}\n"
            f"Umur: {umur} bulan\n"
            f"Status: {status}\n"
            "----------------------\n"
        )

    update.message.reply_text(msg)

def ganti(update, context):
    if not context.args:
        update.message.reply_text("Gunakan: /ganti EXT L3 Z1")
        return

    motor_id = " ".join(context.args)
    motors = load_motors()

    for m in motors:
        if m["id"] == motor_id:
            m["last_replacement"] = datetime.now().strftime("%Y-%m-%d")
            m["notified_8"] = False
            m["notified_10"] = False
            save_motors(motors)
            log_excel(m, "Bearing diganti")
            update.message.reply_text(f"✅ Bearing {motor_id} tercatat diganti")
            return

    update.message.reply_text("❌ Motor tidak ditemukan")

# ================= AUTO REMINDER =================
def auto_reminder(context):
    motors = load_motors()

    for m in motors:
        umur = umur_bulan(m["last_replacement"])

        if umur >= 8 and not m["notified_8"]:
            context.bot.send_message(
                chat_id=CHAT_ID,
                text=(
                    f"🟡 REMINDER BELI BEARING\n"
                    f"{m['id']} - {m['motor']}\n"
                    f"Umur bearing: {umur} bulan"
                )
            )
            m["notified_8"] = True

        if umur >= 10 and not m["notified_10"]:
            context.bot.send_message(
                chat_id=CHAT_ID,
                text=(
                    f"🔴 REMINDER GANTI BEARING\n"
                    f"{m['id']} - {m['motor']}\n"
                    f"Umur bearing: {umur} bulan"
                )
            )
            m["notified_10"] = True

    save_motors(motors)

# ================= MAIN =================
init_excel()

updater = Updater(BOT_TOKEN, use_context=True)
dp = updater.dispatcher

dp.add_handler(CommandHandler("start", start))
dp.add_handler(CommandHandler("list", list_motor))
dp.add_handler(CommandHandler("cek", cek))
dp.add_handler(CommandHandler("ganti", ganti))

updater.job_queue.run_repeating(
    auto_reminder,
    interval=86400,
    first=10
)

print("✅ BOT MAINTENANCE AKTIF")
updater.start_polling()
updater.idle()

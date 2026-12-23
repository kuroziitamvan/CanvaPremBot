import asyncio
import os
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN", "").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
DB_PATH = os.getenv("DB_PATH", "canva_bot.db")
TZ = ZoneInfo("Asia/Jakarta")

if not TOKEN or not OWNER_ID:
    raise SystemExit("Set BOT_TOKEN dan OWNER_ID di file .env terlebih dahulu.")

bot = Bot(TOKEN)
dp = Dispatcher()


def db():
    con = sqlite3.connect(DB_PATH)
    con.execute("CREATE TABLE IF NOT EXISTS groups (chat_id INTEGER PRIMARY KEY, title TEXT NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS invite (id INTEGER PRIMARY KEY CHECK(id=1), url TEXT NOT NULL, duration TEXT NOT NULL, expires_at TEXT NOT NULL)")
    con.execute("CREATE TABLE IF NOT EXISTS started (user_id INTEGER PRIMARY KEY, username TEXT)")
    return con


def is_owner(message: Message) -> bool:
    return bool(message.from_user and message.from_user.id == OWNER_ID)


def parse_expiry(value: str):
    for fmt in ("%d/%m/%Y %H:%M", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=TZ)
        except ValueError:
            pass
    return None


@dp.message(Command("start"))
async def start(message: Message):
    if message.chat.type != "private":
        return
    with db() as con:
        con.execute("INSERT OR REPLACE INTO started(user_id, username) VALUES (?, ?)",
                    (message.from_user.id, message.from_user.username or ""))
    await message.answer("CanvaPremBot aktif.\nGunakan /help untuk melihat perintah.\nUntuk mengambil undangan, gunakan /getlink dari grup yang terdaftar.")


@dp.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer(
        "Perintah pengguna:\n/getlink - minta undangan lewat chat pribadi\n\n"
        "Perintah owner:\n/setlink URL | DURASI | TANGGAL JAM\n"
        "/addgrub - daftarkan grup (jalankan di grup)\n"
        "/delgrub - hapus grup (jalankan di grup)\n/groups - lihat grup terdaftar\n/status - cek undangan aktif"
    )


@dp.message(Command("setlink"))
async def set_link(message: Message):
    if not is_owner(message):
        return await message.answer("Perintah ini khusus owner.")
    raw = message.text.partition(" ")[2].strip()
    parts = [x.strip() for x in raw.split("|", 2)]
    if len(parts) != 3 or not parts[0].startswith("https://www.canva.com/"):
        return await message.answer("Format:\n/setlink https://www.canva.com/brand/join?... | 90d | 20/02/2027 21:51")
    expiry = parse_expiry(parts[2])
    if not expiry:
        return await message.answer("Format tanggal salah. Gunakan DD/MM/YYYY HH:MM.")
    with db() as con:
        con.execute("INSERT OR REPLACE INTO invite(id,url,duration,expires_at) VALUES(1,?,?,?)",
                    (parts[0], parts[1], expiry.isoformat()))
    await message.answer("Link undangan berhasil diperbarui.")


@dp.message(Command("addgrub"))
async def add_group(message: Message):
    if not is_owner(message):
        return await message.answer("Perintah ini khusus owner.")
    if message.chat.type == "private":
        return await message.answer("Jalankan /addgrub di dalam grup yang ingin didaftarkan.")
    with db() as con:
        con.execute("INSERT OR REPLACE INTO groups(chat_id,title) VALUES(?,?)",
                    (message.chat.id, message.chat.title or str(message.chat.id)))
    await message.answer("Grup ini berhasil didaftarkan.")


@dp.message(Command("delgrub"))
async def del_group(message: Message):
    if not is_owner(message):
        return await message.answer("Perintah ini khusus owner.")
    if message.chat.type == "private":
        return await message.answer("Jalankan /delgrub di grup yang ingin dihapus.")
    with db() as con:
        con.execute("DELETE FROM groups WHERE chat_id=?", (message.chat.id,))
    await message.answer("Grup ini dihapus dari daftar.")


@dp.message(Command("groups"))
async def groups(message: Message):
    if not is_owner(message):
        return await message.answer("Perintah ini khusus owner.")
    with db() as con:
        rows = con.execute("SELECT chat_id,title FROM groups ORDER BY title").fetchall()
    await message.answer("\n".join(f"• {title} ({chat_id})" for chat_id, title in rows) if rows else "Belum ada grup terdaftar.")


@dp.message(Command("status"))
async def status(message: Message):
    if not is_owner(message):
        return await message.answer("Perintah ini khusus owner.")
    with db() as con:
        row = con.execute("SELECT duration,expires_at FROM invite WHERE id=1").fetchone()
    if not row:
        return await message.answer("Belum ada undangan. Atur dengan /setlink.")
    expiry = datetime.fromisoformat(row[1])
    state = "Aktif" if datetime.now(TZ) < expiry else "Expired"
    await message.answer(f"Status: {state}\nDurasi: {row[0]}\nExpired: {expiry.strftime('%d/%m/%Y %H:%M')} WIB")


@dp.message(Command("getlink"))
async def get_link(message: Message):
    user = message.from_user
    if not user:
        return
    if message.chat.type == "private":
        return await message.answer("Gunakan /getlink di dalam grup yang terdaftar.")
    with db() as con:
        allowed = con.execute("SELECT 1 FROM groups WHERE chat_id=?", (message.chat.id,)).fetchone()
        started = con.execute("SELECT 1 FROM started WHERE user_id=?", (user.id,)).fetchone()
        invite = con.execute("SELECT url,duration,expires_at FROM invite WHERE id=1").fetchone()
    if not allowed:
        return await message.reply("Grup ini belum terdaftar.")
    if not started:
        return await message.reply("Buka chat pribadi bot lalu tekan /start. Setelah itu ulangi /getlink di grup.")
    if not invite:
        return await message.reply("Owner belum memasang link undangan.")
    url, duration, expiry_raw = invite
    expiry = datetime.fromisoformat(expiry_raw)
    if datetime.now(TZ) >= expiry:
        return await message.reply("Link undangan sudah kedaluwarsa. Hubungi owner.")
    try:
        await bot.send_message(user.id, f"Berikut link undangan Canva yang dibagikan owner.\n\nLink: {url}\nDurasi: {duration}\nExpired: {expiry.strftime('%d/%m/%Y, %H:%M')} WIB")
        await message.reply("Link sudah dikirim ke chat pribadi kamu.")
    except Exception:
        await message.reply("Bot belum bisa mengirim pesan. Pastikan kamu sudah /start bot di chat pribadi.")


async def main():
    db().close()
    print("CanvaPremBot berjalan.")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

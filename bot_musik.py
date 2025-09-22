import os
import asyncio
import yt_dlp
from collections import deque
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

TOKEN = "8468459150:AAEeTRcwORm4Zphqr20b3q4SldmuXIsEouw"

# Queue lagu (antrian)
song_queue = deque()
is_playing = False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🎶 Bot Musik siap!\nGunakan /play <judul/URL> untuk menambahkan lagu ke antrian.\nGunakan /skip untuk melewati lagu.")

async def play(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global is_playing

    if not context.args:
        msg = await update.message.reply_text("❌ Gunakan format:\n`/play judul lagu`", parse_mode="Markdown")
        await asyncio.sleep(3)
        await msg.delete()
        return

    query = " ".join(context.args)

    # Kirim pesan status sementara
    status_msg = await update.message.reply_text(f"🔎 Mencari lagu: *{query}*...", parse_mode="Markdown")
    await asyncio.sleep(3)
    try:
        await status_msg.delete()
    except:
        pass

    song_queue.append((query, update))
    if not is_playing:
        await play_next_song(context)

async def play_next_song(context: ContextTypes.DEFAULT_TYPE):
    global is_playing

    if not song_queue:
        is_playing = False
        return

    is_playing = True
    query, update = song_queue.popleft()

    ydl_opts = {
        "format": "bestaudio/best",
        "noplaylist": True,
        "quiet": True,
        "outtmpl": "lagu.%(ext)s",
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"},
        ],
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch:{query}", download=True)
            if "entries" in info:
                info = info["entries"][0]
            title = info.get("title", "Lagu")
            file_path = ydl.prepare_filename(info).replace(".webm", ".mp3").replace(".m4a", ".mp3")

        sent_msg = await update.message.reply_text(f"🎧 Memutar: *{title}*", parse_mode="Markdown")
        await update.message.reply_audio(audio=open(file_path, "rb"), title=title)
        os.remove(file_path)

        # Hapus pesan "Memutar..." setelah 5 detik biar chat tetap bersih
        await asyncio.sleep(5)
        try:
            await sent_msg.delete()
        except:
            pass

    except Exception as e:
        error_msg = await update.message.reply_text(f"⚠️ Gagal memutar lagu.\n`{e}`", parse_mode="Markdown")
        await asyncio.sleep(5)
        try:
            await error_msg.delete()
        except:
            pass

    await play_next_song(context)

async def skip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global is_playing
    if song_queue:
        msg = await update.message.reply_text("⏭ Melewati lagu...")
        await asyncio.sleep(2)
        await msg.delete()
        await play_next_song(context)
    else:
        msg = await update.message.reply_text("❌ Tidak ada lagu di antrian.")
        await asyncio.sleep(3)
        await msg.delete()

async def queue_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not song_queue:
        msg = await update.message.reply_text("📭 Antrian kosong.")
        await asyncio.sleep(3)
        await msg.delete()
        return

    text = "📜 **Antrian Lagu:**\n"
    for i, (query, _) in enumerate(song_queue, start=1):
        text += f"{i}. {query}\n"

    await update.message.reply_text(text, parse_mode="Markdown")

app = Application.builder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("play", play))
app.add_handler(CommandHandler("skip", skip))
app.add_handler(CommandHandler("queue", queue_list))

print("🚀 Bot musik jalan...")
app.run_polling()

TOKEN = os.getenv("TOKEN")

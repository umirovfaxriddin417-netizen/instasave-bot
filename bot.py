import telebot
from telebot import types
import yt_dlp
import requests
import re
import os
import asyncio
from shazamio import Shazam
import imageio_ffmpeg
import subprocess

TOKEN = "9272239111:AAF_d0vpvgzdkPcRzPp3JgV91Id67mdr5YI"
ADMIN_ID = 6539383141
CREATOR = "@akmlvc_f"

bot = telebot.TeleBot(TOKEN)

# Telegram xabar yozish qatorining chap yonidagi ko'k Menu tugmasini sozlash
try:
    bot.set_my_commands([
        types.BotCommand("start", "🚀 Botni ishga tushirish"),
        types.BotCommand("menu", "🏠 Bosh menyu"),
        types.BotCommand("help", "ℹ️ Qo'llanma va imkoniyatlar"),
    ])
except Exception:
    pass

ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
os.environ["PATH"] += os.pathsep + os.path.dirname(ffmpeg_exe)

user_videos = {}
user_track_info = {}
admin_broadcast_mode = {}
USERS_FILE = "users.txt"

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
}

def main_keyboard(user_id=None):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row("🏠 Bosh menyu", "ℹ️ Qo'llanma")
    if user_id == ADMIN_ID:
        markup.row("👨‍💻 Yaratuvchi", "👑 Admin panel")
    else:
        markup.row("👨‍💻 Yaratuvchi")
    return markup

def save_user(user_id):
    users = get_users()
    if str(user_id) not in users:
        with open(USERS_FILE, "a") as f:
            f.write(f"{user_id}\n")

def get_users():
    if not os.path.exists(USERS_FILE):
        return []
    with open(USERS_FILE, "r") as f:
        return [line.strip() for line in f if line.strip()]

def try_ytdlp(url, file_name, chat_id):
    base_opts = {
        'format': 'best[ext=mp4][filesize<48M]/best[ext=mp4]/best',
        'outtmpl': file_name,
        'quiet': True,
        'no_warnings': True,
        'http_headers': HEADERS,
    }
    if "instagram.com" in url and os.path.exists("cookies.txt"):
        base_opts['cookiefile'] = "cookies.txt"

    try:
        with yt_dlp.YoutubeDL(base_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if info:
                track = info.get('track')
                artist = info.get('artist') or info.get('uploader')
                if track and artist:
                    user_track_info[chat_id] = f"{artist} - {track}"
                elif track:
                    user_track_info[chat_id] = track
        if os.path.exists(file_name):
            return True
    except Exception:
        pass
    return False

def try_instagram_embed(url, file_name):
    if "instagram.com" not in url:
        return False
    try:
        match = re.search(r'/(?:reel|reels|p)/([A-Za-z0-9_-]+)', url)
        if not match:
            return False
        shortcode = match.group(1)
        embed_url = f"https://instagram.com{shortcode}/embed/captioned/"

        resp = requests.get(embed_url, headers=HEADERS, timeout=15)
        if resp.status_code != 200:
            return False

        video_matches = re.findall(r'"video_url":"([^"]+)"', resp.text)
        if not video_matches:
            video_matches = re.findall(r'src="(https://[^"]+\.mp4[^"]*)"', resp.text)

        if video_matches:
            video_url = video_matches[0].encode('utf-8').decode('unicode_escape').replace(r'\/', '/').replace('&amp;', '&')
            vid_data = requests.get(video_url, headers=HEADERS, timeout=25)
            if vid_data.status_code == 200 and len(vid_data.content) > 10000:
                with open(file_name, 'wb') as f:
                    f.write(vid_data.content)
                return True
    except Exception:
        pass
    return False

def try_mirror_download(url, file_name):
    if "instagram.com" not in url:
        return False
    match = re.search(r'/(?:reel|reels|p)/([A-Za-z0-9_-]+)', url)
    if not match:
        return False
    shortcode = match.group(1)

    for domain in ["ddinstagram.com", "kkinstagram.com"]:
        try:
            mirror_url = f"https://{domain}/reel/{shortcode}/"
            resp = requests.get(mirror_url, headers={'User-Agent': 'TelegramBot (like TwitterBot)'}, timeout=15, allow_redirects=True)
            if resp.status_code == 200 and 'video' in resp.headers.get('Content-Type', ''):
                with open(file_name, 'wb') as f:
                    f.write(resp.content)
                if os.path.exists(file_name) and os.path.getsize(file_name) > 10000:
                    return True
        except Exception:
            continue
    return False

@bot.message_handler(commands=['start', 'menu'])
def send_welcome(message):
    save_user(message.chat.id)
    user_name = message.from_user.first_name
    text = (
        f"Assalomu alaykum, <b>{user_name}</b>! 👋\n\n"
        f"Men <b>instaSAVE (@instasave_uz77_bot)</b> botiman.\n"
        f"Menga <b>Instagram, YouTube yoki TikTok</b> sılkasini yuboring — men videoni yuklayman va ichidagi <b>musiqani ham topib beraman</b>! 📥🎵\n\n"
        f"👨‍💻 Bot yaratuvchisi: {CREATOR}"
    )
    bot.send_message(message.chat.id, text, parse_mode="HTML", reply_markup=main_keyboard(message.chat.id))

@bot.message_handler(commands=['help'])
def send_help(message):
    save_user(message.chat.id)
    text = (
        "ℹ️ <b>Botdan foydalanish qo'llanmasi:</b>\n\n"
        "1️⃣ <b>Instagram</b> (Reels, Post), <b>YouTube</b> (Shorts, Video) yoki <b>TikTok</b> dan sılkani nusxalang.\n"
        "2️⃣ Sılkani shu botga yuboring.\n"
        "3️⃣ Video yuklangandan so'ng tagidagi <b>«🎵 Videodagi musiqani topish»</b> tugmasini bosib, qo'shiqni MP3 formatda yuklab oling!\n\n"
        f"👨‍💻 Yaratuvchi: {CREATOR}"
    )
    bot.send_message(message.chat.id, text, parse_mode="HTML", reply_markup=main_keyboard(message.chat.id))

@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if message.chat.id != ADMIN_ID:
        return
    users = get_users()
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📢 Hammaga xabar yuborish", callback_data="broadcast"))
    bot.send_message(
        message.chat.id,
        f"👑 <b>Admin Panel</b>\n\n👥 Jami foydalanuvchilar: <b>{len(users)} ta</b>",
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "broadcast")
def start_broadcast(call):
    if call.message.chat.id != ADMIN_ID:
        return
    admin_broadcast_mode[call.message.chat.id] = True
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, "✍️ Barcha foydalanuvchilarga yuboriladigan xabar matnini yozing (bekor qilish uchun /cancel bosing):")

@bot.message_handler(commands=['cancel'])
def cancel_broadcast(message):
    if message.chat.id == ADMIN_ID and admin_broadcast_mode.get(message.chat.id):
        admin_broadcast_mode[message.chat.id] = False
        bot.send_message(message.chat.id, "❌ Xabar yuborish bekor qilindi.", reply_markup=main_keyboard(message.chat.id))

@bot.message_handler(func=lambda message: True)
def handle_messages(message):
    save_user(message.chat.id)

    # Admin hammaga xabar yuborish rejimi
    if message.chat.id == ADMIN_ID and admin_broadcast_mode.get(message.chat.id):
        admin_broadcast_mode[message.chat.id] = False
        users = get_users()
        sent = 0
        status = bot.send_message(message.chat.id, f"⏳ {len(users)} ta foydalanuvchiga yuborilmoqda...")
        for uid in users:
            try:
                bot.copy_message(int(uid), message.chat.id, message.message_id)
                sent += 1
            except Exception:
                pass
        bot.edit_message_text(f"✅ Xabar <b>{sent} ta</b> foydalanuvchiga muvaffaqiyatli yuborildi!", message.chat.id, status.message_id, parse_mode="HTML")
        return

    if not message.text:
        return
    raw_url = message.text.strip()

    # Pastki menyu tugmalari
    if raw_url == "🏠 Bosh menyu":
        send_welcome(message)
        return
    elif raw_url == "ℹ️ Qo'llanma":
        send_help(message)
        return
    elif raw_url == "👨‍💻 Yaratuvchi":
        bot.send_message(message.chat.id, f"👨‍💻 Bot yaratuvchisi va admin: {CREATOR}\n📩 Taklif va murojaatlar uchun yozishingiz mumkin.", reply_markup=main_keyboard(message.chat.id))
        return
    elif raw_url == "👑 Admin panel" and message.chat.id == ADMIN_ID:
        admin_panel(message)
        return

    supported = ("instagram.com", "youtube.com", "youtu.be", "tiktok.com")
    if not any(domain in raw_url for domain in supported):
        bot.reply_to(message, "⚠️ Iltimos, <b>Instagram, YouTube yoki TikTok</b> sılkasini yuboring!", parse_mode="HTML", reply_markup=main_keyboard(message.chat.id))
        return

    clean_url = raw_url.split("?")[0] if "instagram.com" in raw_url else raw_url
    wait_msg = bot.reply_to(message, "⏳ Video yuklanmoqda, biroz kuting...")
    file_name = f"video_{message.chat.id}.mp4"
    user_track_info.pop(message.chat.id, None)

    if os.path.exists(file_name):
        os.remove(file_name)

    success = try_ytdlp(clean_url, file_name, message.chat.id)
    if not success:
        success = try_instagram_embed(clean_url, file_name)
    if not success:
        success = try_mirror_download(clean_url, file_name)

    if success and os.path.exists(file_name):
        user_videos[message.chat.id] = file_name
        markup = types.InlineKeyboardMarkup()
        music_btn = types.InlineKeyboardButton("🎵 Videodagi musiqani topish", callback_data="find_music")
        markup.add(music_btn)

        with open(file_name, 'rb') as video:
            bot.send_video(
                message.chat.id,
                video,
                caption=f"📥 @instasave_uz77_bot orqali yuklandi!\n👨‍💻 {CREATOR}",
                reply_markup=markup
            )
        bot.delete_message(message.chat.id, wait_msg.message_id)
    else:
        bot.edit_message_text(
            "❌ Videoni yuklab bo'lmadi. Sılka noto'g'ri, video hajmi 50MB dan katta yoki akkaunt yopiq.",
            message.chat.id,
            wait_msg.message_id
        )

async def recognize_song(audio_path):
    try:
        shazam = Shazam()
        out = await asyncio.wait_for(shazam.recognize(audio_path), timeout=8)
        if out and 'track' in out:
            title = out['track'].get('title', 'Noma\'lum')
            subtitle = out['track'].get('subtitle', 'Noma\'lum ijrochi')
            return f"{subtitle} - {title}"
    except Exception:
        pass
    return None

@bot.callback_query_handler(func=lambda call: call.data == "find_music")
def handle_find_music(call):
    chat_id = call.message.chat.id
    video_path = user_videos.get(chat_id)

    if not video_path or not os.path.exists(video_path):
        bot.answer_callback_query(call.id, "⚠️ Video eskirgan, iltimos sılkani qayta yuboring!", show_alert=True)
        return

    bot.answer_callback_query(call.id, "🔍 Musiqa qidirilmoqda...")
    status_msg = bot.send_message(chat_id, "🎧 Videodagi musiqa aniqlanmoqda...")

    orig_audio = f"orig_{chat_id}.mp3"
    full_mp3 = f"song_{chat_id}.mp3"

    try:
        subprocess.run(
            [ffmpeg_exe, "-y", "-i", video_path, "-vn", "-acodec", "libmp3lame", "-q:a", "2", orig_audio],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True
        )

        song_name = user_track_info.get(chat_id)

        if not song_name:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            song_name = loop.run_until_complete(recognize_song(orig_audio))
            loop.close()

        if song_name:
            bot.edit_message_text(f"✅ Topildi: <b>{song_name}</b>\n⏳ To'liq MP3 yuklanmoqda...", chat_id, status_msg.message_id, parse_mode="HTML")

            ydl_audio_opts = {
                'format': 'bestaudio/best',
                'outtmpl': f"song_{chat_id}.%(ext)s",
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'ffmpeg_location': ffmpeg_exe,
                'quiet': True,
                'no_warnings': True,
            }

            try:
                with yt_dlp.YoutubeDL(ydl_audio_opts) as ydl:
                    ydl.download([f"ytsearch1:{song_name}"])
            except Exception:
                pass

            if os.path.exists(full_mp3):
                with open(full_mp3, 'rb') as audio_file:
                    bot.send_audio(
                        chat_id,
                        audio_file,
                        title=song_name,
                        caption=f"🎵 <b>{song_name}</b>\n📥 @instasave_uz77_bot | {CREATOR}",
                        parse_mode="HTML"
                    )
                bot.delete_message(chat_id, status_msg.message_id)
                return

        if os.path.exists(orig_audio):
            with open(orig_audio, 'rb') as audio_file:
                bot.send_audio(
                    chat_id,
                    audio_file,
                    title=song_name if song_name else "Original Audio",
                    caption=f"🎵 Videoning original audiosi (@instasave_uz77_bot)\n👨‍💻 {CREATOR}"
                )
            bot.delete_message(chat_id, status_msg.message_id)

    except Exception as e:
        bot.edit_message_text(f"❌ Xatolik: {str(e)[:100]}", chat_id, status_msg.message_id)
    finally:
        for f in [orig_audio, full_mp3, video_path]:
            if os.path.exists(f):
                os.remove(f)
        user_videos.pop(chat_id, None)

print("Bot (Instagram + YouTube + TikTok + Menu + Admin + 24/7) ishga tushdi!")
bot.infinity_polling()

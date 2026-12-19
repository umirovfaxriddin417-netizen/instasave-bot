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
bot = telebot.TeleBot(TOKEN)

ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
os.environ["PATH"] += os.pathsep + os.path.dirname(ffmpeg_exe)

user_videos = {}

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
}

# 1-usul: yt-dlp (oddiy + cookies.txt + brauzer cookies)
def try_ytdlp(url, file_name):
    base_opts = {
        'format': 'best[ext=mp4]/best',
        'outtmpl': file_name,
        'quiet': True,
        'no_warnings': True,
        'http_headers': HEADERS,
    }
    if os.path.exists("cookies.txt"):
        base_opts['cookiefile'] = "cookies.txt"

    try:
        with yt_dlp.YoutubeDL(base_opts) as ydl:
            ydl.download([url])
        if os.path.exists(file_name):
            return True
    except Exception:
        pass

    # Brauzer sessiyasi orqali urinish (Chrome / Edge / Brave)
    for browser in ['chrome', 'edge', 'brave']:
        try:
            opts = dict(base_opts)
            opts['cookiesfrombrowser'] = (browser,)
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            if os.path.exists(file_name):
                return True
        except Exception:
            continue
    return False

# 2-usul: To'g'rilangan Instagram Embed sahifasidan mp4 olish
def try_instagram_embed(url, file_name):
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
    except Exception as e:
        print("Embed xatosi:", e)
    return False

# 3-usul: Zaxira mirror domenlar orqali mp4 olish
def try_mirror_download(url, file_name):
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

@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_name = message.from_user.first_name
    text = (
        f"Assalomu alaykum, <b>{user_name}</b>! 👋\n\n"
        "Men <b>instaSAVE (@instasave_uz77_bot)</b> botiman.\n"
        "Menga <b>Instagram</b> sılkasini yuboring — men videoni yuklayman va ichidagi <b>musiqani ham topib beraman</b>! 📥🎵"
    )
    bot.send_message(message.chat.id, text, parse_mode="HTML")

@bot.message_handler(func=lambda message: True)
def download_video(message):
    if not message.text:
        return
    raw_url = message.text.strip()

    if "instagram.com" not in raw_url:
        bot.reply_to(message, "⚠️ Iltimos, faqat <b>Instagram</b> sılkasini yuboring!", parse_mode="HTML")
        return

    clean_url = raw_url.split("?")[0]
    wait_msg = bot.reply_to(message, "⏳ Video yuklanmoqda, biroz kuting...")
    file_name = f"video_{message.chat.id}.mp4"

    if os.path.exists(file_name):
        os.remove(file_name)

    # 3 ta usulni ketma-ket sinab ko'ramiz
    success = try_ytdlp(clean_url, file_name)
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
                caption="📥 @instasave_uz77_bot orqali yuklandi!",
                reply_markup=markup
            )
        bot.delete_message(message.chat.id, wait_msg.message_id)
    else:
        bot.edit_message_text(
            "❌ Videoni yuklab bo'lmadi. Sılka noto'g'ri yoki akkaunt yopiq (private).",
            message.chat.id,
            wait_msg.message_id
        )

async def recognize_song(audio_path):
    shazam = Shazam()
    out = await shazam.recognize(audio_path)
    if out and 'track' in out:
        title = out['track'].get('title', 'Noma\'lum')
        subtitle = out['track'].get('subtitle', 'Noma\'lum ijrochi')
        return f"{subtitle} - {title}"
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
                        caption=f"🎵 <b>{song_name}</b>\n@instasave_uz77_bot orqali topildi!",
                        parse_mode="HTML"
                    )
                bot.delete_message(chat_id, status_msg.message_id)
                return

        if os.path.exists(orig_audio):
            with open(orig_audio, 'rb') as audio_file:
                bot.send_audio(
                    chat_id,
                    audio_file,
                    title=song_name if song_name else "Instagram Original Audio",
                    caption="🎵 Videoning original audiosi (@instasave_uz77_bot)"
                )
            bot.delete_message(chat_id, status_msg.message_id)

    except Exception as e:
        bot.edit_message_text(f"❌ Xatolik: {str(e)[:100]}", chat_id, status_msg.message_id)
    finally:
        for f in [orig_audio, full_mp3]:
            if os.path.exists(f):
                os.remove(f)

print("Bot (3-Engine + Shazam Musiqa) ishga tushdi!")
bot.infinity_polling()

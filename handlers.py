import logging
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaAudio
from telegram.ext import ContextTypes
from storage import Database
from music_service import MusicService
from config import MESSAGES, ADMIN_IDS

logger = logging.getLogger(__name__)

db = Database()
music_service = MusicService()

# Broadcast state memory (in production Redis is better, but dict works for single instance)
broadcast_states = {}

async def get_user_lang(user_id: int) -> str:
    try:
        user = db.get_user(user_id)
        if user and user[1]:
            return user[1]
    except Exception as e:
        logger.error(f"Error fetching user language: {e}")
    return 'uz'

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    try:
        db.add_user(user.id, user.username or "", user.first_name or "")
        lang = await get_user_lang(user.id)
        
        keyboard = [
            [InlineKeyboardButton("O'zbekcha 🇺🇿", callback_data="lang_uz"),
             InlineKeyboardButton("Русский 🇷🇺", callback_data="lang_ru"),
             InlineKeyboardButton("English 🇬🇧", callback_data="lang_en")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        welcome_text = MESSAGES[lang]['welcome'].format(name=user.first_name)
        
        # Add admin panel button if user is admin
        if user.id in ADMIN_IDS:
            keyboard.append([InlineKeyboardButton(MESSAGES[lang]['admin_panel'], callback_data="admin_panel")])
            reply_markup = InlineKeyboardMarkup(keyboard)

        if update.message:
            await update.message.reply_text(welcome_text, reply_markup=reply_markup)
        elif update.callback_query:
            await update.callback_query.message.edit_text(welcome_text, reply_markup=reply_markup)
    except Exception as e:
        logger.error(f"Error in start_command: {e}")
        if update.message:
            await update.message.reply_text("Xatolik yuz berdi. Iltimos qaytadan urinib ko'ring.")

async def language_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = query.data.split('_')[1]
    
    try:
        db.set_user_lang(user_id, lang)
        text = MESSAGES[lang]['lang_set']
        
        keyboard = []
        if user_id in ADMIN_IDS:
            keyboard.append([InlineKeyboardButton(MESSAGES[lang]['admin_panel'], callback_data="admin_panel")])
        
        reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None
        await query.edit_message_text(text, reply_markup=reply_markup)
    except Exception as e:
        logger.error(f"Error setting language: {e}")
        await query.edit_message_text("Language update error.")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)
    try:
        await update.message.reply_text(MESSAGES[lang]['help'])
    except Exception as e:
        logger.error(f"Error in help_command: {e}")

async def favorites_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)
    try:
        favs = db.get_favorites(user_id)
        if not favs:
            await update.message.reply_text(MESSAGES[lang]['no_favorites'])
            return
        
        await update.message.reply_text(MESSAGES[lang]['favorites_list'])
        for music in favs[:10]: # Limit to 10
            # music: (id, title, artist, file_id, source_url)
            caption = f"🎵 {music[1]} - {music[2]}"
            keyboard = [[InlineKeyboardButton("❌ O'chirish", callback_data=f"delfav_{music[0]}")]]
            if music[3]:
                await context.bot.send_audio(chat_id=user_id, audio=music[3], caption=caption, reply_markup=InlineKeyboardMarkup(keyboard))
            else:
                await update.message.reply_text(f"{caption}\nLink: {music[4]}", reply_markup=InlineKeyboardMarkup(keyboard))
    except Exception as e:
        logger.error(f"Error in favorites_command: {e}")
        await update.message.reply_text("Sevimli musiqalarni olishda xatolik.")

async def remove_favorite_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    try:
        music_id = int(query.data.split('_')[1])
        db.remove_favorite(user_id, music_id)
        await query.edit_message_caption(caption="🗑 Sevimlilardan o'chirildi.")
    except Exception as e:
        logger.error(f"Error removing favorite: {e}")
        await query.edit_message_text("O'chirishda xatolik yuz berdi.")

async def history_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)
    try:
        history = db.get_history(user_id)
        if not history:
            await update.message.reply_text(MESSAGES[lang]['no_history'])
            return
        
        text = MESSAGES[lang]['history_list'] + "\n\n"
        for idx, item in enumerate(history[:15], 1):
            text += f"{idx}. {item[0]} — _{item[1]}_ (🕒 {item[2]})\n"
        await update.message.reply_text(text, parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Error in history_command: {e}")
        await update.message.reply_text("Tarixni olishda xatolik.")

async def handle_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    query_text = update.message.text
    lang = await get_user_lang(user_id)

    # Check broadcast mode
    if user_id in ADMIN_IDS and broadcast_states.get(user_id, False):
        broadcast_states[user_id] = False
        users = db.get_all_users()
        success = 0
        fail = 0
        status_msg = await update.message.reply_text("📢 Xabar tarqatish boshlandi...")
        for u in users:
            uid = u[0]
            try:
                await context.bot.copy_message(chat_id=uid, from_chat_id=user_id, message_id=update.message.message_id)
                success += 1
            except Exception:
                fail += 1
        await status_msg.edit_text(MESSAGES[lang]['broadcast_done'].format(success=success, fail=fail))
        return

    try:
        db.add_history(user_id, query_text)
        searching_msg = await update.message.reply_text(MESSAGES[lang]['searching'])
        
        tracks = music_service.search_tracks(query_text)
        if not tracks:
            await searching_msg.edit_text(MESSAGES[lang]['not_found'])
            return

        await searching_msg.delete()

        for track in tracks[:5]:
            title = track.get('title', 'Unknown')
            artist = track.get('artist', 'Unknown')
            file_id = track.get('file_id')
            source_url = track.get('source_url', '')

            # Save music to DB
            music_id = db.add_music(title, artist, file_id, source_url)

            keyboard = [
                [InlineKeyboardButton("❤️ Sevimlilarga qo'shish", callback_data=f"fav_{music_id}")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            caption = f"🎵 {title}\n🎤 {artist}"
            if file_id:
                await update.message.reply_audio(audio=file_id, caption=caption, reply_markup=reply_markup)
            elif source_url:
                await update.message.reply_text(f"{caption}\n🔗 Manba: {source_url}", reply_markup=reply_markup)
            else:
                db_track = db.search_music_db(query_text)
                if db_track and db_track[3]:
                    await update.message.reply_audio(audio=db_track[3], caption=caption, reply_markup=reply_markup)
                else:
                    await update.message.reply_text(f"{caption}\n(Media topilmadi)", reply_markup=reply_markup)

    except Exception as e:
        logger.error(f"Error handling text search: {e}")
        await update.message.reply_text("Qidirish vaqtida xatolik yuz berdi.")

async def handle_audio_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lang = await get_user_lang(user_id)
    try:
        audio = update.message.audio or update.message.voice
        if not audio:
            return
        
        file_id = audio.file_id
        title = getattr(audio, 'title', None) or 'Audio file'
        artist = getattr(audio, 'performer', None) or update.message.from_user.first_name

        db.add_music(title, artist, file_id, "telegram_upload")
        await update.message.reply_text(MESSAGES[lang]['saved_audio'])
    except Exception as e:
        logger.error(f"Error saving audio: {e}")
        await update.message.reply_text("Audio saqlashda xatolik.")

async def add_favorite_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = await get_user_lang(user_id)
    try:
        music_id = int(query.data.split('_')[1])
        db.add_favorite(user_id, music_id)
        await query.answer(MESSAGES[lang]['added_to_fav'], show_alert=True)
    except Exception as e:
        logger.error(f"Error adding favorite callback: {e}")
        await query.answer("Xatolik yuz berdi.", show_alert=True)

async def admin_panel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    if user_id not in ADMIN_IDS:
        await query.answer("Siz admin emassiz!", show_alert=True)
        return

    lang = await get_user_lang(user_id)
    try:
        users_count = len(db.get_all_users())
        text = MESSAGES[lang]['admin_stats'].format(count=users_count)
        
        keyboard = [
            [InlineKeyboardButton(MESSAGES[lang]['broadcast_btn'], callback_data="start_broadcast")],
            [InlineKeyboardButton("🔙 Orqaga", callback_data="lang_uz")]
        ]
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    except Exception as e:
        logger.error(f"Error in admin panel: {e}")
        await query.edit_message_text("Admin panelni ochishda xatolik.")

async def start_broadcast_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    if user_id not in ADMIN_IDS:
        return
    
    lang = await get_user_lang(user_id)
    broadcast_states[user_id] = True
    await query.edit_message_text(MESSAGES[lang]['broadcast_prompt'])

async def inline_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.inline_query.query
    if not query:
        return
    
    try:
        tracks = music_service.search_tracks(query)
        results = []
        for idx, track in enumerate(tracks[:10]):
            title = track.get('title', 'Unknown')
            artist = track.get('artist', 'Unknown')
            file_id = track.get('file_id')
            source_url = track.get('source_url', '')

            if file_id:
                results.append(
                    InputMediaAudio(
                        media=file_id,
                        title=title,
                        performer=artist
                    )
                )
        # Inline query implementation wrapper
        from telegram import InlineQueryResultAudio
        audio_results = []
        for idx, track in enumerate(tracks[:10]):
            title = track.get('title', 'Unknown')
            artist = track.get('artist', 'Unknown')
            file_id = track.get('file_id')
            source_url = track.get('source_url', '')

            if file_id:
                audio_results.append(
                    InlineQueryResultAudio(
                        id=str(idx),
                        audio_url=source_url if source_url.startswith('http') else "https://example.com/audio.mp3",
                        title=title,
                        performer=artist,
                        audio_file_id=file_id
                    )
                )
        await update.inline_query.answer(audio_results, cache_time=5)
    except Exception as e:
        logger.error(f"Error in inline query: {e}")
import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputTextMessageContent, InlineQueryResultAudio
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, InlineQueryHandler, ContextTypes, filters
from storage import init_db, get_user_lang, set_user_lang, add_favorite, remove_favorite, get_favorites, is_favorite, add_history, get_history, get_all_user_ids
from music_service import search_music, get_cached_music
from keep_alive import keep_alive

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
ADMIN_IDS = [int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()]

TRANSLATIONS = {
    "uz": {
        "welcome": "Xush kelibsiz! Musiqa nomini yuboring yoki ovozli xabar qoldiring:",
        "lang_set": "Til o'zgartirildi: O'zbekcha",
        "choose_lang": "Tilni tanlang:",
        "favorites_title": "Sizning sevimlilar ro'yxatingiz:",
        "empty_favorites": "Sevimli musiqalar ro'yxati bo'sh.",
        "history_title": "Qidiruv tarixi:",
        "empty_history": "Qidiruv tarixi bo'sh.",
        "added_fav": "Sevimlilarga qo'shildi!",
        "removed_fav": "Sevimlilardan olib tashlandi!",
        "search_error": "Musiqa qidirishda xatolik yuz berdi. Keyinroq urinib ko'ring.",
        "not_found": "Hech qanday musiqa topilmadi.",
        "admin_prompt": "Tarqatish uchun xabarni yuboring (bekor qilish uchun /cancel):",
        "broadcast_started": "Xabar tarqatish boshlandi...",
        "broadcast_finished": "Xabar tarqatish yakunlandi. Jami yuborildi: {success}, Xatolar: {failed}",
        "cancelled": "Amaliyot bekor qilindi.",
        "btn_fav": "❤️ Sevimlilar",
        "btn_hist": "📜 Tarix",
        "btn_lang": "🌐 Til",
        "btn_add_fav": "❤️ Qo'shish",
        "btn_rem_fav": "💔 O'chirish"
    },
    "ru": {
        "welcome": "Добро пожаловать! Отправьте название музыки или голосовое сообщение:",
        "lang_set": "Язык изменен: Русский",
        "choose_lang": "Выберите язык:",
        "favorites_title": "Ваш список избранного:",
        "empty_favorites": "Список избранного пуст.",
        "history_title": "История поиска:",
        "empty_history": "История поиска пуста.",
        "added_fav": "Добавлено в избранное!",
        "removed_fav": "Удалено из избранного!",
        "search_error": "Ошибка при поиске музыки. Попробуйте позже.",
        "not_found": "Музыка не найдена.",
        "admin_prompt": "Отправьте сообщение для рассылки (для отмены /cancel):",
        "broadcast_started": "Рассылка началась...",
        "broadcast_finished": "Рассылка завершена. Успешно: {success}, Ошибок: {failed}",
        "cancelled": "Операция отменена.",
        "btn_fav": "❤️ Избранное",
        "btn_hist": "📜 История",
        "btn_lang": "🌐 Язык",
        "btn_add_fav": "❤️ Добавить",
        "btn_rem_fav": "💔 Удалить"
    },
    "en": {
        "welcome": "Welcome! Send a music title or a voice message:",
        "lang_set": "Language changed: English",
        "choose_lang": "Choose your language:",
        "favorites_title": "Your favorites list:",
        "empty_favorites": "Your favorites list is empty.",
        "history_title": "Search history:",
        "empty_history": "Search history is empty.",
        "added_fav": "Added to favorites!",
        "removed_fav": "Removed from favorites!",
        "search_error": "Error searching for music. Try again later.",
        "not_found": "No music found.",
        "admin_prompt": "Send the broadcast message (or /cancel to abort):",
        "broadcast_started": "Broadcast started...",
        "broadcast_finished": "Broadcast finished. Success: {success}, Failed: {failed}",
        "cancelled": "Operation cancelled.",
        "btn_fav": "❤️ Favorites",
        "btn_hist": "📜 History",
        "btn_lang": "🌐 Language",
        "btn_add_fav": "❤️ Add",
        "btn_rem_fav": "💔 Remove"
    }
}

def get_text(user_id: int, key: str) -> str:
    lang = get_user_lang(user_id)
    return TRANSLATIONS.get(lang, TRANSLATIONS["en"]).get(key, key)

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user_id = update.effective_user.id
        keyboard = [
            [
                InlineKeyboardButton(get_text(user_id, "btn_fav"), callback_data="menu_favorites"),
                InlineKeyboardButton(get_text(user_id, "btn_hist"), callback_data="menu_history")
            ],
            [
                InlineKeyboardButton(get_text(user_id, "btn_lang"), callback_data="menu_lang")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(get_text(user_id, "welcome"), reply_markup=reply_markup)
    except Exception as e:
        logger.error(f"Error in start_command: {e}")

async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user_id = update.effective_user.id
        context.user_data.pop("broadcast", None)
        await update.message.reply_text(get_text(user_id, "cancelled"))
    except Exception as e:
        logger.error(f"Error in cancel_command: {e}")

async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user_id = update.effective_user.id
        if user_id not in ADMIN_IDS:
            return
        context.user_data["broadcast"] = True
        await update.message.reply_text(get_text(user_id, "admin_prompt"))
    except Exception as e:
        logger.error(f"Error in broadcast_command: {e}")

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    data = query.data

    try:
        if data == "menu_lang":
            keyboard = [
                [
                    InlineKeyboardButton("O'zbekcha", callback_data="lang_uz"),
                    InlineKeyboardButton("Русский", callback_data="lang_ru"),
                    InlineKeyboardButton("English", callback_data="lang_en")
                ]
            ]
            await query.edit_message_text(get_text(user_id, "choose_lang"), reply_markup=InlineKeyboardMarkup(keyboard))
        elif data.startswith("lang_"):
            lang = data.split("_")[1]
            set_user_lang(user_id, lang)
            await query.edit_message_text(get_text(user_id, "lang_set"))
        elif data == "menu_favorites":
            favs = get_favorites(user_id)
            if not favs:
                await query.edit_message_text(get_text(user_id, "empty_favorites"))
            else:
                text = get_text(user_id, "favorites_title") + "\n\n"
                for idx, (title, file_id) in enumerate(favs, 1):
                    text += f"{idx}. {title}\n"
                await query.edit_message_text(text)
        elif data == "menu_history":
            hist = get_history(user_id)
            if not hist:
                await query.edit_message_text(get_text(user_id, "empty_history"))
            else:
                text = get_text(user_id, "history_title") + "\n\n"
                for idx, (query_str, created_at) in enumerate(hist, 1):
                    text += f"{idx}. {query_str} ({created_at})\n"
                await query.edit_message_text(text)
        elif data.startswith("fav_add_") or data.startswith("fav_rem_"):
            parts = data.split("_", 2)
            action = parts[1]
            file_id = parts[2]
            if action == "add":
                # Title can be retrieved from cached music or query
                add_favorite(user_id, file_id, "Music Track")
                await query.answer(get_text(user_id, "added_fav"), show_alert=True)
                # Update button
                keyboard = [[InlineKeyboardButton(get_text(user_id, "btn_rem_fav"), callback_data=f"fav_rem_{file_id}")]
                await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))
            else:
                remove_favorite(user_id, file_id)
                await query.answer(get_text(user_id, "removed_fav"), show_alert=True)
                keyboard = [[InlineKeyboardButton(get_text(user_id, "btn_add_fav"), callback_data=f"fav_add_{file_id}")]
                await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))
    except Exception as e:
        logger.error(f"Error in handle_callback: {e}")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user_id = update.effective_user.id
        
        # Check broadcast mode
        if user_id in ADMIN_IDS and context.user_data.get("broadcast"):
            context.user_data.pop("broadcast", None)
            users = get_all_user_ids()
            success, failed = 0, 0
            await update.message.reply_text(get_text(user_id, "broadcast_started"))
            for uid in users:
                try:
                    await context.bot.copy_message(chat_id=uid, from_chat_id=update.effective_chat.id, message_id=update.message.message_id)
                    success += 1
                except Exception:
                    failed += 1
            await update.message.reply_text(get_text(user_id, "broadcast_finished").format(success=success, failed=failed))
            return

        query_text = ""
        if update.message.text:
            query_text = update.message.text
        elif update.message.voice or update.message.audio:
            query_text = "Voice/Audio Track"
        
        if not query_text:
            return

        add_history(user_id, query_text)
        tracks = search_music(query_text)
        
        if not tracks:
            await update.message.reply_text(get_text(user_id, "not_found"))
            return

        for track in tracks[:3]:
            title = track.get("title", "Unknown")
            file_id = track.get("file_id")
            source = track.get("source", "url")
            
            is_fav = is_favorite(user_id, file_id)
            btn_text = get_text(user_id, "btn_rem_fav") if is_fav else get_text(user_id, "btn_add_fav")
            btn_data = f"fav_rem_{file_id}" if is_fav else f"fav_add_{file_id}"
            markup = InlineKeyboardMarkup([[InlineKeyboardButton(btn_text, callback_data=btn_data)]])

            if source == "telegram":
                await update.message.reply_audio(audio=file_id, caption=title, reply_markup=markup)
            else:
                await update.message.reply_audio(audio=file_id, caption=title, reply_markup=markup)
    except Exception as e:
        logger.error(f"Error in handle_message: {e}")
        try:
            await update.message.reply_text(get_text(update.effective_user.id, "search_error"))
        except Exception:
            pass

async def inline_query(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        query = update.inline_query.query
        if not query:
            return
        tracks = search_music(query)
        results = []
        for idx, track in enumerate(tracks[:10]):
            file_id = track.get("file_id")
            title = track.get("title", "Music")
            results.append(
                InlineQueryResultAudio(
                    id=str(idx),
                    audio_url=file_id if track.get("source") != "telegram" else "https://example.com/dummy.mp3",
                    title=title,
                    performer=track.get("performer", "Unknown")
                )
            )
        await update.inline_query.answer(results, cache_time=1)
    except Exception as e:
        logger.error(f"Error in inline_query: {e}")

def main():
    init_db()
    keep_alive()

    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("cancel", cancel_command))
    application.add_handler(CommandHandler("broadcast", broadcast_command))
    application.add_handler(CallbackQueryHandler(handle_callback))
    application.add_handler(MessageHandler(filters.TEXT | filters.VOICE | filters.AUDIO, handle_message))
    application.add_handler(InlineQueryHandler(inline_query))

    logger.info("Bot is starting...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
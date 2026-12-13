import os
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
if not BOT_TOKEN:
    logger.warning("BOT_TOKEN topilmadi! Iltimos, .env faylini tekshiring.")

raw_admin_ids = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = []
for aid in raw_admin_ids.split(","):
    aid = aid.strip()
    if aid.isdigit():
        ADMIN_IDS.append(int(aid))

PORT = int(os.getenv("PORT", "8080"))
DATABASE_PATH = "music_bot.db"

TRANSLATIONS = {
    "uz": {
        "welcome": "Xush kelibsiz! Musiqa nomini yuboring yoki ovozli xabar tashlang, yoxud inline rejimdan foydalaning.",
        "choose_lang": "Iltimos, tilni tanlang / Пожалуйста, выберите язык / Please select language:",
        "lang_set": "Til muvaffaqiyatli o'zgartirildi!",
        "search_prompt": "Musiqa qidirilmoqda...",
        "not_found": "Hech qanday musiqa topilmadi. Boshqa so'z bilan qidirib ko'ring.",
        "added_to_favs": "Musiqa sevimlilarga qo'shildi! ❤️",
        "removed_from_favs": "Musiqa sevimlilardan olib tashlandi.",
        "favs_empty": "Sevimli musiqalaringiz ro'yxati bo'sh.",
        "favs_title": "Sizning sevimli musiqalaringiz:",
        "broadcast_prompt": "Barcha foydalanuvchilarga yuboriladigan xabarni kiriting (Matn yoki rasm/video bilan):",
        "broadcast_started": "Xabar tarqatish boshlandi...",
        "broadcast_finished": "Xabar tarqatish yakunlandi. Muvaffaqiyatli: {success}, Xato: {failed}",
        "broadcast_cancelled": "Xabar tarqatish bekor qilindi.",
        "btn_favs": "❤️ Sevimlilar",
        "btn_lang": "🌐 Tilni o'zgartirish",
        "btn_search": "🔍 Qidirish",
        "btn_broadcast": "📢 Xabar tarqatish",
        "btn_cancel": "❌ Bekor qilish",
        "btn_add_fav": "❤️ Sevimlilarga qo'shish",
        "btn_del_fav": "🗑 O'chirish"
    },
    "ru": {
        "welcome": "Добро пожаловать! Отправьте название музыки, голосовое сообщение или используйте инлайн-режим.",
        "choose_lang": "Пожалуйста, выберите язык / Please select language:",
        "lang_set": "Язык успешно изменен!",
        "search_prompt": "Поиск музыки...",
        "not_found": "Музыка не найдена. Попробуйте другой запрос.",
        "added_to_favs": "Музыка добавлена в избранное! ❤️",
        "removed_from_favs": "Музыка удалена из избранного.",
        "favs_empty": "Ваш список избранного пуст.",
        "favs_title": "Ваша любимая музыка:",
        "broadcast_prompt": "Введите сообщение для рассылки всем пользователям (Текст или медиа):",
        "broadcast_started": "Рассылка началась...",
        "broadcast_finished": "Рассылка завершена. Успешно: {success}, Ошибок: {failed}",
        "broadcast_cancelled": "Рассылка отменена.",
        "btn_favs": "❤️ Избранное",
        "btn_lang": "🌐 Изменить язык",
        "btn_search": "🔍 Поиск",
        "btn_broadcast": "📢 Рассылка",
        "btn_cancel": "❌ Отмена",
        "btn_add_fav": "❤️ В избранное",
        "btn_del_fav": "🗑 Удалить"
    },
    "en": {
        "welcome": "Welcome! Send a music title, a voice message, or use inline mode.",
        "choose_lang": "Please select language:",
        "lang_set": "Language changed successfully!",
        "search_prompt": "Searching for music...",
        "not_found": "No music found. Try another query.",
        "added_to_favs": "Added to favorites! ❤️",
        "removed_from_favs": "Removed from favorites.",
        "favs_empty": "Your favorites list is empty.",
        "favs_title": "Your favorite tracks:",
        "broadcast_prompt": "Enter the message to broadcast to all users (Text or media):",
        "broadcast_started": "Broadcast started...",
        "broadcast_finished": "Broadcast finished. Success: {success}, Failed: {failed}",
        "broadcast_cancelled": "Broadcast cancelled.",
        "btn_favs": "❤️ Favorites",
        "btn_lang": "🌐 Change Language",
        "btn_search": "🔍 Search",
        "btn_broadcast": "📢 Broadcast",
        "btn_cancel": "❌ Cancel",
        "btn_add_fav": "❤️ Add to Favorites",
        "btn_del_fav": "🗑 Remove"
    }
}
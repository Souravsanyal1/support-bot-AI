import logging
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ContextTypes
from app.services.memory import update_user_language

logger = logging.getLogger(__name__)

def get_main_menu_keyboard(lang: str = "en") -> ReplyKeyboardMarkup:
    """
    Returns the main menu keyboard with required buttons in the target language.
    """
    lang = lang.lower() if lang else "en"
    if lang == "ru":
        keyboard = [
            [KeyboardButton("🏠 Главная"), KeyboardButton("❓ FAQ")],
            [KeyboardButton("🪙 Токен EForce"), KeyboardButton("💰 Вывод")],
            [KeyboardButton("👥 Рефералы"), KeyboardButton("📖 Руководство")],
            [KeyboardButton("📞 Поддержка")]
        ]
    elif lang == "bn":
        keyboard = [
            [KeyboardButton("🏠 হোম"), KeyboardButton("❓ FAQ")],
            [KeyboardButton("🪙 ই-ফোর্স টোকেন"), KeyboardButton("💰 উত্তোলন")],
            [KeyboardButton("👥 রেফারেল"), KeyboardButton("📖 নির্দেশিকা")],
            [KeyboardButton("📞 সাপোর্ট")]
        ]
    else:
        keyboard = [
            [KeyboardButton("🏠 Home"), KeyboardButton("❓ FAQ")],
            [KeyboardButton("🪙 EForce Token"), KeyboardButton("💰 Withdraw")],
            [KeyboardButton("👥 Referral"), KeyboardButton("📖 Guide")],
            [KeyboardButton("📞 Support")]
        ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

async def language_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handles language selection callbacks. Updates db and displays main menu.
    """
    query = update.callback_query
    await query.answer()

    telegram_id = query.from_user.id
    data = query.data

    # Map callback data to language codes
    lang_map = {
        "lang_bn": "bn",
        "lang_en": "en",
        "lang_ru": "ru"
    }
    lang_code = lang_map.get(data, "en")
    
    # Save selected language
    await update_user_language(telegram_id, lang_code)

    # Greeting texts in target languages
    greetings = {
        "bn": "🇧🇩 আপনার ভাষা নির্বাচন সফল হয়েছে!\n\nএলিট ফোর্স এআই সাপোর্টে আপনাকে স্বাগতম। আপনি এখন নিচের মেনু বাটন ব্যবহার করতে পারেন অথবা সরাসরি যেকোনো প্রশ্ন করতে পারেন।",
        "en": "🇺🇸 Language set successfully!\n\nWelcome to Elite Force AI Support. You can now use the menu buttons below or type any question directly.",
        "ru": "🇷🇺 Язык успешно выбран!\n\nДобро пожаловать в Elite Force AI Support. Теперь вы можете использовать кнопки меню ниже или задать вопрос напрямую."
    }

    welcome_text = greetings.get(lang_code, greetings["en"])

    # Show reply keyboard with menu items
    await query.message.reply_text(
        text=welcome_text,
        reply_markup=get_main_menu_keyboard(lang_code)
    )
    
    # Delete the inline language selector message to clean up the chat
    try:
        await query.delete_message()
    except Exception as e:
        logger.warning(f"Could not delete inline language selector message: {e}")

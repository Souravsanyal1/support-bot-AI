import logging
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ContextTypes
from app.services.memory import update_user_language, is_admin, is_n8n_enabled

logger = logging.getLogger(__name__)

async def get_main_menu_keyboard(lang: str = "en", user_id: int = None) -> ReplyKeyboardMarkup:
    """
    Returns the main menu keyboard with required buttons in the target language.
    If the user is an admin, appends N8N toggle button.
    """
    lang = lang.lower() if lang else "en"
    if lang == "ru":
        keyboard = [
            [KeyboardButton("❓ FAQ"), KeyboardButton("📖 Руководство")],
            [KeyboardButton("📞 Поддержка"), KeyboardButton("🌐 Язык")]
        ]
    elif lang == "bn":
        keyboard = [
            [KeyboardButton("❓ FAQ"), KeyboardButton("📖 নির্দেশিকা")],
            [KeyboardButton("📞 সাপোর্ট"), KeyboardButton("🌐 ভাষা")]
        ]
    else:
        keyboard = [
            [KeyboardButton("❓ FAQ"), KeyboardButton("📖 Guide")],
            [KeyboardButton("📞 Support"), KeyboardButton("🌐 Language")]
        ]

    # Admin actions
    if user_id is not None and is_admin(user_id):
        n8n_on = await is_n8n_enabled()
        n8n_btn_text = "🔌 N8N: ON" if n8n_on else "🔌 N8N: OFF"
        keyboard.append([KeyboardButton(n8n_btn_text)])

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
        reply_markup=await get_main_menu_keyboard(lang_code, telegram_id)
    )
    
    # Delete the inline language selector message to clean up the chat
    try:
        await query.delete_message()
    except Exception as e:
        logger.warning(f"Could not delete inline language selector message: {e}")

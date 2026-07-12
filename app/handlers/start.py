import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from app.services.memory import get_or_create_user

logger = logging.getLogger(__name__)

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handles the /start command. Saves user context and prompts for language.
    """
    user = update.effective_user
    chat_id = update.effective_chat.id
    logger.info(f"User {user.id} ({user.username}) started the bot.")

    # Retrieve or create user profile
    await get_or_create_user(telegram_id=user.id, username=user.username)

    # Prepare language selection keyboard
    keyboard = [
        [
            InlineKeyboardButton("🇷🇺 Russia", callback_data="lang_ru"),
            InlineKeyboardButton("🇺🇸 English", callback_data="lang_en")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    # Greeting message
    welcome_text = "👋 Welcome to Elite Force\n\nPlease choose your language."
    
    await context.bot.send_message(
        chat_id=chat_id,
        text=welcome_text,
        reply_markup=reply_markup
    )

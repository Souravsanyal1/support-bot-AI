import logging
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters
)
from app.config import settings
from app.handlers.start import start_command
from app.handlers.callback import language_callback
from app.handlers.message import text_message_handler
from app.handlers.photo import photo_handler
from app.handlers.admin import n8n_command, send_command

logger = logging.getLogger(__name__)

def build_telegram_app() -> Application:
    """
    Builds and registers handlers for the Telegram Application.
    """
    token = settings.telegram_bot_token
    if not token or token == "your_telegram_bot_token_here":
        logger.warning("TELEGRAM_BOT_TOKEN is not configured or using default placeholder.")
        # We can fallback to a dummy token so app compile/start doesn't crash immediately,
        # but in production, a valid token is required.
        token = "123456789:mock_token_for_validation"

    app = ApplicationBuilder().token(token).build()

    # Register handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("n8n", n8n_command))
    app.add_handler(CommandHandler("send", send_command))
    app.add_handler(CallbackQueryHandler(language_callback, pattern="^lang_"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_message_handler))
    app.add_handler(MessageHandler(filters.PHOTO, photo_handler))

    logger.info("Telegram Bot handlers registered successfully.")
    return app

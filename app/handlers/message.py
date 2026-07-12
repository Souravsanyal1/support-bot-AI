import logging
from telegram import Update
from telegram.ext import ContextTypes
from app.services.memory import (
    get_or_create_user,
    get_conversation_history,
    add_message_to_history,
    is_admin,
    set_n8n_enabled
)
from app.services.ai import generate_reply
from app.handlers.callback import get_main_menu_keyboard

logger = logging.getLogger(__name__)

# Menu button actions map to prompt helpers (multilingual support)
BUTTON_PROMPTS = {
    # English
    "🏠 Home": "Introduce the Elite Force ecosystem and welcome me home.",
    "❓ FAQ": "List the top Frequently Asked Questions (FAQ) for Elite Force.",
    "🪙 EForce Token": "Explain the EForce Token details (contract, supply, utility, burn, liquidity, and roadmap).",
    "💰 Withdraw": "Explain withdrawal guidelines (minimum amount, fees, network, requirements, processing time, status).",
    "👥 Referral": "Explain referral levels, commission requirements, and rewards rules.",
    "📖 Guide": "Provide a quick guide on how to mine and troubleshoot mining issues.",
    "📞 Support": "Provide contact details for Elite Force Support and warn against scams.",
    
    # Russian
    "🏠 Главная": "Introduce the Elite Force ecosystem and welcome me home.",
    "🪙 Токен EForce": "Explain the EForce Token details (contract, supply, utility, burn, liquidity, and roadmap).",
    "💰 Вывод": "Explain withdrawal guidelines (minimum amount, fees, network, requirements, processing time, status).",
    "👥 Рефералы": "Explain referral levels, commission requirements, and rewards rules.",
    "📖 Руководство": "Provide a quick guide on how to mine and troubleshoot mining issues.",
    "📞 Поддержка": "Provide contact details for Elite Force Support and warn against scams.",

    # Bangla
    "🏠 হোম": "Introduce the Elite Force ecosystem and welcome me home.",
    "🪙 ই-ফোর্স টোকেন": "Explain the EForce Token details (contract, supply, utility, burn, liquidity, and roadmap).",
    "💰 উত্তোলন": "Explain withdrawal guidelines (minimum amount, fees, network, requirements, processing time, status).",
    "👥 রেফারেল": "Explain referral levels, commission requirements, and rewards rules.",
    "📖 নির্দেশিকা": "Provide a quick guide on how to mine and troubleshoot mining issues.",
    "📞 সাপোর্ট": "Provide contact details for Elite Force Support and warn against scams."
}

async def text_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handles standard text messages and menu button selections.
    """
    user = update.effective_user
    chat_id = update.effective_chat.id
    user_text = update.message.text.strip()

    # Get user profile
    user_profile = await get_or_create_user(telegram_id=user.id, username=user.username)
    lang = user_profile.get("language")

    # If language not chosen, default to start flow
    if not lang:
        from app.handlers.start import start_command
        await start_command(update, context)
        return

    # Check if the user is an admin and clicked the N8N toggle button
    if is_admin(user.id) and user_text in ["🔌 N8N: ON", "🔌 N8N: OFF"]:
        current_status = "ON" if "ON" in user_text else "OFF"
        new_status = not (current_status == "ON")
        await set_n8n_enabled(new_status)
        status_str = "🟢 ON (Enabled)" if new_status else "🔴 OFF (Disabled)"
        
        reply_markup = await get_main_menu_keyboard(lang, user.id)
        await update.message.reply_text(
            text=f"🔌 N8N integration status updated to: {status_str}",
            reply_markup=reply_markup
        )
        return

    # Check if the text matches a main menu button
    is_menu_button = user_text in BUTTON_PROMPTS
    ai_query = BUTTON_PROMPTS[user_text] if is_menu_button else user_text

    # Show typing indicator
    await context.bot.send_chat_action(chat_id=chat_id, action="typing")

    # Get last 20 messages for context
    history = await get_conversation_history(telegram_id=user.id)

    # Save user message to database history
    await add_message_to_history(telegram_id=user.id, role="user", content=user_text)

    # Generate reply from Gemini AI
    reply_text = await generate_reply(
        telegram_id=user.id,
        user_message=ai_query,
        lang=lang,
        history=history
    )

    # Save assistant reply to database history
    await add_message_to_history(telegram_id=user.id, role="assistant", content=reply_text)

    # Respond to user
    await update.message.reply_text(
        text=reply_text,
        reply_markup=await get_main_menu_keyboard(lang, user.id),
        parse_mode="Markdown"
    )

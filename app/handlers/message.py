import logging
from telegram import Update
from telegram.ext import ContextTypes
from app.services.memory import (
    get_or_create_user,
    get_conversation_history,
    add_message_to_history,
    is_admin,
    set_n8n_enabled,
    is_n8n_enabled
)
from app.services.ai import generate_reply
from app.handlers.callback import get_main_menu_keyboard
from app.config import settings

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

    # Check if the user wants to change language from the menu
    if user_text in ["🌐 Language", "🌐 Язык", "🌐 ভাষা"]:
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        keyboard = [
            [
                InlineKeyboardButton("🇷🇺 Russia", callback_data="lang_ru"),
                InlineKeyboardButton("🇺🇸 English", callback_data="lang_en")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        welcome_text = "👋 Welcome to Elite Force\n\nPlease choose your language."
        await update.message.reply_text(
            text=welcome_text,
            reply_markup=reply_markup
        )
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

    # Check if the sender is an admin and replies to a forwarded message containing a User ID
    if is_admin(user.id) and update.message.reply_to_message:
        reply_to_text = update.message.reply_to_message.text or update.message.reply_to_message.caption
        if reply_to_text and "ID: " in reply_to_text:
            import re
            match = re.search(r"ID:\s*`?(\d+)`?", reply_to_text)
            if match:
                target_user_id = int(match.group(1))
                try:
                    await context.bot.send_message(chat_id=target_user_id, text=user_text)
                    await update.message.reply_text(f"✅ Reply sent successfully to user `{target_user_id}`.", parse_mode="Markdown")
                    return
                except Exception as e:
                    await update.message.reply_text(f"❌ Failed to send reply to user `{target_user_id}`.\nError: `{e}`", parse_mode="Markdown")
                    return

    # Check N8N status
    n8n_active = await is_n8n_enabled()
    if not n8n_active and not is_admin(user.id):
        # Forward to all admins
        admin_list = []
        try:
            admin_list = [int(x.strip()) for x in settings.admin_ids.split(",") if x.strip()]
        except Exception:
            admin_list = [6427121076]

        admin_text = (
            f"📩 **New Message from User** (ID: `{user.id}`, Username: `@{user.username}`, Name: `{user.first_name}`):\n"
            f"{user_text}\n\n"
            f"*To reply, just reply to this message directly or use:* `/send {user.id} <message>`"
        )
        for admin_id in admin_list:
            try:
                await context.bot.send_message(chat_id=admin_id, text=admin_text, parse_mode="Markdown")
            except Exception as ae:
                logger.warning(f"Could not forward message to admin {admin_id}: {ae}")

        # Respond to user in their language
        forward_responses = {
            "bn": "🇧🇩 আপনার বার্তাটি আমাদের সাপোর্ট টিমের কাছে পাঠানো হয়েছে। খুব শীঘ্রই একজন প্রতিনিধি আপনাকে উত্তর দেবেন।",
            "en": "🇺🇸 Your message has been forwarded to support. An agent will respond to you shortly.",
            "ru": "🇷🇺 Ваше сообщение перенаправлено в службу поддержки. Агент ответит вам в ближайшее время."
        }
        reply_msg = forward_responses.get(lang, forward_responses["en"])
        await update.message.reply_text(
            text=reply_msg,
            reply_markup=await get_main_menu_keyboard(lang, user.id)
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

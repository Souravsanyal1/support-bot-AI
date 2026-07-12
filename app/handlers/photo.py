import logging
import base64
from telegram import Update
from telegram.ext import ContextTypes
from app.services.memory import get_or_create_user, set_user_content_flag
from app.services.moderation import moderate_image
from app.services.vision import analyze_image_content
from app.services.mcp import flag_image_mcp
from app.handlers.callback import get_main_menu_keyboard

logger = logging.getLogger(__name__)

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handles user uploaded photos. Initiates content moderation, then performs
    transaction/error/security audits.
    """
    user = update.effective_user
    chat_id = update.effective_chat.id

    # Ensure user has a profile and language set
    user_profile = await get_or_create_user(telegram_id=user.id, username=user.username)
    lang = user_profile.get("language")
    if not lang:
        from app.handlers.start import start_command
        await start_command(update, context)
        return

    # Notify user we are analyzing the file
    status_msg = await update.message.reply_text("🔍 Analyzing file, please wait...")

    try:
        # Get highest resolution photo
        photo = update.message.photo[-1]
        photo_file = await photo.get_file()
        
        # Download photo into memory
        photo_bytes = await photo_file.download_as_bytearray()
        photo_bytes = bytes(photo_bytes)

        # 1. Image Content Moderation
        moderation_result = await moderate_image(photo_bytes, "image/jpeg")
        
        if not moderation_result.get("safe", True):
            logger.warning(f"Image uploaded by user {user.id} flagged as unsafe: {moderation_result.get('reason')}")
            
            # Update user flag in database
            await set_user_content_flag(user.id, True)
            
            # Send alert to MCP
            image_base64 = base64.b64encode(photo_bytes).decode("utf-8")
            await flag_image_mcp(
                telegram_id=user.id,
                username=user.username,
                image_base64=image_base64,
                risk_level=moderation_result.get("risk_level", "HIGH")
            )
            
            # Respond to user and stop
            await status_msg.edit_text("This content requires manual review.")
            return

        # 2. Image Content Analysis (Error, Transaction, Secrets)
        analysis = await analyze_image_content(photo_bytes, "image/jpeg")

        # Check for exposed secrets
        if analysis.get("contains_secrets", False):
            logger.warning(f"User {user.id} uploaded an image containing secrets: {analysis['data'].get('secrets_type')}")
            warning_text = (
                "⚠️ **WARNING:**\n"
                "• Your image contains sensitive security credentials (such as a Seed Phrase, Private Key, Password, or Recovery Phrase).\n"
                "• For your safety, this content has been blocked and will never be stored or displayed.\n"
                "• Please **NEVER** share your seed phrase or private keys with anyone!"
            )
            await status_msg.edit_text(warning_text, parse_mode="Markdown")
            # Try to delete the user's message containing secrets for additional security
            try:
                await update.message.delete_message()
            except Exception as de:
                logger.warning(f"Could not delete message with secrets: {de}")
            return

        # Handle different analysis types
        analysis_type = analysis.get("type", "general")
        data = analysis.get("data", {})

        if analysis_type == "error":
            response = (
                "🛠️ **Error Detected:**\n"
                f"• **Details:** {data.get('error_message')}\n"
                f"• **Possible Cause:** {data.get('possible_cause')}\n\n"
                "💡 **Step-by-Step Solution:**\n"
            )
            steps = data.get("solution") or []
            if isinstance(steps, list):
                for step in steps:
                    response += f"• {step}\n"
            else:
                response += f"• {steps}\n"
            
            await status_msg.edit_text(response, parse_mode="Markdown")

        elif analysis_type == "transaction":
            response = (
                "💳 **Transaction Detected:**\n"
                f"• **Transaction ID:** `{data.get('transaction_id')}`\n"
                f"• **Wallet:** `{data.get('wallet')}`\n"
                f"• **Amount:** {data.get('amount')}\n"
                f"• **Network:** {data.get('network')}\n"
                f"• **Status:** {data.get('status')}\n\n"
                "ℹ️ **Elite Force Notice:**\n"
                "• Minimum withdrawal: 50 EFORCE.\n"
                "• Processing takes 24-48 hours.\n"
                "• We never promise automatic approval."
            )
            await status_msg.edit_text(response, parse_mode="Markdown")

        else:
            # General screenshot or other documents
            summary = data.get("summary") or "Screenshot of Elite Force application."
            response = (
                "📄 **Screenshot Analyzed:**\n"
                f"• {summary}\n\n"
                "If you need troubleshooting help or transaction validation, please ask or upload a direct error/receipt image."
            )
            await status_msg.edit_text(response, parse_mode="Markdown")

    except Exception as e:
        logger.error(f"Error handling photo upload: {e}")
        await status_msg.edit_text(
            "⚠️ Failed to process the image.\n• Please make sure the image is clear and try again."
        )

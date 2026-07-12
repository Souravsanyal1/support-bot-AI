import logging
from telegram import Update
from telegram.ext import ContextTypes
from app.config import settings
from app.services.memory import is_n8n_enabled, set_n8n_enabled

logger = logging.getLogger(__name__)

def is_admin(user_id: int) -> bool:
    try:
        admin_list = [int(x.strip()) for x in settings.admin_ids.split(",") if x.strip()]
        return user_id in admin_list
    except Exception:
        # Fallback to default admin if parsing fails
        return user_id == 6427121076

async def n8n_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handles /n8n command to toggle/check N8N integration.
    Usage:
      /n8n -> check status
      /n8n on -> turn ON
      /n8n off -> turn OFF
    """
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("❌ You are not authorized to use this command.")
        return

    args = context.args
    if not args:
        enabled = await is_n8n_enabled()
        status_str = "🟢 ON (Enabled)" if enabled else "🔴 OFF (Disabled)"
        await update.message.reply_text(f"🔌 **N8N / MCP Webhook Status:**\n• Current status: {status_str}\n\n*Use `/n8n on` or `/n8n off` to change status.*", parse_mode="Markdown")
        return

    action = args[0].lower()
    if action == "on":
        await set_n8n_enabled(True)
        await update.message.reply_text("🟢 N8N integration has been turned **ON**.", parse_mode="Markdown")
    elif action == "off":
        await set_n8n_enabled(False)
        await update.message.reply_text("🔴 N8N integration has been turned **OFF**.", parse_mode="Markdown")
    else:
        await update.message.reply_text("❌ Invalid argument. Use `/n8n on` or `/n8n off`.")

async def send_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handles /send command to manually message a user.
    Usage: /send <user_id> <message>
    """
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("❌ You are not authorized to use this command.")
        return

    args = context.args
    if len(args) < 2:
        await update.message.reply_text("❌ Usage: `/send <user_id> <message>`\nExample: `/send 6427121076 Hello User!`", parse_mode="Markdown")
        return

    target_user_id_str = args[0]
    message_text = " ".join(args[1:])

    try:
        target_user_id = int(target_user_id_str)
    except ValueError:
        await update.message.reply_text("❌ Invalid User ID. Must be an integer.")
        return

    try:
        await context.bot.send_message(chat_id=target_user_id, text=message_text)
        await update.message.reply_text(f"✅ Message successfully sent to user `{target_user_id}`.", parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Failed to send manual message to user {target_user_id}: {e}")
        await update.message.reply_text(f"❌ Failed to send message to user `{target_user_id}`.\nError: `{e}`", parse_mode="Markdown")

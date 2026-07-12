import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from app.database.mongodb import get_db
from app.models.user import UserModel
from app.models.conversation import MessageModel

logger = logging.getLogger(__name__)

async def get_or_create_user(telegram_id: int, username: Optional[str] = None) -> dict:
    """
    Retrieves or creates a user profile in MongoDB.
    """
    db = get_db()
    user_doc = await db.users.find_one({"telegram_id": telegram_id})
    if not user_doc:
        user = UserModel(telegram_id=telegram_id, username=username)
        user_dict = user.to_dict()
        await db.users.insert_one(user_dict)
        logger.info(f"Created new user profile for telegram_id: {telegram_id}")
        return user_dict
    return user_doc

async def update_user_language(telegram_id: int, language: str) -> None:
    """
    Updates the selected language for a user.
    """
    db = get_db()
    await db.users.update_one(
        {"telegram_id": telegram_id},
        {
            "$set": {
                "language": language,
                "updated_at": datetime.utcnow()
            }
        }
    )
    logger.info(f"Updated language to '{language}' for user: {telegram_id}")

async def set_user_content_flag(telegram_id: int, flag: bool) -> None:
    """
    Flags the user for manual review (violating moderation policies).
    """
    db = get_db()
    await db.users.update_one(
        {"telegram_id": telegram_id},
        {
            "$set": {
                "content_flag": flag,
                "updated_at": datetime.utcnow()
            }
        }
    )

async def add_user_feedback(telegram_id: int, feedback_text: str) -> None:
    """
    Appends feedback to the user profile.
    """
    db = get_db()
    feedback_entry = {
        "text": feedback_text,
        "timestamp": datetime.utcnow().isoformat()
    }
    await db.users.update_one(
        {"telegram_id": telegram_id},
        {
            "$push": {"feedback": feedback_entry},
            "$set": {"updated_at": datetime.utcnow()}
        }
    )

async def get_conversation_history(telegram_id: int) -> List[Dict[str, str]]:
    """
    Retrieves the last 20 messages for the conversation.
    Returns a list of dicts: [{"role": "user", "content": "..."}]
    """
    db = get_db()
    conv = await db.conversations.find_one({"telegram_id": telegram_id})
    if not conv:
        return []
    
    # Return as list of role/content dicts
    messages = conv.get("messages", [])
    return [{"role": m["role"], "content": m["content"]} for m in messages]

async def add_message_to_history(telegram_id: int, role: str, content: str) -> None:
    """
    Adds a message to the conversation history, keeping only the last 20 messages.
    """
    db = get_db()
    msg = MessageModel(role=role, content=content)
    msg_dict = msg.to_dict()
    
    await db.conversations.update_one(
        {"telegram_id": telegram_id},
        {
            "$push": {
                "messages": {
                    "$each": [msg_dict],
                    "$slice": -20
                }
            },
            "$set": {"updated_at": datetime.utcnow()}
        },
        upsert=True
    )

async def is_n8n_enabled() -> bool:
    """
    Checks if the N8N/MCP integration is enabled in settings.
    """
    db = get_db()
    setting = await db.settings.find_one({"key": "n8n_enabled"})
    if setting is None:
        return True  # Default to True (ON)
    return setting.get("value", True)

async def set_n8n_enabled(enabled: bool) -> None:
    """
    Enables or disables N8N/MCP integration.
    """
    db = get_db()
    await db.settings.update_one(
        {"key": "n8n_enabled"},
        {"$set": {"value": enabled, "updated_at": datetime.utcnow()}},
        upsert=True
    )

def is_admin(user_id: int) -> bool:
    """
    Checks if a user is an admin by parsing the configured ADMIN_IDS.
    """
    from app.config import settings
    try:
        admin_list = [int(x.strip()) for x in settings.admin_ids.split(",") if x.strip()]
        return user_id in admin_list
    except Exception:
        # Fallback to default admin
        return user_id == 6427121076

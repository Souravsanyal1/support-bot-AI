import logging
import httpx
from datetime import datetime
from app.config import settings

logger = logging.getLogger(__name__)

async def call_mcp_tool(tool_name: str, payload: dict) -> dict:
    """
    Calls the Elite Force n8n MCP webhook with a specific tool and payload.
    """
    from app.services.memory import is_n8n_enabled
    if not await is_n8n_enabled():
        logger.info("N8N / MCP integration is currently turned OFF. Skipping call.")
        return {"status": "skipped", "reason": "N8N integration disabled"}

    url = settings.mcp_webhook_url
    if not url:
        logger.warning("MCP_WEBHOOK_URL is not configured. Skipping MCP call.")
        return {"status": "skipped", "reason": "MCP_WEBHOOK_URL not set"}

    full_payload = {
        "tool": tool_name,
        **payload
    }
    
    logger.info(f"Calling MCP tool: {tool_name} with payload keys: {list(payload.keys())}")
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=full_payload)
            response.raise_for_status()
            try:
                result = response.json()
                logger.info(f"MCP tool {tool_name} responded successfully.")
                return result
            except ValueError:
                logger.info("MCP response was not JSON, returning raw text.")
                return {"status": "success", "raw_response": response.text}
    except Exception as e:
        logger.error(f"Error calling MCP tool {tool_name}: {e}")
        return {"status": "error", "error": str(e)}

async def flag_image_mcp(telegram_id: int, username: str, image_base64: str, risk_level: str = "HIGH") -> dict:
    """
    Calls the MCP /admin/flag-image endpoint via n8n webhook.
    """
    payload = {
        "telegram_id": telegram_id,
        "username": username or f"User_{telegram_id}",
        "time": datetime.utcnow().isoformat(),
        "risk_level": risk_level,
        "image": image_base64  # Base64 string of the image
    }
    return await call_mcp_tool("flag-image", payload)

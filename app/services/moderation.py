import io
import json
import logging
import asyncio
from PIL import Image
import google.generativeai as genai
from app.config import settings

logger = logging.getLogger(__name__)

async def moderate_image(image_bytes: bytes, mime_type: str) -> dict:
    """
    Moderates the image using Gemini Vision (gemini-2.5-flash).
    Returns a dict: {"safe": bool, "risk_level": str, "reason": str}
    """
    if not settings.gemini_api_key or settings.gemini_api_key == "mock_key":
        logger.warning("Gemini API key not set, skipping visual moderation.")
        return {"safe": True, "risk_level": "LOW", "reason": "API key not configured"}

    try:
        # Load image into PIL
        image = Image.open(io.BytesIO(image_bytes))
        
        # Configure Gemini
        genai.configure(api_key=settings.gemini_api_key)
        model = genai.GenerativeModel("gemini-2.5-flash")
        
        prompt = (
            "Analyze this image. Check if it contains any of the following:\n"
            "- Pornography or explicit nudity\n"
            "- Child abuse\n"
            "- Graphic violence or gore\n"
            "- Self harm\n"
            "- Highly illegal content\n\n"
            "Reply strictly in JSON format:\n"
            "{\n"
            '  "safe": true/false,\n'
            '  "risk_level": "LOW/MEDIUM/HIGH",\n'
            '  "reason": "category of policy violation (keep it brief, do not describe explicit details)"\n'
            "}"
        )
        
        loop = asyncio.get_running_loop()
        
        def _call_gemini():
            response = model.generate_content([image, prompt])
            return response.text

        response_text = await loop.run_in_executor(None, _call_gemini)
        
        # Clean response string if LLM wrapped it in markdown code blocks
        clean_text = response_text.strip()
        if clean_text.startswith("```json"):
            clean_text = clean_text[7:]
        if clean_text.endswith("```"):
            clean_text = clean_text[:-3]
        clean_text = clean_text.strip()

        result = json.loads(clean_text)
        return {
            "safe": bool(result.get("safe", True)),
            "risk_level": str(result.get("risk_level", "LOW")),
            "reason": str(result.get("reason", ""))
        }
    except Exception as e:
        logger.error(f"Error during image moderation: {e}")
        # Return safe = True as a fallback but log error so we don't break on API outages
        return {"safe": True, "risk_level": "LOW", "reason": f"moderation failed: {e}"}

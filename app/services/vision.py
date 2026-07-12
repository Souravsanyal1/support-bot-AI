import io
import json
import logging
import asyncio
from PIL import Image
import google.generativeai as genai
from app.config import settings

logger = logging.getLogger(__name__)

async def analyze_image_content(image_bytes: bytes, mime_type: str) -> dict:
    """
    Analyzes the image using Gemini Vision (gemini-2.0-flash).
    Identifies secrets, errors, transactions, or general support screenshots.
    """
    if not settings.gemini_api_key or settings.gemini_api_key == "mock_key":
        logger.warning("Gemini API key not set, skipping image analysis.")
        return {
            "contains_secrets": False,
            "type": "general",
            "data": {"summary": "Image received, but Gemini API key is not configured to analyze it."}
        }

    try:
        # Load image into PIL
        image = Image.open(io.BytesIO(image_bytes))
        
        # Configure Gemini
        genai.configure(api_key=settings.gemini_api_key)
        model = genai.GenerativeModel("gemini-2.0-flash")
        
        prompt = (
            "You are a security-first support vision analyzer for Elite Force AI Support.\n"
            "Analyze the image and check for these conditions in priority:\n"
            "1. SECRETS CHECK: Does the image display a Seed Phrase, Private Key, Password, or Recovery Phrase?\n"
            "   - If yes, set contains_secrets to true and identify the secrets_type. DO NOT extract or print the actual secret value (like the exact words/keys) anywhere in the output.\n"
            "2. ERROR CHECK: Does the image contain an error code, traceback, error pop-up, or failed message?\n"
            "   - If yes, set type to 'error' and extract the message, possible cause, and step-by-step solution.\n"
            "3. TRANSACTION CHECK: Is the image a transaction receipt, payment proof, or transaction history?\n"
            "   - If yes, set type to 'transaction' and extract the Transaction ID, Wallet, Amount, Network, and Status (use 'N/A' if not found).\n"
            "4. GENERAL: Is it a general UI screenshot, referral dashboard, wallet dashboard, mini-app, etc.?\n"
            "   - If yes, set type to 'general' and provide a short summary.\n\n"
            "Respond strictly with a JSON object in this format:\n"
            "{\n"
            '  "contains_secrets": true/false,\n'
            '  "type": "error/transaction/general/unknown",\n'
            '  "data": {\n'
            '     "secrets_type": "Seed Phrase/Private Key/Password/Recovery Phrase (or null)",\n'
            '     "error_message": "extracted error description (or null)",\n'
            '     "possible_cause": "brief possible cause (or null)",\n'
            '     "solution": ["Step 1...", "Step 2..."] (or null),\n'
            '     "transaction_id": "extracted transaction hash/ID (or null)",\n'
            '     "wallet": "wallet address (or null)",\n'
            '     "amount": "amount with symbol (or null)",\n'
            '     "network": "blockchain/network name (or null)",\n'
            '     "status": "success/pending/failed (or null)",\n'
            '     "summary": "brief summary of general screenshot (or null)"\n'
            "  }\n"
            "}"
        )
        
        loop = asyncio.get_running_loop()
        
        def _call_gemini():
            response = model.generate_content([image, prompt])
            return response.text

        response_text = await loop.run_in_executor(None, _call_gemini)
        
        # Clean response string
        clean_text = response_text.strip()
        if clean_text.startswith("```json"):
            clean_text = clean_text[7:]
        if clean_text.endswith("```"):
            clean_text = clean_text[:-3]
        clean_text = clean_text.strip()

        result = json.loads(clean_text)
        return result
    except Exception as e:
        logger.error(f"Error during image analysis: {e}")
        return {
            "contains_secrets": False,
            "type": "unknown",
            "data": {"summary": f"Image analysis failed due to error: {e}"}
        }

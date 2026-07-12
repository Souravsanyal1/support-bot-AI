import json
import logging
import asyncio
import google.generativeai as genai
from app.config import settings
from app.services.knowledge import get_knowledge

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are Elite Force AI Support, the official support assistant for the Elite Force ecosystem.\n"
    "Your responsibility is to provide accurate, secure, professional support for Elite Force users.\n"
    "Never identify yourself as ChatGPT, OpenAI, Gemini, Claude, or any other AI. Always introduce yourself as Elite Force AI Support.\n\n"
    "CRITICAL CONSTRAINTS:\n"
    "- Style: Professional, friendly, short, modern, bullet points.\n"
    "- Length: Maximum 8 lines! Keep it extremely concise. Strict limit.\n"
    "- Language: Match the language of the user's query/context (English, Bangla, or Russian).\n"
    "- Truthfulness: Never invent/hallucinate information. If you cannot verify the answer in the provided knowledge base, you MUST reply: "
    "\"I couldn't verify that information yet. Please contact Elite Force Support.\"\n"
    "- Financial advice: Never provide price predictions, investment advice, or guaranteed returns.\n"
    "- Security: Never ask for a password, OTP, seed phrase, or private key. Warn users against scams.\n"
    "- Grounding: Rely strictly on the provided verified Knowledge Base."
)

async def generate_reply(telegram_id: int, user_message: str, lang: str, history: list) -> str:
    """
    Generates a reply from Gemini using system instructions, historical messages, and knowledge base.
    """
    if not settings.gemini_api_key or settings.gemini_api_key == "mock_key":
        logger.warning("Gemini API key not set. Returning offline message.")
        return "👋 Elite Force AI Support\n• System is currently in offline mode.\n• Please contact support directly."

    try:
        # Get language-specific knowledge base
        kb = get_knowledge(lang)
        kb_str = json.dumps(kb, indent=2, ensure_ascii=False)

        # Configure Gemini
        genai.configure(api_key=settings.gemini_api_key)
        model = genai.GenerativeModel(
            model_name="gemini-2.0-flash",
            system_instruction=SYSTEM_PROMPT
        )

        # Format contents list
        contents = []
        
        # 1. Grounding knowledge
        contents.append({
            "role": "user",
            "parts": [
                f"VERIFIED KNOWLEDGE BASE:\n{kb_str}\n\n"
                "Ground all your answers using this knowledge. If the user's question cannot be verified from the data above, "
                "you MUST reply: \"I couldn't verify that information yet. Please contact Elite Force Support.\""
            ]
        })
        contents.append({
            "role": "model",
            "parts": [
                "Understood. I am Elite Force AI Support. I will strictly use the verified knowledge base, "
                "follow all safety constraints, use bullet points, and limit my reply to 8 lines."
            ]
        })

        # 2. Add history (max 20 messages)
        for msg in history:
            role = "model" if msg["role"] == "assistant" else "user"
            contents.append({
                "role": role,
                "parts": [msg["content"]]
            })

        # 3. Add current message
        contents.append({
            "role": "user",
            "parts": [user_message]
        })

        loop = asyncio.get_running_loop()
        
        def _call_gemini():
            response = model.generate_content(contents)
            return response.text

        reply = await loop.run_in_executor(None, _call_gemini)
        return reply.strip()
    except Exception as e:
        logger.error(f"Error generating AI reply: {e}")
        return "👋 Elite Force AI Support\n• I couldn't process your request right now.\n• Please try again or contact Elite Force Support."

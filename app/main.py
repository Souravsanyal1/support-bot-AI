import logging
from fastapi import FastAPI, Request, Response, status
from telegram import Update
from contextlib import asynccontextmanager
from app.config import settings
from app.database.mongodb import connect_db, close_db
from app.telegram_bot import build_telegram_app

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Initialize Telegram App
telegram_app = build_telegram_app()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Connect Database
    await connect_db()
    
    # Initialize Bot
    await telegram_app.initialize()
    await telegram_app.start()
    
    if settings.webhook_url:
        webhook_path = f"{settings.webhook_url}/telegram"
        logger.info(f"Setting telegram bot webhook to: {webhook_path}")
        await telegram_app.bot.set_webhook(url=webhook_path)
    else:
        # Fallback to Polling
        logger.info("No webhook URL configured. Starting bot with Polling...")
        await telegram_app.bot.delete_webhook()
        await telegram_app.updater.start_polling()
        
    yield
    
    # Shutdown Bot
    if not settings.webhook_url:
        await telegram_app.updater.stop()
    await telegram_app.stop()
    await telegram_app.shutdown()
    
    # Disconnect Database
    await close_db()

app = FastAPI(
    title="Elite Force AI Support Backend",
    version="1.0.0",
    lifespan=lifespan
)

@app.get("/")
async def health_check():
    return {"status": "healthy", "service": "Elite Force AI Support"}

@app.post("/telegram")
async def telegram_webhook(request: Request):
    """
    Receives webhook notifications from Telegram.
    """
    if not settings.webhook_url:
        return Response(status_code=status.HTTP_400_BAD_REQUEST, content="Webhook mode is disabled")
        
    try:
        data = await request.json()
        update = Update.de_json(data, telegram_app.bot)
        await telegram_app.update_queue.put(update)
        return Response(status_code=status.HTTP_200_OK)
    except Exception as e:
        logger.error(f"Error handling webhook update: {e}")
        return Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=str(e))

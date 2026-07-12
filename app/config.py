import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    telegram_bot_token: str = Field(default="mock_token", validation_alias="TELEGRAM_BOT_TOKEN")
    mongodb_uri: str = Field(default="mongodb://localhost:27017", validation_alias="MONGODB_URI")
    db_name: str = Field(default="eliteforce_db", validation_alias="DB_NAME")
    gemini_api_key: str = Field(default="mock_key", validation_alias="GEMINI_API_KEY")
    mcp_webhook_url: str = Field(
        default="https://islansourav.app.n8n.cloud/webhook/6aafb5a3-493b-4334-b616-af3a1939b58c/webhook",
        validation_alias="MCP_WEBHOOK_URL"
    )
    webhook_url: str = Field(default="", validation_alias="WEBHOOK_URL")
    admin_ids: str = Field(default="6427121076", validation_alias="ADMIN_IDS")
    port: int = Field(default=8000)
    host: str = Field(default="0.0.0.0")

settings = Settings()

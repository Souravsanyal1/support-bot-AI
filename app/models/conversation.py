from pydantic import BaseModel, Field
from typing import List
from datetime import datetime

class MessageModel(BaseModel):
    role: str  # 'user' or 'assistant'
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp.isoformat() if isinstance(self.timestamp, datetime) else self.timestamp
        }

class ConversationModel(BaseModel):
    telegram_id: int
    messages: List[MessageModel] = Field(default_factory=list)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

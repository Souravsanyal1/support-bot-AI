from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from datetime import datetime

class UserModel(BaseModel):
    telegram_id: int
    username: Optional[str] = None
    language: Optional[str] = None  # 'en', 'bn', 'ru'
    preferences: Dict[str, Any] = Field(default_factory=dict)
    feedback: List[Dict[str, Any]] = Field(default_factory=list)
    issue_status: str = "open"
    content_flag: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return self.model_dump()

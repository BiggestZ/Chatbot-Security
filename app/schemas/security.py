from pydantic import BaseModel
from datetime import datetime

class SecurityEvent(BaseModel):
    user_id: str
    risk_score: int
    attack_type: str
    blocked: bool
    timestamp: datetime
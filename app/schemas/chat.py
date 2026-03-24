from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    user_id: str
    message: str = Field(min_length=1, max_length=2000)

class ChatResponse(BaseModel):
    response: str
    risk_score: int
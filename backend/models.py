from pydantic import BaseModel
from typing import List, Optional

class ToxicMatch(BaseModel):
    ingredient: str
    toxicity_type: Optional[str]
    classification: Optional[str]
    side_effects: Optional[str]
    source: Optional[str]
    url: Optional[str]
    score: Optional[float]

class AskRequest(BaseModel):
    query: str
    ingredients: List[str]

class AskResponse(BaseModel):
    summary: str
    details: List[ToxicMatch]

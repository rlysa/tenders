from pydantic import BaseModel
from datetime import datetime


class RunHistorySchema(BaseModel):
    id: int
    template_id: int
    template_name: str
    start_at: datetime
    end_at: datetime
    found: int
    relevant: int
    cost: float

    class Config:
        from_attributes = True
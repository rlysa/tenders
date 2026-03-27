from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class TemplateBase(BaseModel):
    name: str
    url: str

class TemplateResponse(TemplateBase):
    id: int
    status: Optional[str]
    last_scan_date: Optional[datetime]
    last_run_cost: Optional[float] = 0.0
    run_cost: Optional[float] = 0.0
    start_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class TemplateUpdate(BaseModel):
    name: Optional[str] = None
    url: Optional[str] = None
    user_id: Optional[int] = None
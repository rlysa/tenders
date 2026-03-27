from pydantic import BaseModel
from typing import Optional, Union
from datetime import datetime

class TenderResponse(BaseModel):
    id: int
    url: str
    name: Optional[str]
    customer: Optional[str]
    cost: Optional[Union[str, float, int]]
    status: str
    extract_at: Optional[datetime]
    doc_site: Optional[bool]

    class Config:
        from_attributes = True

class StatusUpdate(BaseModel):
    status: str
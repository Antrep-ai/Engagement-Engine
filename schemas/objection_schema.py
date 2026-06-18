from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class ObjectionCreate(BaseModel):
    campaign_id: str = Field(..., description="The campaign ID (string identifier)", examples=["camp_001"])
    recipient_id: str = Field(..., description="The recipient ID (string identifier)", examples=["rec_001"])
    objection_text: str = Field(..., description="Exact feedback / objection text from the investor", examples=["Our ticket size starts at $5M, this looks too small for us."])
    objection_type: Optional[str] = Field(None, description="The category of objection (ticket_size, timing, valuation, etc.)", examples=["ticket_size"])
    user_id: Optional[str] = Field(None, description="The banker/user ID logging this objection", examples=["banker_alice"])

class ObjectionResponse(BaseModel):
    id: int
    campaign_id: int
    recipient_id: int
    objection_text: str
    objection_type: Optional[str]
    suggested_response: Optional[str]
    status: str
    investor_id: Optional[str]
    user_id: Optional[str]
    deal_id: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class ObjectionSuggest(BaseModel):
    objection_type: str = Field(..., description="Type of objection", examples=["ticket_size"])
    suggested_response: str

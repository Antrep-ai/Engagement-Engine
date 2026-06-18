from pydantic import BaseModel
from typing import Dict, Any, Optional

class WebhookPayload(BaseModel):
    event_type: str # open, click, reply, bounce, unsubscribe
    provider_message_id: str
    timestamp: Optional[str] = None
    recipient_email: Optional[str] = None
    raw_data: Optional[Dict[str, Any]] = None

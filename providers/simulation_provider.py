from .base_email_provider import BaseEmailProvider
from typing import Dict, Any, Optional
import uuid

class SimulationEmailProvider(BaseEmailProvider):
    
    def send_email(self, to_email: str, subject: str, html_body: str, text_body: str, attachments: Optional[list] = None, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Simulate sending an email.
        """
        sim_id = f"sim_{uuid.uuid4().hex}"
        return {
            "provider": self.get_provider_name(),
            "provider_message_id": sim_id,
            "status": "sent"
        }

    def get_provider_name(self) -> str:
        return "simulation"

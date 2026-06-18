from .base_whatsapp_provider import BaseWhatsAppProvider
from typing import Dict, Any, Optional
import uuid

class WhatsAppSimulationProvider(BaseWhatsAppProvider):

    def send_message(
        self,
        to_phone: str,
        body: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Simulate sending a WhatsApp message.
        """
        clean_phone = to_phone.replace("whatsapp:", "").replace("+", "").strip()
        sim_id = f"sim_wa_{uuid.uuid4().hex}"
        return {
            "success": True,
            "provider": self.get_provider_name(),
            "provider_message_id": sim_id,
            "status": "sent",
            "to_phone": clean_phone,
        }

    def get_provider_name(self) -> str:
        return "simulation"

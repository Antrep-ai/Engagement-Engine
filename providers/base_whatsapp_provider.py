from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class BaseWhatsAppProvider(ABC):

    @abstractmethod
    def send_message(
        self,
        to_phone: str,
        body: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Send a WhatsApp message. Returns:
        {
            "success": bool,
            "provider": str,
            "provider_message_id": str | None,
            "status": "sent" | "failed",
            "to_phone": str,
            "error": str   # only on failure
        }
        """
        pass

    @abstractmethod
    def get_provider_name(self) -> str:
        pass

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class BaseEmailProvider(ABC):
    
    @abstractmethod
    def send_email(self, to_email: str, subject: str, html_body: str, text_body: str, attachments: Optional[list] = None, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Send an email and return a dictionary with provider info and message ID.
        Expected return format:
        {
            "provider": "provider_name",
            "provider_message_id": "unique_message_id",
            "status": "sent|failed"
        }
        """
        pass

    @abstractmethod
    def get_provider_name(self) -> str:
        """Returns the name of the provider."""
        pass

from .base_email_provider import BaseEmailProvider
from typing import Dict, Any, Optional

class MicrosoftGraphProvider(BaseEmailProvider):
    
    def send_email(self, to_email: str, subject: str, html_body: str, text_body: str, attachments: Optional[list] = None, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        # TODO: Implement Microsoft Graph API integration here
        pass

    def get_provider_name(self) -> str:
        return "microsoft_graph"

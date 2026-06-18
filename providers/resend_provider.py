import resend
from typing import Dict, Any, Optional
from .base_email_provider import BaseEmailProvider
from config import settings


class ResendProvider(BaseEmailProvider):

    def __init__(self):
        if not settings.RESEND_API_KEY:
            raise ValueError("RESEND_API_KEY is missing in .env file")
        resend.api_key = settings.RESEND_API_KEY
        self.from_email = settings.RESEND_FROM_EMAIL
        self.from_name = settings.RESEND_FROM_NAME

    def send_email(
        self,
        to_email: str,
        subject: str,
        html_body: str,
        text_body: str,
        attachments: Optional[list] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:

        if not to_email:
            raise ValueError("to_email is required")
        if not subject:
            raise ValueError("subject is required")

        try:
            params = {
                "from": f"{self.from_name} <{self.from_email}>",
                "to": [to_email],
                "subject": subject,
                "html": html_body or text_body,
                "text": text_body or html_body,
            }
            if settings.RESEND_REPLY_TO:
                params["reply_to"] = settings.RESEND_REPLY_TO

            response = resend.Emails.send(params)

            # SDK may return object or dict depending on version
            if hasattr(response, "get"):
                msg_id = response.get("id", "")
            else:
                msg_id = getattr(response, "id", str(__import__("uuid").uuid4()))

            return {
                "success": True,
                "provider": self.get_provider_name(),
                "provider_message_id": msg_id,
                "status": "sent",
                "to_email": to_email,
                "subject": subject,
            }

        except Exception as error:
            return {
                "success": False,
                "provider": self.get_provider_name(),
                "provider_message_id": None,
                "status": "failed",
                "error": str(error),
                "to_email": to_email,
                "subject": subject,
            }

    def get_provider_name(self) -> str:
        return "resend"

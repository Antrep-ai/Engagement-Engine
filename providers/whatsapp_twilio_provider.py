from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from typing import Dict, Any, Optional
from .base_whatsapp_provider import BaseWhatsAppProvider
from config import settings


class WhatsAppTwilioProvider(BaseWhatsAppProvider):

    def __init__(self):
        if not settings.TWILIO_ACCOUNT_SID:
            raise ValueError("TWILIO_ACCOUNT_SID is missing in .env file")
        if not settings.TWILIO_AUTH_TOKEN:
            raise ValueError("TWILIO_AUTH_TOKEN is missing in .env file")
        if not settings.TWILIO_WHATSAPP_FROM:
            raise ValueError("TWILIO_WHATSAPP_FROM is missing in .env file")

        self.client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        # Must be in the format "whatsapp:+14155238886"
        from_number = settings.TWILIO_WHATSAPP_FROM
        self.from_number = from_number if from_number.startswith("whatsapp:") else f"whatsapp:{from_number}"

    def send_message(
        self,
        to_phone: str,
        body: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        if not to_phone:
            raise ValueError("to_phone is required")
        if not body:
            raise ValueError("body is required")

        # Normalise: strip existing prefix then re-apply
        clean = to_phone.replace("whatsapp:", "").strip()
        to_number = f"whatsapp:{clean}"

        try:
            message = self.client.messages.create(
                from_=self.from_number,
                to=to_number,
                body=body
            )
            return {
                "success": True,
                "provider": self.get_provider_name(),
                "provider_message_id": message.sid,
                "status": message.status,   # "queued" initially, updated via webhook
                "to_phone": clean,
            }
        except TwilioRestException as error:
            return {
                "success": False,
                "provider": self.get_provider_name(),
                "provider_message_id": None,
                "status": "failed",
                "to_phone": clean,
                "error": str(error),
            }
        except Exception as error:
            return {
                "success": False,
                "provider": self.get_provider_name(),
                "provider_message_id": None,
                "status": "failed",
                "to_phone": clean,
                "error": str(error),
            }

    def get_provider_name(self) -> str:
        return "whatsapp_twilio"

import requests
from typing import Dict, Any, Optional
from .base_whatsapp_provider import BaseWhatsAppProvider
from config import settings

class WhatsAppInteraktProvider(BaseWhatsAppProvider):

    def __init__(self):
        if not settings.INTERAKT_API_KEY:
            raise ValueError("INTERAKT_API_KEY is missing in .env file")
        self.api_key = settings.INTERAKT_API_KEY
        # Interakt Public API endpoint for sending template messages
        self.url = "https://api.interakt.ai/v1/public/message/"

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

        # Normalise phone number: strip prefix/plus/spaces
        clean_phone = to_phone.replace("whatsapp:", "").replace("+", "").strip()
        
        # Interakt API expects countryCode and phoneNumber separately.
        # We can extract the country code: assume the first 2 digits are the country code for 12 digit numbers, 
        # or parse dynamically. A safe default for typical Indian numbers (91) or US numbers (1).
        if len(clean_phone) >= 12:
            country_code = clean_phone[:2]
            phone_number = clean_phone[2:]
        elif len(clean_phone) == 11 and clean_phone.startswith("1"):
            country_code = "1"
            phone_number = clean_phone[1:]
        else:
            # Fallback/default to 91 (India) if it's 10 digits, or assume country code is prepended
            if len(clean_phone) == 10:
                country_code = "91"
                phone_number = clean_phone
            else:
                country_code = "91"  # default
                phone_number = clean_phone

        headers = {
            "Authorization": f"Basic {self.api_key}",
            "Content-Type": "application/json"
        }

        # Extract template details from metadata if provided, otherwise fallback
        meta_dict = metadata or {}
        template_name = meta_dict.get("template_name") or "campaign_outreach"
        language_code = meta_dict.get("template_language_code") or "en"
        
        # Body values are either passed in metadata, or we pass the fully rendered body 
        # as a single variable value for a template designed with a single {{1}} placeholder.
        body_values = meta_dict.get("template_values") or meta_dict.get("bodyValues")
        if not body_values:
            body_values = [body]

        header_values = meta_dict.get("headerValues") or meta_dict.get("header_values")
        button_values = meta_dict.get("buttonValues") or meta_dict.get("button_values")

        payload: Dict[str, Any] = {
            "countryCode": country_code,
            "phoneNumber": phone_number,
            "type": "Template",
            "template": {
                "name": template_name,
                "languageCode": language_code,
                "bodyValues": body_values
            }
        }

        if header_values:
            payload["template"]["headerValues"] = header_values
        if button_values:
            payload["template"]["buttonValues"] = button_values

        # If we have a message ID to track, we can pass it as callbackData or metadata
        message_id = meta_dict.get("message_id")
        if message_id:
            payload["callbackData"] = message_id

        try:
            response = requests.post(self.url, json=payload, headers=headers, timeout=10)
            res_data = response.json()
            
            if response.status_code == 200 and res_data.get("result") is True:
                return {
                    "success": True,
                    "provider": self.get_provider_name(),
                    "provider_message_id": res_data.get("id"),
                    "status": "queued",
                    "to_phone": clean_phone,
                }
            
            return {
                "success": False,
                "provider": self.get_provider_name(),
                "provider_message_id": None,
                "status": "failed",
                "to_phone": clean_phone,
                "error": res_data.get("message") or str(res_data),
            }
        except Exception as error:
            return {
                "success": False,
                "provider": self.get_provider_name(),
                "provider_message_id": None,
                "status": "failed",
                "to_phone": clean_phone,
                "error": str(error),
            }

    def get_provider_name(self) -> str:
        return "whatsapp_interakt"

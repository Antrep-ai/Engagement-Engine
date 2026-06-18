from typing import Dict, Any, Optional
from sendgrid import SendGridAPIClient
from python_http_client.exceptions import HTTPError
from .base_email_provider import BaseEmailProvider
from config import settings

class SendGridProvider(BaseEmailProvider):

    def __init__(self):
        # We can directly use the settings object which already loaded the .env file!
        self.api_key = settings.SENDGRID_API_KEY
        self.from_email = getattr(settings, "SENDGRID_FROM_EMAIL", "2301050129@kluniversity.in")
        self.from_name = getattr(settings, "SENDGRID_FROM_NAME", "ANTREP")

        if not self.api_key:
            raise ValueError("SENDGRID_API_KEY is missing in .env file")

        self.client = SendGridAPIClient(self.api_key)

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

        if not html_body and not text_body:
            raise ValueError("Either html_body or text_body is required")

        payload = {
            "personalizations": [
                {
                    "to": [
                        {
                            "email": to_email
                        }
                    ],
                    "subject": subject
                }
            ],
            "from": {
                "email": self.from_email,
                "name": self.from_name
            },
            "content": []
        }

        if text_body:
            payload["content"].append({
                "type": "text/plain",
                "value": text_body
            })

        if html_body:
            payload["content"].append({
                "type": "text/html",
                "value": html_body
            })

        if metadata:
            payload["personalizations"][0]["custom_args"] = {
                str(key): str(value)
                for key, value in metadata.items()
            }

        try:
            response = self.client.client.mail.send.post(request_body=payload)

            return {
                "success": response.status_code == 202,
                "provider": self.get_provider_name(),
                "status_code": response.status_code,
                "message": "Email accepted by SendGrid" if response.status_code == 202 else "Email request completed",
                "to_email": to_email,
                "subject": subject,
                "headers": dict(response.headers) if response.headers else {}
            }

        except HTTPError as error:
            return {
                "success": False,
                "provider": self.get_provider_name(),
                "status_code": getattr(error, "status_code", None),
                "message": "SendGrid HTTP error",
                "error": str(error),
                "to_email": to_email,
                "subject": subject
            }

        except Exception as error:
            return {
                "success": False,
                "provider": self.get_provider_name(),
                "status_code": None,
                "message": "Unexpected SendGrid error",
                "error": str(error),
                "to_email": to_email,
                "subject": subject
            }

    def get_provider_name(self) -> str:
        return "sendgrid"

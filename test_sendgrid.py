from providers.sendgrid_provider import SendGridProvider


provider = SendGridProvider()

result = provider.send_email(
    to_email="your_test_receiver@example.com",
    subject="Test Email from Engagement Engine",
    html_body="<h2>Hello</h2><p>This email was sent using SendGrid.</p>",
    text_body="Hello. This email was sent using SendGrid.",
    metadata={
        "campaign_id": "camp_001",
        "recipient_id": "rec_001"
    }
)

print(result)
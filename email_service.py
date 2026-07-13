import httpx
from config import settings

async def send_email_async(subject: str, email_to: str, body: str):
    """
    Sends an email using the Resend HTTP API.
    This works on Render's free tier because it uses port 443 (HTTPs) instead of SMTP ports.
    """
    url = "https://api.resend.com/emails"
    headers = {
        "Authorization": f"Bearer {settings.RESEND_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "from": settings.MAIL_FROM,
        "to": [email_to],
        "subject": subject,
        "html": body
    }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, headers=headers, json=data)
            
            # Raise an error if the HTTP request returned an unsuccessful status code
            response.raise_for_status()
            
            print(f"Email successfully sent to {email_to}")
            return True
        except httpx.HTTPStatusError as exc:
            print(f"HTTP error sending email to {email_to}: {exc.response.text}")
            return False
        except Exception as e:
            print(f"Error sending email to {email_to}: {e}")
            return False

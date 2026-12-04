"""Optional owner email notification through a configured Gmail app password."""

import os
import smtplib
from email.message import EmailMessage


def send_owner_email(subject: str, body: str) -> bool:
    settings = {
        "GMAIL_ADDRESS": os.getenv("GMAIL_ADDRESS", "").strip(),
        "GMAIL_APP_PASSWORD": os.getenv("GMAIL_APP_PASSWORD", "").strip(),
        "OWNER_EMAIL": os.getenv("OWNER_EMAIL", "").strip(),
    }
    if not any(settings.values()):
        return False
    missing = [key for key, value in settings.items() if not value]
    if missing:
        raise ValueError(f"Email notifications are partially configured; set: {', '.join(missing)}")

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings["GMAIL_ADDRESS"]
    message["To"] = settings["OWNER_EMAIL"]
    message.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server:
        server.login(settings["GMAIL_ADDRESS"], settings["GMAIL_APP_PASSWORD"])
        server.send_message(message)
    return True

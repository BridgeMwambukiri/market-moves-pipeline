import os
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path

from dotenv import load_dotenv

DIGEST_DIR = Path("digests")
FOOTER = "\n\nYou're receiving this because you joined the pilot. Reply \"stop\" and I'll remove you.\n"


def parse_recipients(raw: str) -> list:
    """'a@x.com, b@y.com,' -> ['a@x.com', 'b@y.com']"""
    return [r.strip() for r in raw.split(",") if r.strip()]


def latest_digest(folder: Path = DIGEST_DIR) -> Path:
    """The newest digest file (the date in the name sorts correctly)."""
    return max(folder.glob("digest_*.txt"))


def build_message(subject: str, body: str, sender: str, recipient: str) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"Market Moves Digest <{sender}>"
    msg["To"] = recipient
    msg.set_content(body)
    return msg


def send_all(messages: list, user: str, password: str, host: str = "smtp.gmail.com", port: int = 465) -> None:
    """Log in once, then send each message."""
    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(host, port, context=context) as server:
        server.login(user, password)
        for msg in messages:
            server.send_message(msg)


if __name__ == "__main__":
    load_dotenv()
    user = os.environ["DIGEST_EMAIL_USER"]
    password = os.environ["DIGEST_EMAIL_APP_PASSWORD"]
    recipients = parse_recipients(os.environ["DIGEST_RECIPIENTS"])

    path = latest_digest()
    text = path.read_text()
    subject = text.splitlines()[0]
    body = text + FOOTER

    messages = [build_message(subject, body, user, r) for r in recipients]
    send_all(messages, user, password)
    print(f"Sent {path.name} to {len(recipients)} recipient(s)")

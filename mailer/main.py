import os
import smtplib
from email.mime.text import MIMEText
from fastapi import FastAPI
from pydantic import BaseModel, EmailStr
from typing import Optional

app = FastAPI(title="Mailer Service")

class NotePayload(BaseModel):
    id: str
    description: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

class SendNoteRequest(BaseModel):
    to_email: EmailStr
    event: str
    note: NotePayload

@app.get("/health")
def health():
    return {"status": "OK"}

def _send_smtp(to_email: str, subject: str, body: str) -> None:
    host = os.getenv("SMTP_HOST") or ""
    port = int(os.getenv("SMTP_PORT") or 0) if os.getenv("SMTP_PORT") else 0
    user = os.getenv("SMTP_USER") or ""
    pwd  = os.getenv("SMTP_PASS") or ""
    from_email = os.getenv("SMTP_FROM") or user or "notes@local"

    if not host or not port:
        print(f"[mailer] (NO SMTP) To={to_email} Subject={subject}\n{body}")
        return

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = from_email
    msg["To"] = to_email

    with smtplib.SMTP(host, port, timeout=2) as s:
        if os.getenv("SMTP_STARTTLS", "1") == "1":
            s.starttls()
        if user and pwd:
            s.login(user, pwd)
        s.send_message(msg)

@app.post("/send-note")
def send_note(req: SendNoteRequest):
    subject = f"Note {req.event}"
    body = f"Description: {req.note.description}\n"
    _send_smtp(req.to_email, subject, body)
    return {"status": "sent"}

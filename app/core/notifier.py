import json
import os
import threading
import urllib.request

from app.core.models import Note


class NotesMailerNotifier:
    def __init__(self):
        self.url = os.getenv("MAILER_NOTIFY_URL")
        self.to_email = os.getenv("NOTIFY_EMAIL")
        self.timeout_s = float(os.getenv("MAILER_TIMEOUT_S", "0.4"))

    def _post(self, payload: dict) -> None:
        if not self.url or not self.to_email:
            return
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                resp.read()
        except Exception as e:
            print(f"[notifier] mailer call failed: {e}")

    def _fire_and_forget(self, payload: dict) -> None:
        threading.Thread(target=self._post, args=(payload,), daemon=True).start()

    def note_created(self, note: Note) -> None:
        self._fire_and_forget({
            "to_email": self.to_email,
            "event": "created",
            "note": {
                "id": note.id,
                "description": note.description,
                "created_at": note.created_at.isoformat(),
                "updated_at": note.updated_at.isoformat(),
            },
        })

    def note_updated(self, note: Note) -> None:
        self._fire_and_forget({
            "to_email": self.to_email,
            "event": "updated",
            "note": {
                "id": note.id,
                "description": note.description,
                "created_at": note.created_at.isoformat(),
                "updated_at": note.updated_at.isoformat(),
            },
        })

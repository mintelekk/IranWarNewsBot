from __future__ import annotations

from twilio.rest import Client


class WhatsAppSender:
    def __init__(
        self,
        account_sid: str,
        auth_token: str,
        from_number: str,
        dry_run: bool = True,
    ) -> None:
        self.from_number = from_number
        self.dry_run = dry_run
        self.client = Client(account_sid, auth_token) if account_sid and auth_token else None

    def send_message(self, to_number: str, body: str) -> str:
        if self.dry_run or not self.client:
            print(f"[DRY_RUN] Send to {to_number}: {body[:120]}")
            return "dry-run"

        response = self.client.messages.create(
            body=body,
            from_=self.from_number,
            to=to_number,
        )
        return str(response.sid)

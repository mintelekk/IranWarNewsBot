from __future__ import annotations

from dataclasses import dataclass

from .db import Database, Recipient
from .schedule_manager import ScheduleManager


@dataclass(frozen=True)
class CommandResponse:
    text: str
    reload_scheduler: bool = False


class CommandHandlers:
    def __init__(
        self,
        db: Database,
        schedule_manager: ScheduleManager,
        default_timezone: str,
    ) -> None:
        self.db = db
        self.schedule_manager = schedule_manager
        self.default_timezone = default_timezone

    def _recipient(self, phone_number: str) -> Recipient:
        return self.db.get_or_create_recipient(phone_number, self.default_timezone)

    def handle_help(self) -> CommandResponse:
        return CommandResponse(
            "Commands: help, show times, set times HH:MM,HH:MM, add time HH:MM, remove time HH:MM, set timezone Area/City, pause notifications, resume notifications"
        )

    def handle_show_times(self, phone_number: str) -> CommandResponse:
        recipient = self._recipient(phone_number)
        times = self.schedule_manager.show_times(recipient.id)
        if not times:
            return CommandResponse("No schedule set. Use: set times 09:00,14:00")
        return CommandResponse(
            f"Timezone: {recipient.timezone_name} | Times: {', '.join(times)}"
        )

    def handle_set_times(self, phone_number: str, times_csv: str) -> CommandResponse:
        recipient = self._recipient(phone_number)
        times = [item.strip() for item in times_csv.split(",") if item.strip()]
        result = self.schedule_manager.set_times(recipient.id, times)
        return CommandResponse(result.message, reload_scheduler=result.ok)

    def handle_add_time(self, phone_number: str, send_time: str) -> CommandResponse:
        recipient = self._recipient(phone_number)
        result = self.schedule_manager.add_time(recipient.id, send_time)
        return CommandResponse(result.message, reload_scheduler=result.ok)

    def handle_remove_time(self, phone_number: str, send_time: str) -> CommandResponse:
        recipient = self._recipient(phone_number)
        result = self.schedule_manager.remove_time(recipient.id, send_time)
        return CommandResponse(result.message, reload_scheduler=result.ok)

    def handle_set_timezone(self, phone_number: str, timezone_name: str) -> CommandResponse:
        recipient = self._recipient(phone_number)
        result = self.schedule_manager.validate_timezone(timezone_name.strip())
        if not result.ok:
            return CommandResponse(result.message)
        self.db.set_recipient_timezone(recipient.id, timezone_name.strip())
        return CommandResponse(f"Timezone updated to {timezone_name.strip()}", reload_scheduler=True)

    def handle_pause(self, phone_number: str) -> CommandResponse:
        recipient = self._recipient(phone_number)
        self.db.set_recipient_enabled(recipient.id, False)
        return CommandResponse("Notifications paused.", reload_scheduler=True)

    def handle_resume(self, phone_number: str) -> CommandResponse:
        recipient = self._recipient(phone_number)
        self.db.set_recipient_enabled(recipient.id, True)
        return CommandResponse("Notifications resumed.", reload_scheduler=True)

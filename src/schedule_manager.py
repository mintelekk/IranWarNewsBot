from __future__ import annotations

import re
from dataclasses import dataclass

import pytz

from .db import Database

_TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


@dataclass(frozen=True)
class ScheduleValidationResult:
    ok: bool
    message: str


class ScheduleManager:
    def __init__(self, db: Database) -> None:
        self.db = db

    @staticmethod
    def _validate_times(times: list[str]) -> ScheduleValidationResult:
        clean_times = [t.strip() for t in times if t.strip()]
        if len(clean_times) < 1 or len(clean_times) > 3:
            return ScheduleValidationResult(False, "You must set between 1 and 3 times.")

        if len(set(clean_times)) != len(clean_times):
            return ScheduleValidationResult(False, "Duplicate times are not allowed.")

        for value in clean_times:
            match = _TIME_PATTERN.match(value)
            if not match:
                return ScheduleValidationResult(False, f"Invalid time format: {value}")
            minute = int(match.group(2))
            if minute % 15 != 0:
                return ScheduleValidationResult(False, "Times must be in 15-minute intervals.")

        return ScheduleValidationResult(True, "ok")

    @staticmethod
    def validate_timezone(timezone_name: str) -> ScheduleValidationResult:
        if timezone_name not in pytz.all_timezones_set:
            return ScheduleValidationResult(False, "Invalid timezone. Use IANA timezone like Asia/Tehran.")
        return ScheduleValidationResult(True, "ok")

    def show_times(self, recipient_id: int) -> list[str]:
        rows = self.db.get_schedules(recipient_id)
        return [row.send_time for row in rows]

    def set_times(self, recipient_id: int, times: list[str]) -> ScheduleValidationResult:
        result = self._validate_times(times)
        if not result.ok:
            return result
        clean_times = sorted(t.strip() for t in times if t.strip())
        self.db.replace_schedules(recipient_id, clean_times)
        return ScheduleValidationResult(True, f"Schedule updated: {', '.join(clean_times)}")

    def add_time(self, recipient_id: int, send_time: str) -> ScheduleValidationResult:
        current = self.show_times(recipient_id)
        new_times = current + [send_time.strip()]
        result = self._validate_times(new_times)
        if not result.ok:
            return result
        self.db.add_schedule(recipient_id, send_time.strip())
        return ScheduleValidationResult(True, f"Added {send_time.strip()}")

    def remove_time(self, recipient_id: int, send_time: str) -> ScheduleValidationResult:
        current = self.show_times(recipient_id)
        if send_time.strip() not in current:
            return ScheduleValidationResult(False, "Time not found in schedule.")
        if len(current) == 1:
            return ScheduleValidationResult(False, "At least one time is required.")
        removed = self.db.remove_schedule(recipient_id, send_time.strip())
        if not removed:
            return ScheduleValidationResult(False, "Could not remove time.")
        return ScheduleValidationResult(True, f"Removed {send_time.strip()}")

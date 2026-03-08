from pathlib import Path

from src.db import Database
from src.schedule_manager import ScheduleManager


def test_set_times_valid(tmp_path: Path) -> None:
    db = Database(tmp_path / "bot.db")
    recipient = db.get_or_create_recipient("whatsapp:+10000000001", "UTC")
    manager = ScheduleManager(db)

    result = manager.set_times(recipient.id, ["09:00", "14:00"])
    assert result.ok
    assert manager.show_times(recipient.id) == ["09:00", "14:00"]


def test_reject_more_than_three_times(tmp_path: Path) -> None:
    db = Database(tmp_path / "bot.db")
    recipient = db.get_or_create_recipient("whatsapp:+10000000002", "UTC")
    manager = ScheduleManager(db)

    result = manager.set_times(recipient.id, ["08:00", "12:00", "16:00", "20:00"])
    assert not result.ok

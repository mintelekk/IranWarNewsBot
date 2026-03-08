from pathlib import Path

from src.command_handlers import CommandHandlers
from src.command_router import CommandRouter
from src.db import Database
from src.schedule_manager import ScheduleManager


def _router(tmp_path: Path) -> CommandRouter:
    db = Database(tmp_path / "bot.db")
    manager = ScheduleManager(db)
    handlers = CommandHandlers(db=db, schedule_manager=manager, default_timezone="UTC")
    return CommandRouter(handlers)


def test_set_times_command(tmp_path: Path) -> None:
    router = _router(tmp_path)
    response = router.route("whatsapp:+10000000003", "set times 09:00,14:00")
    assert "Schedule updated" in response.text
    assert response.reload_scheduler


def test_unknown_command(tmp_path: Path) -> None:
    router = _router(tmp_path)
    response = router.route("whatsapp:+10000000004", "hello")
    assert "Unknown command" in response.text

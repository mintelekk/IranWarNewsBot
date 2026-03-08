from __future__ import annotations

from .command_handlers import CommandHandlers, CommandResponse


class CommandRouter:
    def __init__(self, handlers: CommandHandlers) -> None:
        self.handlers = handlers

    def route(self, phone_number: str, text: str) -> CommandResponse:
        raw = (text or "").strip()
        lower = raw.lower()

        if lower == "help":
            return self.handlers.handle_help()
        if lower == "show times":
            return self.handlers.handle_show_times(phone_number)
        if lower.startswith("set times "):
            return self.handlers.handle_set_times(phone_number, raw[10:])
        if lower.startswith("add time "):
            return self.handlers.handle_add_time(phone_number, raw[9:].strip())
        if lower.startswith("remove time "):
            return self.handlers.handle_remove_time(phone_number, raw[12:].strip())
        if lower.startswith("set timezone "):
            return self.handlers.handle_set_timezone(phone_number, raw[13:].strip())
        if lower == "pause notifications":
            return self.handlers.handle_pause(phone_number)
        if lower == "resume notifications":
            return self.handlers.handle_resume(phone_number)

        return CommandResponse("Unknown command. Send 'help' to see available commands.")

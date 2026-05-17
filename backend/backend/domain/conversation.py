"""Mensaje y conversación: estructuras puras para el historial de chat."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Role = Literal["user", "assistant"]


@dataclass
class Message:
    role: Role
    text: str


@dataclass
class Conversation:
    messages: list[Message] = field(default_factory=list)

    def user_messages(self) -> list[Message]:
        return [m for m in self.messages if m.role == "user"]

    def last_user(self) -> Message | None:
        users = self.user_messages()
        return users[-1] if users else None

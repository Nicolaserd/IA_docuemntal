"""Routers HTTP — sin lógica de negocio, solo wiring entre schemas y servicios."""
from . import admin, chat, health

__all__ = ["admin", "chat", "health"]

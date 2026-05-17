"""Entidades de dominio puras: sin I/O, sin PyTorch, sin frameworks."""
from .chunk import Chunk
from .conversation import Conversation, Message
from .document import RawDocument

__all__ = ["Chunk", "Conversation", "Message", "RawDocument"]

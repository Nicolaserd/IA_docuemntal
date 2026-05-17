"""Capa ML: red neuronal y tokenizador (sin I/O, sin FastAPI)."""
from .dataset import ContrastivePairsDataset, collate
from .encoder import EncoderConfig, TextEncoder
from .losses import info_nce_loss
from .tokenizer import WordTokenizer, basic_tokenize, normalize

__all__ = [
    "ContrastivePairsDataset",
    "EncoderConfig",
    "TextEncoder",
    "WordTokenizer",
    "basic_tokenize",
    "collate",
    "info_nce_loss",
    "normalize",
]

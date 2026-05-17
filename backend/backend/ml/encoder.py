"""Encoder de texto en PyTorch (MHA + FFN + LN hechos a mano)."""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import torch
from torch import nn


@dataclass
class EncoderConfig:
    vocab_size: int
    max_seq_len: int = 192
    embedding_dim: int = 128
    num_layers: int = 2
    num_heads: int = 4
    feedforward_dim: int = 256
    dropout: float = 0.1
    projection_dim: int = 128
    pad_id: int = 0

    def to_dict(self) -> dict:
        return asdict(self)


class MultiHeadSelfAttention(nn.Module):
    def __init__(self, dim: int, num_heads: int, dropout: float):
        super().__init__()
        if dim % num_heads != 0:
            raise ValueError(f"embedding_dim ({dim}) no divisible entre num_heads ({num_heads})")
        self.num_heads = num_heads
        self.head_dim = dim // num_heads
        self.scale = 1.0 / math.sqrt(self.head_dim)
        self.qkv = nn.Linear(dim, 3 * dim)
        self.out = nn.Linear(dim, dim)
        self.attn_drop = nn.Dropout(dropout)
        self.proj_drop = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor, key_padding_mask: torch.Tensor) -> torch.Tensor:
        B, T, D = x.shape
        qkv = self.qkv(x).reshape(B, T, 3, self.num_heads, self.head_dim)
        qkv = qkv.permute(2, 0, 3, 1, 4)
        q, k, v = qkv[0], qkv[1], qkv[2]
        attn = (q @ k.transpose(-2, -1)) * self.scale
        mask = key_padding_mask[:, None, None, :]
        attn = attn.masked_fill(mask, float("-inf"))
        attn = attn.softmax(dim=-1)
        # filas totalmente enmascaradas → NaN; saneamos
        attn = torch.nan_to_num(attn, nan=0.0)
        attn = self.attn_drop(attn)
        out = attn @ v
        out = out.transpose(1, 2).contiguous().reshape(B, T, D)
        return self.proj_drop(self.out(out))


class EncoderBlock(nn.Module):
    def __init__(self, dim: int, num_heads: int, ff_dim: int, dropout: float):
        super().__init__()
        self.norm1 = nn.LayerNorm(dim)
        self.attn = MultiHeadSelfAttention(dim, num_heads, dropout)
        self.norm2 = nn.LayerNorm(dim)
        self.ff = nn.Sequential(
            nn.Linear(dim, ff_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(ff_dim, dim),
            nn.Dropout(dropout),
        )

    def forward(self, x: torch.Tensor, key_padding_mask: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.norm1(x), key_padding_mask)
        x = x + self.ff(self.norm2(x))
        return x


class TextEncoder(nn.Module):
    def __init__(self, config: EncoderConfig):
        super().__init__()
        self.config = config
        self.token_emb = nn.Embedding(config.vocab_size, config.embedding_dim, padding_idx=config.pad_id)
        self.pos_emb = nn.Embedding(config.max_seq_len, config.embedding_dim)
        self.input_drop = nn.Dropout(config.dropout)
        self.blocks = nn.ModuleList(
            [
                EncoderBlock(
                    dim=config.embedding_dim,
                    num_heads=config.num_heads,
                    ff_dim=config.feedforward_dim,
                    dropout=config.dropout,
                )
                for _ in range(config.num_layers)
            ]
        )
        self.norm = nn.LayerNorm(config.embedding_dim)
        self.projection = nn.Sequential(
            nn.Linear(config.embedding_dim, config.embedding_dim),
            nn.GELU(),
            nn.Linear(config.embedding_dim, config.projection_dim),
        )

    def forward(self, token_ids: torch.Tensor) -> torch.Tensor:
        B, T = token_ids.shape
        if T > self.config.max_seq_len:
            raise ValueError(f"secuencia ({T}) excede max_seq_len ({self.config.max_seq_len})")
        positions = torch.arange(T, device=token_ids.device).unsqueeze(0).expand(B, T)
        h = self.token_emb(token_ids) + self.pos_emb(positions)
        h = self.input_drop(h)
        pad_mask = token_ids.eq(self.config.pad_id)
        for block in self.blocks:
            h = block(h, pad_mask)
        h = self.norm(h)
        valid = (~pad_mask).unsqueeze(-1).float()
        denom = valid.sum(dim=1).clamp(min=1.0)
        pooled = (h * valid).sum(dim=1) / denom
        z = self.projection(pooled)
        return nn.functional.normalize(z, p=2, dim=-1)

    @torch.inference_mode()
    def encode(self, token_ids: torch.Tensor) -> torch.Tensor:
        self.eval()
        return self.forward(token_ids)

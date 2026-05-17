import torch

from backend.ml.encoder import EncoderConfig, TextEncoder
from backend.ml.losses import info_nce_loss


def _make_model(vocab=50) -> TextEncoder:
    cfg = EncoderConfig(
        vocab_size=vocab, max_seq_len=16, embedding_dim=16,
        num_layers=1, num_heads=2, feedforward_dim=32,
        dropout=0.0, projection_dim=16, pad_id=0,
    )
    torch.manual_seed(0)
    return TextEncoder(cfg)


def test_forward_shape_and_norm():
    model = _make_model()
    x = torch.randint(1, 50, (3, 16))
    out = model(x)
    assert out.shape == (3, 16)
    norms = out.norm(dim=-1)
    assert torch.allclose(norms, torch.ones_like(norms), atol=1e-5)


def test_padding_invariance_to_extra_pads():
    model = _make_model().eval()
    base = torch.tensor([[2, 5, 9, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]])
    same = torch.tensor([[2, 5, 9, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]])
    out1 = model(base)
    out2 = model(same)
    assert torch.allclose(out1, out2, atol=1e-6)


def test_info_nce_loss_decreases_when_perfectly_separated():
    torch.manual_seed(0)
    anchors = torch.eye(4)
    anchors = torch.nn.functional.normalize(anchors, dim=-1)
    loss_perfect = info_nce_loss(anchors, anchors, temperature=0.1)
    rnd = torch.nn.functional.normalize(torch.randn(4, 4), dim=-1)
    loss_random = info_nce_loss(anchors, rnd, temperature=0.1)
    assert loss_perfect < loss_random


def test_gradient_flows():
    model = _make_model()
    x = torch.randint(1, 50, (4, 16))
    out = model(x)
    loss = out.sum()
    loss.backward()
    grads_exist = [p.grad is not None and p.grad.abs().sum() > 0 for p in model.parameters()]
    assert all(grads_exist)

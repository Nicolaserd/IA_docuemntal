from backend.ml.tokenizer import WordTokenizer, basic_tokenize, normalize


def test_normalize_strips_accents_and_lowercases():
    assert normalize("Acción ÚNICA") == "accion unica"


def test_basic_tokenize_splits_punctuation():
    toks = basic_tokenize("Hola, ¿cómo estás?")
    assert "hola" in toks
    assert "," in toks
    assert "?" in toks
    assert "como" in toks


def test_fit_caps_vocab_size():
    corpus = ["una vez " * 100, "dos veces " * 100, "tres " * 100]
    tok = WordTokenizer(vocab_size=6).fit(corpus)
    assert len(tok) <= 6
    assert tok.pad_id == 0
    assert tok.unk_id == 1
    assert tok.cls_id == 2


def test_encode_pads_and_truncates():
    tok = WordTokenizer(vocab_size=50).fit(["hola mundo procedimiento universidad cundinamarca"])
    ids = tok.encode("hola universidad", max_len=8)
    assert len(ids) == 8
    assert ids[0] == tok.cls_id
    assert tok.pad_id in ids[-3:]


def test_unknown_words_get_unk_id():
    tok = WordTokenizer(vocab_size=10).fit(["procedimiento"])
    ids = tok.encode("xyzzy", max_len=4)
    assert tok.unk_id in ids


def test_state_roundtrip():
    tok = WordTokenizer(vocab_size=30).fit(["procedimiento rendicion cuentas universidad"])
    state = tok.to_state()
    loaded = WordTokenizer.from_state(state)
    assert loaded.id_to_token == tok.id_to_token
    assert loaded.encode("procedimiento", max_len=5) == tok.encode("procedimiento", max_len=5)

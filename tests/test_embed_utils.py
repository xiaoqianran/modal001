"""驱动仓库内 shared.embed_utils 真实函数。"""

import pytest

from shared.embed_utils import build_embed_request, extract_embedding_vector


def test_build_embed_request_single_and_list():
    a = build_embed_request("hello")
    assert a["inputs"] == ["hello"]
    assert a["model"] == "default"

    b = build_embed_request(["a", "b"], model="m")
    assert b["inputs"] == ["a", "b"]
    assert b["model"] == "m"


def test_build_embed_request_rejects_empty():
    with pytest.raises(ValueError):
        build_embed_request([])
    with pytest.raises(ValueError):
        build_embed_request("   ")


def test_extract_from_project_format():
    vec = extract_embedding_vector({"embeddings": [[0.1, 0.2, 0.3]], "dim": 3})
    assert vec == [0.1, 0.2, 0.3]


def test_extract_from_openai_format():
    vec = extract_embedding_vector({"data": [{"embedding": [1.0, 2.0]}]})
    assert vec == [1.0, 2.0]


def test_extract_from_tei_list():
    vec = extract_embedding_vector([[0.5, 0.6]])
    assert vec == [0.5, 0.6]


def test_extract_empty_raises():
    with pytest.raises(ValueError):
        extract_embedding_vector({"embeddings": []})

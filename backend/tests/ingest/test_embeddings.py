from types import SimpleNamespace

import pytest

from ingest.embeddings import embed_texts


class _FakeEmbeddings:
    def __init__(self, dimensions: int) -> None:
        self.dimensions = dimensions
        self.calls: list[list[str]] = []

    def create(self, *, model: str, input: list[str], dimensions: int):
        self.calls.append(list(input))
        assert model == "text-embedding-3-small"
        assert dimensions == 1536
        data = [
            SimpleNamespace(index=index, embedding=[0.1] * self.dimensions)
            for index, _ in enumerate(input)
        ]
        return SimpleNamespace(data=data)


class _FakeClient:
    def __init__(self, dimensions: int = 1536) -> None:
        self.embeddings = _FakeEmbeddings(dimensions)


def test_embed_texts_batches_and_checks_dimensions() -> None:
    client = _FakeClient()
    vectors = embed_texts(["alpha", "beta", "gamma"], client=client, batch_size=2)
    assert len(vectors) == 3
    assert all(len(vector) == 1536 for vector in vectors)
    assert client.embeddings.calls == [["alpha", "beta"], ["gamma"]]


def test_embed_texts_rejects_wrong_dimensions() -> None:
    client = _FakeClient(dimensions=8)
    with pytest.raises(ValueError, match="1536-d embedding"):
        embed_texts(["alpha"], client=client)

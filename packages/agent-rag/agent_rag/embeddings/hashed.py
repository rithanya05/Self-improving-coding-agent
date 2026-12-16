"""agent_rag/embeddings/hashed.py — offline hashed embeddings.

Deterministic local embedding: each identifier token is hashed into
one of 4096 dimensions, weighted by its IDF over the indexed corpus
(rare tokens such as a function name count far more than
`def`/`return`), counts L2-normalised. No model download, no
network, no API key — the vector store works fully offline, which
is the point: the stock Chroma default embedding tries to download
an ONNX model from HuggingFace and fails offline. Labelled
'hash-tfidf' wherever the embedding is reported.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter

from agent_core.models import CodeChunk

__all__ = ["tokens", "idf_weights", "HashEmbeddingFunction"]

_TOKEN_RE = re.compile(r"[a-zA-Z_][a-zA-Z0-9_]*")


def tokens(text: str) -> list[str]:
    """Identifier tokens, lowercased — the unit both indexes score on."""
    return _TOKEN_RE.findall(text.lower())


def idf_weights(chunks: list[CodeChunk]) -> dict[str, float]:
    """IDF per token over the corpus: rare tokens dominate."""
    n = max(len(chunks), 1)
    df: Counter = Counter()
    for c in chunks:
        for t in set(tokens(c.text)):
            df[t] += 1
    return {t: math.log(1 + n / (1 + d)) for t, d in df.items()}


class HashEmbeddingFunction:
    """Chroma-compatible embedding function (callable + config hooks)."""

    DIMS = 4096  # wide enough that hash collisions between unrelated
    # identifier tokens are negligible on repo-scale corpora

    def __init__(self, idf: dict | None = None):
        self.idf = idf or {}

    def _embed(self, docs: list[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for doc in docs:
            vec = [0.0] * self.DIMS
            for tok in tokens(doc):
                h = int(hashlib.md5(tok.encode()).hexdigest(), 16) % self.DIMS
                vec[h] += self.idf.get(tok, 1.0)
            norm = math.sqrt(sum(x * x for x in vec)) or 1.0
            out.append([x / norm for x in vec])
        return out

    def __call__(self, input: list[str]) -> list[list[float]]:
        return self._embed(input)

    def embed_query(self, input: list[str]) -> list[list[float]]:
        return self._embed(input)

    @staticmethod
    def name() -> str:
        # static so Chroma can call it on the class during registration
        return "hash-tfidf"

    def get_config(self) -> dict:
        return {"name": "hash-tfidf", "dims": self.DIMS}

    @staticmethod
    def build_from_config(config: dict) -> "HashEmbeddingFunction":
        return HashEmbeddingFunction()

    def is_legacy(self) -> bool:
        return False

    def default_space(self) -> str:
        return "cosine"  # embeddings are L2-normalised

    def supported_spaces(self) -> list:
        return ["cosine", "l2", "ip"]

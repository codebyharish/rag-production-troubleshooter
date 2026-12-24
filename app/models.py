"""Local models for search. They run on this PC, so searching costs nothing."""

from functools import lru_cache

from fastembed import TextEmbedding
from fastembed.rerank.cross_encoder import TextCrossEncoder

from app.config import ROOT

EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
EMBEDDING_SIZE = 384
RERANK_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"
# Downloaded on first use. The library's default is a temporary folder.
CACHE = str(ROOT / ".cache" / "models")


@lru_cache(maxsize=1)
def embedding_model() -> TextEmbedding:
    return TextEmbedding(EMBEDDING_MODEL, cache_dir=CACHE)


@lru_cache(maxsize=1)
def rerank_model() -> TextCrossEncoder:
    return TextCrossEncoder(RERANK_MODEL, cache_dir=CACHE)


def embed_passages(texts: list[str]) -> list[list[float]]:
    return [vector.tolist() for vector in embedding_model().passage_embed(texts)]


def embed_query(text: str) -> list[float]:
    return next(iter(embedding_model().query_embed(text))).tolist()


def rerank_scores(query: str, texts: list[str]) -> list[float]:
    return [float(score) for score in rerank_model().rerank(query, texts)]

import json
import logging
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional
import numpy as np
from config import get_settings

logger = logging.getLogger(__name__)


@dataclass
class KnowledgeChunk:
    chunk_id: str
    source_file: str
    heading: str
    text: str


class KnowledgeIndex:
    """FAISS-backed vector store with sentence-transformers and lexical fallback."""

    def __init__(self, chunks: List[KnowledgeChunk], embeddings: Optional[np.ndarray] = None, faiss_index: Any = None, embedder: Any = None, mode: str = "faiss"):
        self.chunks = chunks
        self.embeddings = embeddings
        self.faiss_index = faiss_index
        self.embedder = embedder
        self.mode = mode  # "faiss" | "lexical_fallback"

    def search(self, query: str, top_k: int = 4) -> List[Dict[str, Any]]:
        if not self.chunks:
            return []

        if self.mode == "faiss" and self.faiss_index is not None and self.embedder is not None:
            try:
                q_vec = self.embedder.encode([query], normalize_embeddings=True)
                q_vec = np.asarray(q_vec, dtype="float32")
                scores, indices = self.faiss_index.search(q_vec, min(top_k, len(self.chunks)))
                results = []
                for score, idx in zip(scores[0], indices[0]):
                    if 0 <= idx < len(self.chunks):
                        ch = self.chunks[idx]
                        results.append(
                            {
                                "chunk_id": ch.chunk_id,
                                "source": ch.source_file,
                                "heading": ch.heading,
                                "content": ch.text,
                                "score": round(float(score), 4),
                                "retrieval_mode": "faiss_sentence_transformer",
                            }
                        )
                return results
            except Exception as exc:
                logger.warning("FAISS search failed, falling back to lexical scoring: %s", exc)

        # Deterministic lexical fallback when offline or embedder unavailable
        q_tokens = set(re.findall(r"[a-z0-9]+", query.lower()))
        scored = []
        for ch in self.chunks:
            doc_tokens = set(re.findall(r"[a-z0-9]+", f"{ch.heading} {ch.text}".lower()))
            overlap = len(q_tokens & doc_tokens)
            score = overlap / max(1, len(q_tokens))
            scored.append((score, ch))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {
                "chunk_id": ch.chunk_id,
                "source": ch.source_file,
                "heading": ch.heading,
                "content": ch.text,
                "score": round(float(score), 4),
                "retrieval_mode": "lexical_fallback",
            }
            for score, ch in scored[:top_k]
        ]


def load_and_chunk_documents(kb_dir: Path, chunk_size: int = 550, overlap: int = 90) -> List[KnowledgeChunk]:
    """Read markdown/text documents from knowledge_base/ and split into overlapping chunks."""
    chunks: List[KnowledgeChunk] = []
    if not kb_dir.exists():
        return chunks

    files = sorted(list(kb_dir.glob("*.md")) + list(kb_dir.glob("*.txt")))
    for file_path in files:
        raw_text = file_path.read_text(encoding="utf-8")
        # Split by markdown headings first so sections stay coherent
        sections = re.split(r"(?m)^(#{1,3}\s+.+)$", raw_text)
        current_heading = file_path.stem.replace("_", " ").title()
        buffer = ""

        def flush_buffer(heading: str, text: str, idx_offset: int) -> int:
            cleaned = text.strip()
            if not cleaned:
                return idx_offset
            start = 0
            while start < len(cleaned):
                end = min(len(cleaned), start + chunk_size)
                piece = cleaned[start:end].strip()
                if piece:
                    chunks.append(
                        KnowledgeChunk(
                            chunk_id=f"{file_path.stem}_{idx_offset}",
                            source_file=file_path.name,
                            heading=heading,
                            text=piece,
                        )
                    )
                    idx_offset += 1
                if end == len(cleaned):
                    break
                start = max(0, end - overlap)
            return idx_offset

        chunk_counter = 0
        for part in sections:
            if re.match(r"^#{1,3}\s+", part.strip()):
                chunk_counter = flush_buffer(current_heading, buffer, chunk_counter)
                current_heading = part.strip().lstrip("#").strip()
                buffer = ""
            else:
                buffer += "\n" + part
        flush_buffer(current_heading, buffer, chunk_counter)

    return chunks


_CACHED_INDEX: Optional[KnowledgeIndex] = None


def build_or_load_knowledge_index(force_rebuild: bool = False) -> KnowledgeIndex:
    """Ingest knowledge base documents into FAISS with sentence-transformers."""
    global _CACHED_INDEX
    if _CACHED_INDEX is not None and not force_rebuild:
        return _CACHED_INDEX

    settings = get_settings()
    kb_dir = Path(settings.knowledge_base_dir)
    index_dir = Path(settings.rag_index_dir)
    chunks = load_and_chunk_documents(kb_dir)

    if not chunks:
        _CACHED_INDEX = KnowledgeIndex(chunks=[], mode="lexical_fallback")
        return _CACHED_INDEX

    try:
        import faiss
        from sentence_transformers import SentenceTransformer

        embedder = SentenceTransformer(settings.rag_embedding_model)
        meta_path = index_dir / "chunks.json"
        faiss_path = index_dir / "index.faiss"

        if not force_rebuild and meta_path.exists() and faiss_path.exists():
            stored_meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if len(stored_meta) == len(chunks):
                index = faiss.read_index(str(faiss_path))
                _CACHED_INDEX = KnowledgeIndex(chunks=chunks, faiss_index=index, embedder=embedder, mode="faiss")
                logger.info("Loaded persisted FAISS index (%d chunks)", len(chunks))
                return _CACHED_INDEX

        texts = [f"{c.heading}\n{c.text}" for c in chunks]
        vectors = embedder.encode(texts, normalize_embeddings=True)
        vectors = np.asarray(vectors, dtype="float32")
        dim = vectors.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(vectors)

        index_dir.mkdir(parents=True, exist_ok=True)
        faiss.write_index(index, str(faiss_path))
        meta_path.write_text(json.dumps([asdict(c) for c in chunks], indent=2), encoding="utf-8")

        _CACHED_INDEX = KnowledgeIndex(chunks=chunks, embeddings=vectors, faiss_index=index, embedder=embedder, mode="faiss")
        logger.info("Built FAISS knowledge index with %d chunks", len(chunks))
        return _CACHED_INDEX
    except Exception as exc:
        logger.warning("Could not initialize FAISS/SentenceTransformer (%s); using lexical fallback.", exc)
        _CACHED_INDEX = KnowledgeIndex(chunks=chunks, mode="lexical_fallback")
        return _CACHED_INDEX

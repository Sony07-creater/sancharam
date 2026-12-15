from typing import Any, Dict, List
from rag.ingestion import build_or_load_knowledge_index


def retrieve_travel_knowledge(destination: str, interests: List[str], query_extra: str = "", top_k: int = 5) -> List[Dict[str, Any]]:
    """Retrieve factual destination tips, corridors, and safety context from the RAG index."""
    index = build_or_load_knowledge_index()
    interest_str = ", ".join(interests) if interests else "sightseeing, nature"
    query = f"{destination} travel attractions corridors {interest_str} budget transport safety {query_extra}".strip()
    return index.search(query, top_k=top_k)

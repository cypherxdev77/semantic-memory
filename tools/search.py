from typing import Any

from loguru import logger

from config import DEDUP_THRESHOLD, CONTRADICTION_THRESHOLD
from db import collection
from embedder import embed
from helpers import build_where, deserialize_meta, format_memory


def memory_search(args: dict) -> dict:
    query = args["query"].strip()
    limit = min(args.get("limit", 10), 50)
    recency_boost = args.get("recency_boost", True)
    include_graph = args.get("include_graph_neighbors", True)
    global_search = args.get("global", False)

    total = collection.count()
    if total == 0:
        return {"results": [], "graph_neighbors": [], "total_searched": 0}

    query_embedding = embed(query)

    if global_search:
        return _search_global(query_embedding, query, limit, recency_boost, total)

    return _search_project(
        query_embedding, args, limit, recency_boost, include_graph, total
    )


def _search_project(
    query_embedding: list[float],
    args: dict,
    limit: int,
    recency_boost: bool,
    include_graph: bool,
    total: int,
) -> dict:
    where = build_where(
        args.get("project") or None,
        args.get("type") or None,
        exclude_archived=True,
    )
    fetch_n = min(limit * 3, total, 50)
    kwargs: dict[str, Any] = {
        "query_embeddings": [query_embedding],
        "n_results": fetch_n,
        "include": ["documents", "metadatas", "distances"],
    }
    if where:
        kwargs["where"] = where

    res = collection.query(**kwargs)

    memories = []
    seen_ids: set[str] = set()
    for doc, meta, mem_id, dist in zip(
        res["documents"][0], res["metadatas"][0],
        res["ids"][0], res["distances"][0],
    ):
        memories.append(format_memory(doc, meta, mem_id, dist, recency_boost))
        seen_ids.add(mem_id)

    sort_key = "hybrid_score" if recency_boost else "semantic_score"
    memories.sort(key=lambda m: m.get(sort_key, 0), reverse=True)
    memories = memories[:limit]

    graph_neighbors = _fetch_graph_neighbors(memories, seen_ids) if include_graph else []

    scoring = "hybrid (semantic × importance × recency)" if recency_boost else "semantic only"
    return {
        "results": memories,
        "graph_neighbors": graph_neighbors,
        "total_searched": total,
        "scoring": scoring,
    }


def _search_global(
    query_embedding: list[float],
    query: str,
    limit: int,
    recency_boost: bool,
    total: int,
) -> dict:
    fetch_n = min(limit * 4, total, 100)
    where = build_where(None, None, exclude_archived=True)
    kwargs: dict[str, Any] = {
        "query_embeddings": [query_embedding],
        "n_results": fetch_n,
        "include": ["documents", "metadatas", "distances"],
    }
    if where:
        kwargs["where"] = where

    res = collection.query(**kwargs)
    all_memories: list[dict] = []
    for doc, meta, mem_id, dist in zip(
        res["documents"][0], res["metadatas"][0],
        res["ids"][0], res["distances"][0],
    ):
        all_memories.append(format_memory(doc, meta, mem_id, dist, recency_boost))

    sort_key = "hybrid_score" if recency_boost else "semantic_score"
    all_memories.sort(key=lambda m: m.get(sort_key, 0), reverse=True)

    by_project: dict[str, list[dict]] = {}
    for mem in all_memories[:limit]:
        proj = mem.get("project", "") or "(global)"
        by_project.setdefault(proj, []).append(mem)

    scoring = "hybrid (semantic × importance × recency)" if recency_boost else "semantic only"
    return {
        "global_search": True,
        "query": query,
        "results_by_project": by_project,
        "total_results": len(all_memories[:limit]),
        "total_searched": total,
        "scoring": scoring,
    }


def _fetch_graph_neighbors(memories: list[dict], seen_ids: set[str]) -> list[dict]:
    neighbor_ids: set[str] = set()
    for mem in memories[:5]:
        for rid in mem.get("related_ids", []):
            if rid not in seen_ids:
                neighbor_ids.add(rid)

    if not neighbor_ids:
        return []

    nb_res = collection.get(ids=list(neighbor_ids), include=["documents", "metadatas"])
    neighbors = []
    for doc, meta, mem_id in zip(nb_res["documents"], nb_res["metadatas"], nb_res["ids"]):
        m = deserialize_meta(meta)
        if not m.get("archived", False):
            neighbors.append(format_memory(doc, meta, mem_id))
    return neighbors


def find_similar(
    content_embedding: list[float],
    project: str,
    mem_type: str,
    threshold: float,
    n: int = 5,
    exclude_id: str | None = None,
) -> list[dict]:
    total = collection.count()
    if total == 0:
        return []

    where = build_where(project or None, mem_type or None, exclude_archived=True)
    fetch_n = min(n + 1, total)
    kwargs: dict[str, Any] = {
        "query_embeddings": [content_embedding],
        "n_results": fetch_n,
        "include": ["documents", "metadatas", "distances"],
    }
    if where:
        kwargs["where"] = where

    res = collection.query(**kwargs)
    candidates = []
    for doc, meta, mem_id, dist in zip(
        res["documents"][0], res["metadatas"][0],
        res["ids"][0], res["distances"][0],
    ):
        if exclude_id and mem_id == exclude_id:
            continue
        sim = 1 - dist
        if sim >= threshold:
            m = deserialize_meta(meta)
            candidates.append({
                "id": mem_id,
                "content": doc[:200] + ("..." if len(doc) > 200 else ""),
                "similarity": round(sim, 4),
                "type": m.get("type", ""),
                "project": m.get("project", ""),
                "importance": m.get("importance", 5),
            })
    return candidates


def detect_contradictions(
    content_embedding: list[float],
    project: str,
    mem_type: str,
) -> list[dict]:
    total = collection.count()
    if total == 0:
        return []

    where = build_where(project or None, mem_type or None, exclude_archived=True)
    fetch_n = min(10, total)
    kwargs: dict[str, Any] = {
        "query_embeddings": [content_embedding],
        "n_results": fetch_n,
        "include": ["documents", "metadatas", "distances"],
    }
    if where:
        kwargs["where"] = where

    res = collection.query(**kwargs)
    contradictions = []
    for doc, meta, mem_id, dist in zip(
        res["documents"][0], res["metadatas"][0],
        res["ids"][0], res["distances"][0],
    ):
        sim = 1 - dist
        if CONTRADICTION_THRESHOLD <= sim < DEDUP_THRESHOLD:
            m = deserialize_meta(meta)
            contradictions.append({
                "id": mem_id,
                "content": doc[:300] + ("..." if len(doc) > 300 else ""),
                "similarity": round(sim, 4),
                "type": m.get("type", ""),
                "project": m.get("project", ""),
                "importance": m.get("importance", 5),
                "warning": "Contenu similaire — possible contradiction ou mise à jour.",
            })
    return contradictions

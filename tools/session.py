from loguru import logger

from db import collection
from helpers import deserialize_meta, detect_project_from_cwd, format_memory
from tools.todos import get_open_todos


def memory_session_start(args: dict) -> dict:
    cwd = args.get("cwd", "").strip()
    project_hint = args.get("project_hint", "").strip()
    importance_threshold = args.get("importance_threshold", 7)
    project = project_hint or detect_project_from_cwd(cwd) or ""

    logger.info(f"session_start | cwd={cwd} | project={project or '(none)'}")

    if collection.count() == 0:
        return {
            "project_detected": project, "cwd": cwd,
            "high_importance_memories": [], "last_discussion": None,
            "global_preferences": [], "open_todos": [],
            "summary": "Mémoire vide — première session.",
        }

    high_importance = _get_high_importance(project, importance_threshold)
    last_discussion = _get_last_discussion(project)
    global_prefs = _get_global_memories(["preference", "user", "feedback"], limit=10)
    open_todos = get_open_todos(project or None, limit=20)

    urgent = [t for t in open_todos if t["priority"] == "urgent"]
    summary_parts = [f"Projet : {project}" if project else "Pas de projet détecté"]
    summary_parts.append(f"{len(high_importance)} souvenirs haute importance")
    if last_discussion:
        summary_parts.append("dernière discussion récupérée")
    summary_parts.append(f"{len(global_prefs)} préférences globales")
    if open_todos:
        summary_parts.append(
            f"{len(open_todos)} todo(s) ouvert(s)"
            + (f" dont {len(urgent)} urgent(s)" if urgent else "")
        )

    return {
        "project_detected": project,
        "cwd": cwd,
        "high_importance_memories": high_importance[:20],
        "last_discussion": last_discussion,
        "global_preferences": global_prefs,
        "open_todos": open_todos,
        "summary": " — ".join(summary_parts),
    }


def _get_high_importance(project: str, threshold: int) -> list[dict]:
    if not project:
        return []
    res = collection.get(
        where={"$and": [{"project": {"$eq": project}}, {"archived": {"$eq": False}}]},
        include=["documents", "metadatas"], limit=100,
    )
    memories = []
    for doc, meta, mem_id in zip(res["documents"], res["metadatas"], res["ids"]):
        m = deserialize_meta(meta)
        if m.get("importance", 0) >= threshold and m.get("type") not in ("todo", "intention"):
            memories.append(format_memory(doc, meta, mem_id))
    memories.sort(key=lambda x: x["importance"], reverse=True)
    return memories


def _get_last_discussion(project: str) -> dict | None:
    if collection.count() == 0:
        return None

    where: dict = {"$and": [{"type": {"$eq": "discussion"}}, {"archived": {"$eq": False}}]}
    if project:
        where = {"$and": [
            {"type": {"$eq": "discussion"}},
            {"project": {"$eq": project}},
            {"archived": {"$eq": False}},
        ]}

    res = collection.get(where=where, include=["documents", "metadatas"], limit=50)
    if not res["ids"] and project:
        res = collection.get(
            where={"$and": [{"type": {"$eq": "discussion"}}, {"archived": {"$eq": False}}]},
            include=["documents", "metadatas"], limit=50,
        )
    if not res["ids"]:
        return None

    discussions = []
    for doc, meta, mem_id in zip(res["documents"], res["metadatas"], res["ids"]):
        m = deserialize_meta(meta)
        discussions.append((m.get("updated_at", m.get("created_at", "")), doc, meta, mem_id))

    discussions.sort(key=lambda x: x[0], reverse=True)
    _, doc, meta, mem_id = discussions[0]
    return format_memory(doc, meta, mem_id)


def _get_global_memories(types: list[str], limit: int = 10) -> list[dict]:
    if collection.count() == 0:
        return []
    results = []
    for mem_type in types:
        res = collection.get(
            where={"$and": [
                {"type": {"$eq": mem_type}},
                {"project": {"$eq": ""}},
                {"archived": {"$eq": False}},
            ]},
            include=["documents", "metadatas"], limit=limit,
        )
        for doc, meta, mem_id in zip(res["documents"], res["metadatas"], res["ids"]):
            results.append(format_memory(doc, meta, mem_id))
    results.sort(key=lambda x: x["importance"], reverse=True)
    return results[:limit]

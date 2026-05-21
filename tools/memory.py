import uuid
from typing import Any

from loguru import logger

from config import DEDUP_THRESHOLD, MEMORY_TYPES
from db import collection
from embedder import embed
from llm_client import auto_tag
from helpers import build_where, deserialize_meta, format_memory, now_iso, serialize_meta
from tools.search import detect_contradictions, find_similar


def memory_store(args: dict) -> dict:
    content = args["content"].strip()
    if not content:
        raise ValueError("content vide")

    mem_type = args["type"]
    if mem_type not in MEMORY_TYPES:
        raise ValueError(f"type invalide : {mem_type}")

    project = args.get("project", "")
    force = args.get("force", False)
    threshold = float(args.get("dedup_threshold", DEDUP_THRESHOLD))
    do_auto_tag = args.get("auto_tag", True)

    content_embedding = embed(content)

    if not force:
        duplicates = find_similar(content_embedding, project, mem_type, threshold)
        if duplicates:
            return {
                "status": "duplicate_candidate",
                "message": (
                    f"{len(duplicates)} souvenir(s) très similaire(s). "
                    "Utiliser force=true pour insérer, ou memory_update."
                ),
                "similar": duplicates,
            }

    contradictions = detect_contradictions(content_embedding, project, mem_type)

    tags = args.get("tags", [])
    auto_tagged = False
    if not tags and do_auto_tag:
        tags = auto_tag(content, mem_type, project)
        auto_tagged = bool(tags)
        if auto_tagged:
            logger.debug(f"Auto-tags générés : {tags}")

    mem_id = str(uuid.uuid4())
    ts = now_iso()

    meta = serialize_meta({
        "type": mem_type,
        "project": project,
        "tags": tags,
        "importance": args.get("importance", 5),
        "created_at": ts,
        "updated_at": ts,
        "related_ids": [],
        "archived": False,
    })

    collection.add(
        ids=[mem_id],
        embeddings=[content_embedding],
        documents=[content],
        metadatas=[meta],
    )

    logger.info(
        f"Stored | id={mem_id[:8]} | type={mem_type} "
        f"| project={project or '(global)'} | importance={args.get('importance', 5)}"
    )

    result: dict[str, Any] = {
        "status": "stored",
        "id": mem_id,
        "type": mem_type,
        "project": project,
        "tags": tags,
        "auto_tagged": auto_tagged,
    }
    if contradictions:
        result["warnings"] = contradictions
        result["warning_message"] = (
            f"⚠ {len(contradictions)} souvenir(s) potentiellement contradictoire(s). "
            "Utiliser memory_link(relation_type='contradicts'/'supersedes') si nécessaire."
        )
    return result


def memory_get_project_context(args: dict) -> dict:
    project = args["project"].strip()
    limit = min(args.get("limit", 30), 100)

    if collection.count() == 0:
        return {"project": project, "memories": [], "count": 0}

    res = collection.get(
        where={"$and": [{"project": {"$eq": project}}, {"archived": {"$eq": False}}]},
        include=["documents", "metadatas"], limit=limit,
    )

    memories = [
        format_memory(doc, meta, mem_id)
        for doc, meta, mem_id in zip(res["documents"], res["metadatas"], res["ids"])
    ]
    memories.sort(key=lambda m: m.get("importance", 5), reverse=True)
    return {"project": project, "memories": memories, "count": len(memories)}


def memory_list(args: dict) -> dict:
    limit = min(args.get("limit", 50), 200)
    include_archived = args.get("include_archived", False)

    where = build_where(
        args.get("project") or None,
        args.get("type") or None,
        exclude_archived=not include_archived,
    )
    kwargs: dict[str, Any] = {"include": ["documents", "metadatas"], "limit": limit}
    if where:
        kwargs["where"] = where

    res = collection.get(**kwargs)
    memories = [
        format_memory(doc, meta, mem_id)
        for doc, meta, mem_id in zip(res["documents"], res["metadatas"], res["ids"])
    ]
    memories.sort(key=lambda m: m.get("importance", 5), reverse=True)
    return {"memories": memories, "count": len(memories)}


def memory_update(args: dict) -> dict:
    mem_id = args["id"]
    existing = collection.get(ids=[mem_id], include=["documents", "metadatas"])
    if not existing["ids"]:
        raise ValueError(f"Souvenir introuvable : {mem_id}")

    old_doc = existing["documents"][0]
    old_meta = deserialize_meta(existing["metadatas"][0])
    new_content = args.get("content", old_doc).strip() or old_doc
    new_meta = {
        **old_meta,
        "tags": args.get("tags", old_meta.get("tags", [])),
        "importance": args.get("importance", old_meta.get("importance", 5)),
        "updated_at": now_iso(),
    }

    collection.update(
        ids=[mem_id],
        embeddings=[embed(new_content)],
        documents=[new_content],
        metadatas=[serialize_meta(new_meta)],
    )
    logger.info(f"Updated | id={mem_id[:8]}")
    return {"status": "updated", "id": mem_id}


def memory_delete(args: dict) -> dict:
    mem_id = args["id"]
    if not collection.get(ids=[mem_id])["ids"]:
        raise ValueError(f"Souvenir introuvable : {mem_id}")
    collection.delete(ids=[mem_id])
    logger.info(f"Deleted | id={mem_id[:8]}")
    return {"status": "deleted", "id": mem_id}


def memory_stats() -> dict:
    total = collection.count()
    if total == 0:
        return {"total": 0, "active": 0, "by_project": {}, "by_type": {}, "archived": 0}

    res = collection.get(include=["metadatas"])
    by_project: dict[str, int] = {}
    by_type: dict[str, int] = {}
    last_activity: dict[str, str] = {}
    archived = 0

    for meta in res["metadatas"]:
        m = deserialize_meta(meta)
        proj = m.get("project", "") or "(global)"
        typ = m.get("type", "unknown")
        updated = m.get("updated_at", "")

        by_project[proj] = by_project.get(proj, 0) + 1
        by_type[typ] = by_type.get(typ, 0) + 1
        if updated and (proj not in last_activity or updated > last_activity[proj]):
            last_activity[proj] = updated
        if m.get("archived", False):
            archived += 1

    return {
        "total": total,
        "active": total - archived,
        "archived": archived,
        "by_project": dict(sorted(by_project.items(), key=lambda x: x[1], reverse=True)),
        "by_type": dict(sorted(by_type.items(), key=lambda x: x[1], reverse=True)),
        "last_activity": dict(sorted(last_activity.items(), key=lambda x: x[1], reverse=True)),
    }

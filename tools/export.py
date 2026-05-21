import uuid
from typing import Any

from loguru import logger

from db import collection
from embedder import embed
from helpers import build_where, deserialize_meta, now_iso, serialize_meta


def memory_export(args: dict) -> dict:
    project = args.get("project", "").strip()
    include_archived = args.get("include_archived", False)

    where = build_where(project or None, None, exclude_archived=not include_archived)
    kwargs: dict[str, Any] = {"include": ["documents", "metadatas"], "limit": 10000}
    if where:
        kwargs["where"] = where

    res = collection.get(**kwargs)
    memories = []
    for doc, meta, mem_id in zip(res["documents"], res["metadatas"], res["ids"]):
        m = deserialize_meta(meta)
        memories.append({"id": mem_id, "content": doc, **m})

    memories.sort(key=lambda m: m.get("created_at", ""))
    logger.info(f"Export | project={project or 'all'} | count={len(memories)}")
    return {
        "exported_at": now_iso(),
        "project_filter": project or "(all)",
        "count": len(memories),
        "memories": memories,
    }


def memory_import(args: dict) -> dict:
    data = args["data"]
    overwrite = args.get("overwrite", False)
    imported = skipped = errors = 0

    for item in data:
        try:
            mem_id = item.get("id", str(uuid.uuid4()))
            content = item.get("content", "").strip()
            if not content:
                errors += 1
                continue

            existing = collection.get(ids=[mem_id])
            if existing["ids"] and not overwrite:
                skipped += 1
                continue

            meta = serialize_meta({
                "type": item.get("type", "note"),
                "project": item.get("project", ""),
                "tags": item.get("tags", []),
                "importance": item.get("importance", 5),
                "created_at": item.get("created_at", now_iso()),
                "updated_at": item.get("updated_at", now_iso()),
                "related_ids": item.get("related_ids", []),
                "archived": item.get("archived", False),
            })

            if existing["ids"] and overwrite:
                collection.update(
                    ids=[mem_id], embeddings=[embed(content)],
                    documents=[content], metadatas=[meta],
                )
            else:
                collection.add(
                    ids=[mem_id], embeddings=[embed(content)],
                    documents=[content], metadatas=[meta],
                )
            imported += 1
        except Exception as e:
            logger.warning(f"Import item error: {e}")
            errors += 1

    logger.info(f"Import | imported={imported} skipped={skipped} errors={errors}")
    return {"status": "done", "imported": imported, "skipped": skipped, "errors": errors}

import json
import uuid

from loguru import logger

from db import collection
from embedder import embed
from llm_client import llm_chat
from helpers import build_where, deserialize_meta, now_iso, serialize_meta

_SYSTEM_PROMPT = "Consolidation mémoire sémantique. JSON uniquement, sans texte autour."

_JSON_SCHEMA = '{"consolidated":[{"content":"...","type":"...","importance":1-10,"tags":[],"source_ids":[]}],"contradictions":[{"ids":[],"description":"..."}],"summary":"..."}'


async def memory_consolidate(args: dict) -> dict:
    project = args["project"].strip()
    mem_type = args.get("type")
    dry_run = args.get("dry_run", False)

    logger.info(f"Consolidate | project={project} | type={mem_type or 'all'} | dry_run={dry_run}")

    if collection.count() == 0:
        return {"status": "empty", "project": project}

    memories = _load_memories(project, mem_type)
    if not memories:
        return {"status": "no_memories", "project": project}

    parsed = _call_llm(project, mem_type, memories)
    if "error" in parsed:
        return parsed

    if dry_run:
        return {
            "status": "dry_run",
            "project": project,
            "original_count": len(memories),
            "consolidated_count": len(parsed.get("consolidated", [])),
            "contradictions": parsed.get("contradictions", []),
            "summary": parsed.get("summary", ""),
            "result": parsed,
        }

    new_ids = _insert_consolidated(parsed, project, mem_type)
    _archive_originals([m["id"] for m in memories])

    logger.info(f"Consolidated | project={project} | archived={len(memories)} | new={len(new_ids)}")
    return {
        "status": "consolidated",
        "project": project,
        "original_count": len(memories),
        "archived_count": len(memories),
        "new_count": len(new_ids),
        "new_ids": new_ids,
        "contradictions": parsed.get("contradictions", []),
        "summary": parsed.get("summary", ""),
    }


_MAX_CONTENT_CHARS = 300  # tronque chaque souvenir pour rester sous le TPM


def _load_memories(project: str, mem_type: str | None) -> list[dict]:
    where = build_where(project, mem_type, exclude_archived=True)
    kwargs: dict = {"include": ["documents", "metadatas"], "limit": 200}
    if where:
        kwargs["where"] = where
    res = collection.get(**kwargs)
    if not res["ids"]:
        return []
    memories = []
    for doc, meta, mem_id in zip(res["documents"], res["metadatas"], res["ids"]):
        m = deserialize_meta(meta)
        truncated = doc[:_MAX_CONTENT_CHARS] + ("…" if len(doc) > _MAX_CONTENT_CHARS else "")
        memories.append({
            "id": mem_id, "content": truncated,
            "type": m.get("type", ""), "importance": m.get("importance", 5),
            "tags": m.get("tags", []), "created_at": m.get("created_at", ""),
        })
    return memories


def _call_llm(project: str, mem_type: str | None, memories: list[dict]) -> dict:
    memories_text = "\n\n".join(
        f"[{i+1}] id={m['id'][:8]} type={m['type']} importance={m['importance']}\n{m['content']}"
        for i, m in enumerate(memories)
    )
    user_prompt = (
        f"Projet:{project}{f' type:{mem_type}' if mem_type else ''}\n\n"
        f"{memories_text}\n\n"
        f"Format:{_JSON_SCHEMA}\n"
        "Fusionner redondants, conserver importance>=8 sans diluer, importance=max des sources."
    )
    llm_response = llm_chat(
        [{"role": "system", "content": _SYSTEM_PROMPT}, {"role": "user", "content": user_prompt}],
        max_tokens=6000,
    )
    try:
        start, end = llm_response.find("{"), llm_response.rfind("}") + 1
        return json.loads(llm_response[start:end])
    except (json.JSONDecodeError, ValueError) as e:
        logger.error(f"Parse consolidation response failed: {e}")
        return {"error": str(e), "status": "parse_error", "raw_response": llm_response[:500]}


def _insert_consolidated(parsed: dict, project: str, mem_type: str | None) -> list[str]:
    ts = now_iso()
    new_ids = []
    for item in parsed.get("consolidated", []):
        new_id = str(uuid.uuid4())
        source_ids = item.get("source_ids", [])
        meta = serialize_meta({
            "type": item.get("type", mem_type or "note"),
            "project": project,
            "tags": item.get("tags", []),
            "importance": item.get("importance", 5),
            "created_at": ts, "updated_at": ts,
            "related_ids": source_ids, "archived": False,
            "consolidated_from": json.dumps(source_ids),
        })
        collection.add(
            ids=[new_id],
            embeddings=[embed(item["content"])],
            documents=[item["content"]],
            metadatas=[meta],
        )
        new_ids.append(new_id)
    return new_ids


def _archive_originals(ids: list[str]) -> None:
    ts = now_iso()
    for orig_id in ids:
        orig = collection.get(ids=[orig_id], include=["metadatas"])
        if orig["ids"]:
            orig_meta = deserialize_meta(orig["metadatas"][0])
            orig_meta["archived"] = True
            orig_meta["updated_at"] = ts
            collection.update(ids=[orig_id], metadatas=[serialize_meta(orig_meta)])

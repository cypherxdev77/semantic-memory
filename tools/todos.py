"""
Gestion des todos et intentions.
project="" = todo personnel. project="nom" = todo lié à un projet.
"""

import uuid
from typing import Any

from loguru import logger

from config import TODO_STATUSES, TODO_PRIORITIES
from db import collection
from embedder import embed
from helpers import deserialize_meta, format_memory, now_iso, serialize_meta


def memory_todo_add(args: dict) -> dict:
    content = args["content"].strip()
    if not content:
        raise ValueError("content vide")

    project = args.get("project", "")
    due = args.get("due", "")
    priority = int(args.get("priority", 2))
    mem_type = args.get("type", "todo")

    if priority not in TODO_PRIORITIES:
        priority = 2
    if mem_type not in ("todo", "intention"):
        mem_type = "todo"

    mem_id = str(uuid.uuid4())
    ts = now_iso()
    scope = "personnel" if not project else f"projet:{project}"

    meta = serialize_meta({
        "type": mem_type,
        "project": project,
        "tags": args.get("tags", []),
        "importance": 9 if priority == 1 else (6 if priority == 2 else 4),
        "created_at": ts,
        "updated_at": ts,
        "related_ids": [],
        "archived": False,
        "todo_status": "open",
        "todo_priority": priority,
        "todo_due": due,
        "todo_scope": scope,
    })

    collection.add(
        ids=[mem_id],
        embeddings=[embed(content)],
        documents=[content],
        metadatas=[meta],
    )

    logger.info(
        f"Todo added | id={mem_id[:8]} | priority={TODO_PRIORITIES[priority]} "
        f"| scope={scope} | due={due or 'none'}"
    )
    return {
        "status": "added",
        "id": mem_id,
        "type": mem_type,
        "priority": TODO_PRIORITIES[priority],
        "scope": scope,
        "due": due or None,
    }


def memory_todo_list(args: dict) -> dict:
    project = args.get("project")
    status_filter = args.get("status", "open")
    personal_only = args.get("personal_only", False)
    limit = min(args.get("limit", 50), 200)

    if collection.count() == 0:
        return {"todos": [], "count": 0}

    res = collection.get(include=["documents", "metadatas"])

    todos = []
    for doc, meta, mem_id in zip(res["documents"], res["metadatas"], res["ids"]):
        m = deserialize_meta(meta)

        if m.get("type") not in ("todo", "intention"):
            continue
        if m.get("archived", False):
            continue
        if status_filter and m.get("todo_status", "open") != status_filter:
            continue
        if personal_only and m.get("project", "") != "":
            continue
        if project and m.get("project", "") != project:
            continue

        todos.append(_format_todo(doc, m, mem_id))

    todos.sort(key=lambda t: (t["priority_num"], t.get("due") or "9999"))
    return {"todos": todos[:limit], "count": len(todos)}


def memory_todo_done(args: dict) -> dict:
    return _set_todo_status(args["id"], "done")


def memory_todo_cancel(args: dict) -> dict:
    return _set_todo_status(args["id"], "cancelled")


def memory_todo_update(args: dict) -> dict:
    mem_id = args["id"]
    existing = collection.get(ids=[mem_id], include=["documents", "metadatas"])
    if not existing["ids"]:
        raise ValueError(f"Todo introuvable : {mem_id}")

    old_doc = existing["documents"][0]
    old_meta = deserialize_meta(existing["metadatas"][0])

    new_content = args.get("content", old_doc).strip() or old_doc
    priority = args.get("priority", old_meta.get("todo_priority", 2))
    if priority not in TODO_PRIORITIES:
        priority = 2

    new_meta = {
        **old_meta,
        "todo_priority": priority,
        "todo_due": args.get("due", old_meta.get("todo_due", "")),
        "importance": 9 if priority == 1 else (6 if priority == 2 else 4),
        "updated_at": now_iso(),
    }

    collection.update(
        ids=[mem_id],
        embeddings=[embed(new_content)],
        documents=[new_content],
        metadatas=[serialize_meta(new_meta)],
    )
    logger.info(f"Todo updated | id={mem_id[:8]}")
    return {"status": "updated", "id": mem_id}


def _set_todo_status(mem_id: str, new_status: str) -> dict:
    existing = collection.get(ids=[mem_id], include=["documents", "metadatas"])
    if not existing["ids"]:
        raise ValueError(f"Todo introuvable : {mem_id}")

    meta = deserialize_meta(existing["metadatas"][0])
    if meta.get("type") not in ("todo", "intention"):
        raise ValueError(f"Ce souvenir n'est pas un todo : {mem_id}")

    meta["todo_status"] = new_status
    meta["updated_at"] = now_iso()
    if new_status in ("done", "cancelled"):
        meta["archived"] = True

    collection.update(ids=[mem_id], metadatas=[serialize_meta(meta)])
    logger.info(f"Todo {new_status} | id={mem_id[:8]}")
    return {"status": new_status, "id": mem_id}


def get_open_todos(project: str | None, limit: int = 20) -> list[dict]:
    """Utilisé par session_start pour remonter les todos ouverts."""
    if collection.count() == 0:
        return []

    res = collection.get(include=["documents", "metadatas"])
    todos = []

    for doc, meta, mem_id in zip(res["documents"], res["metadatas"], res["ids"]):
        m = deserialize_meta(meta)
        if m.get("type") not in ("todo", "intention"):
            continue
        if m.get("archived", False):
            continue
        if m.get("todo_status", "open") != "open":
            continue

        mem_project = m.get("project", "")
        is_personal = mem_project == ""
        is_project_match = project and mem_project == project

        if is_personal or is_project_match:
            todos.append(_format_todo(doc, m, mem_id))

    todos.sort(key=lambda t: (t["priority_num"], t.get("due") or "9999"))
    return todos[:limit]


def _format_todo(doc: str, m: dict, mem_id: str) -> dict:
    priority = m.get("todo_priority", 2)
    return {
        "id": mem_id,
        "content": doc,
        "type": m.get("type", "todo"),
        "project": m.get("project", ""),
        "scope": m.get("todo_scope", "personnel" if not m.get("project") else f"projet:{m.get('project')}"),
        "status": m.get("todo_status", "open"),
        "priority": TODO_PRIORITIES.get(priority, "normal"),
        "priority_num": priority,
        "due": m.get("todo_due", "") or None,
        "created_at": m.get("created_at", ""),
        "updated_at": m.get("updated_at", ""),
    }

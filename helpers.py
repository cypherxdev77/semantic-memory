import json
import math
import os
from datetime import datetime, timezone
from typing import Any

from config import DECAY_HALF_LIFE, DEFAULT_HALF_LIFE, CWD_PROJECT_MAP


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def serialize_meta(meta: dict) -> dict[str, str | int | float | bool]:
    result = {}
    for k, v in meta.items():
        if isinstance(v, (str, int, float, bool)):
            result[k] = v
        elif isinstance(v, list):
            result[k] = json.dumps(v, ensure_ascii=False)
        else:
            result[k] = str(v)
    return result


def deserialize_meta(meta: dict) -> dict:
    result = {}
    for k, v in meta.items():
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    result[k] = parsed
                    continue
            except (json.JSONDecodeError, ValueError):
                pass
        result[k] = v
    return result


def recency_weight(created_at: str, mem_type: str) -> float:
    try:
        ts = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        age_days = (datetime.now(timezone.utc) - ts).total_seconds() / 86400.0
    except (ValueError, AttributeError):
        return 1.0
    half_life = DECAY_HALF_LIFE.get(mem_type, DEFAULT_HALF_LIFE)
    return math.exp(-math.log(2) * age_days / half_life)


def importance_weight(importance: int) -> float:
    return 0.5 + (importance - 1) * (1.5 / 9)


def hybrid_score(
    semantic_sim: float, importance: int, created_at: str, mem_type: str
) -> float:
    return (
        semantic_sim
        * importance_weight(importance)
        * recency_weight(created_at, mem_type)
    )


def format_memory(
    doc: str,
    meta: dict,
    mem_id: str,
    distance: float | None = None,
    recency_boost: bool = True,
) -> dict[str, Any]:
    m = deserialize_meta(meta)
    importance = m.get("importance", 5)
    created_at = m.get("created_at", "")
    mem_type = m.get("type", "")

    out: dict[str, Any] = {
        "id": mem_id,
        "content": doc,
        "type": mem_type,
        "project": m.get("project", ""),
        "tags": m.get("tags", []),
        "importance": importance,
        "created_at": created_at,
        "updated_at": m.get("updated_at", ""),
        "related_ids": m.get("related_ids", []),
        "archived": m.get("archived", False),
    }

    if distance is not None:
        semantic_sim = round(1 - distance, 4)
        out["semantic_score"] = semantic_sim
        out["hybrid_score"] = (
            round(hybrid_score(semantic_sim, importance, created_at, mem_type), 4)
            if recency_boost
            else semantic_sim
        )

    return out


def build_where(
    project: str | None,
    mem_type: str | None,
    exclude_archived: bool = True,
) -> dict | None:
    filters: list[dict] = []
    if project:
        filters.append({"project": {"$eq": project}})
    if mem_type:
        filters.append({"type": {"$eq": mem_type}})
    if exclude_archived:
        filters.append({"archived": {"$eq": False}})

    if not filters:
        return None
    if len(filters) == 1:
        return filters[0]
    return {"$and": filters}


def detect_project_from_cwd(cwd: str) -> str | None:
    cwd_lower = cwd.lower()
    for fragment, project in CWD_PROJECT_MAP.items():
        if fragment.lower() in cwd_lower:
            return project
    last = os.path.basename(cwd.rstrip("/"))
    return last if last else None

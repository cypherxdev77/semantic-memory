"""
Vue d'ensemble temporelle de la mémoire.
memory_overview  — activité par période (today/yesterday/7d/30d/year)
memory_whats_up  — "bon on en était où ?" : projets actifs, todos, retards, discussions récentes
"""

from datetime import datetime, timezone, timedelta
from loguru import logger

from db import collection, projects_collection
from helpers import deserialize_meta, format_memory, now_iso
from tools.todos import get_open_todos


# ── Helpers temporels ─────────────────────────────────────────────────────────

def _parse_ts(ts: str) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


def _in_range(ts: str, since: datetime) -> bool:
    dt = _parse_ts(ts)
    return dt is not None and dt >= since


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _start_of_day(dt: datetime) -> datetime:
    return dt.replace(hour=0, minute=0, second=0, microsecond=0)


def _periods() -> dict[str, datetime]:
    now = _now()
    return {
        "today":     _start_of_day(now),
        "yesterday": _start_of_day(now - timedelta(days=1)),
        "7d":        now - timedelta(days=7),
        "30d":       now - timedelta(days=30),
        "year":      now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0),
    }


# ── memory_overview ───────────────────────────────────────────────────────────

def memory_overview(args: dict) -> dict:
    period = args.get("period", "7d")
    project = args.get("project")

    periods = _periods()
    if period not in periods:
        raise ValueError(f"Période invalide : {period}. Valeurs : {list(periods)}")

    since = periods[period]
    total = collection.count()
    if total == 0:
        return {"period": period, "since": since.isoformat(), "summary": "Mémoire vide.", "breakdown": {}}

    res = collection.get(include=["documents", "metadatas"])

    by_type: dict[str, list[dict]] = {}
    by_project: dict[str, int] = {}
    active_projects: set[str] = set()

    for doc, meta, mem_id in zip(res["documents"], res["metadatas"], res["ids"]):
        m = deserialize_meta(meta)
        if m.get("archived", False):
            continue

        updated = m.get("updated_at", m.get("created_at", ""))
        if not _in_range(updated, since):
            continue

        mem_project = m.get("project", "") or "(personnel)"
        if project and mem_project != project:
            continue

        mem_type = m.get("type", "unknown")
        by_type.setdefault(mem_type, []).append(format_memory(doc, meta, mem_id))
        by_project[mem_project] = by_project.get(mem_project, 0) + 1
        if mem_project != "(personnel)":
            active_projects.add(mem_project)

    total_in_period = sum(len(v) for v in by_type.values())

    # Top topics = types les plus actifs
    top_types = sorted(by_type.items(), key=lambda x: len(x[1]), reverse=True)

    # Dernières discussions
    discussions = sorted(
        by_type.get("discussion", []),
        key=lambda m: m.get("updated_at", ""),
        reverse=True,
    )

    logger.info(f"overview | period={period} | total_in_period={total_in_period}")
    return {
        "period": period,
        "since": since.isoformat(),
        "total_memories_in_period": total_in_period,
        "active_projects": sorted(active_projects),
        "by_project": dict(sorted(by_project.items(), key=lambda x: x[1], reverse=True)),
        "by_type": {t: len(items) for t, items in top_types},
        "recent_discussions": [
            {"id": d["id"], "content": d["content"][:200], "updated_at": d["updated_at"]}
            for d in discussions[:5]
        ],
        "top_memories": [
            {"id": m["id"], "type": m["type"], "project": m["project"],
             "content": m["content"][:150], "importance": m["importance"]}
            for items in top_types[:3] for m in sorted(items[1], key=lambda x: x["importance"], reverse=True)[:2]
        ],
    }


# ── memory_whats_up ───────────────────────────────────────────────────────────

def memory_whats_up(args: dict) -> dict:
    """
    "Bon on en était où ?"
    Vue complète : projets actifs, todos urgents, retards, dernières discussions,
    décisions récentes importantes, intentions en attente.
    """
    logger.info("whats_up requested")

    total = collection.count()
    if total == 0:
        return {"summary": "Mémoire vide — aucun contexte enregistré.", "sections": {}}

    now = _now()
    res = collection.get(include=["documents", "metadatas"])

    # ── Collecter tout ────────────────────────────────────────────────────────
    todos_open: list[dict] = []
    todos_overdue: list[dict] = []
    recent_decisions: list[dict] = []
    recent_discussions: list[dict] = []
    intentions: list[dict] = []
    active_projects: dict[str, int] = {}
    since_7d = now - timedelta(days=7)
    since_30d = now - timedelta(days=30)

    for doc, meta, mem_id in zip(res["documents"], res["metadatas"], res["ids"]):
        m = deserialize_meta(meta)
        if m.get("archived", False):
            continue

        mem_type = m.get("type", "")
        proj = m.get("project", "")
        updated = m.get("updated_at", m.get("created_at", ""))
        importance = m.get("importance", 5)

        # Todos ouverts
        if mem_type in ("todo", "intention") and m.get("todo_status", "open") == "open":
            from tools.todos import _format_todo
            entry = _format_todo(doc, m, mem_id)
            if mem_type == "intention":
                intentions.append(entry)
            else:
                due = m.get("todo_due", "")
                if due and due < now.strftime("%Y-%m-%d"):
                    todos_overdue.append(entry)
                else:
                    todos_open.append(entry)
            continue

        # Projets actifs (activité < 30j)
        if proj and _in_range(updated, since_30d):
            active_projects[proj] = active_projects.get(proj, 0) + 1

        # Décisions importantes récentes (< 7j, importance >= 7)
        if mem_type in ("technical_decision", "architecture", "feature", "bug") \
                and _in_range(updated, since_7d) and importance >= 7:
            recent_decisions.append({
                "id": mem_id, "type": mem_type, "project": proj,
                "content": doc[:200], "importance": importance,
                "updated_at": updated,
            })

        # Discussions récentes (< 7j)
        if mem_type == "discussion" and _in_range(updated, since_7d):
            recent_discussions.append({
                "id": mem_id, "project": proj,
                "content": doc[:300], "updated_at": updated,
            })

    # Trier
    todos_open.sort(key=lambda t: (t["priority_num"], t.get("due") or "9999"))
    todos_overdue.sort(key=lambda t: t.get("due") or "")
    recent_decisions.sort(key=lambda d: d["updated_at"], reverse=True)
    recent_discussions.sort(key=lambda d: d["updated_at"], reverse=True)
    intentions.sort(key=lambda t: t["priority_num"])
    active_projects_sorted = sorted(active_projects.items(), key=lambda x: x[1], reverse=True)

    # ── Construire le summary ─────────────────────────────────────────────────
    lines = []
    if active_projects_sorted:
        lines.append(f"{len(active_projects_sorted)} projet(s) actif(s) : {', '.join(p for p, _ in active_projects_sorted[:5])}")
    if todos_overdue:
        lines.append(f"⚠ {len(todos_overdue)} todo(s) EN RETARD")
    urgent = [t for t in todos_open if t["priority"] == "urgent"]
    if urgent:
        lines.append(f"{len(urgent)} todo(s) urgent(s)")
    if todos_open:
        lines.append(f"{len(todos_open)} todo(s) ouvert(s) au total")
    if recent_decisions:
        lines.append(f"{len(recent_decisions)} décision(s) importante(s) cette semaine")
    if recent_discussions:
        lines.append(f"Dernière discussion : {recent_discussions[0]['project'] or 'personnel'}")
    if intentions:
        lines.append(f"{len(intentions)} intention(s) en attente")

    return {
        "summary": " · ".join(lines) if lines else "Rien de notable en mémoire.",
        "sections": {
            "active_projects": [
                {"project": p, "memory_count": c} for p, c in active_projects_sorted
            ],
            "todos_overdue": todos_overdue,
            "todos_urgent": [t for t in todos_open if t["priority"] == "urgent"],
            "todos_open": todos_open,
            "intentions_pending": intentions,
            "recent_decisions": recent_decisions[:10],
            "recent_discussions": recent_discussions[:5],
        },
    }

from loguru import logger

from db import collection, projects_collection
from embedder import embed
from helpers import deserialize_meta, now_iso, serialize_meta


def project_create(args: dict) -> dict:
    name = args["name"].strip()
    description = args["description"].strip()

    if projects_collection.get(ids=[name])["ids"]:
        raise ValueError(f"Projet déjà existant : {name}")

    projects_collection.add(
        ids=[name],
        embeddings=[embed(description)],
        documents=[description],
        metadatas=[serialize_meta({"name": name, "created_at": now_iso()})],
    )
    logger.info(f"Project created: {name}")
    return {"status": "created", "project": name}


def project_list() -> dict:
    res = projects_collection.get(include=["documents", "metadatas"])
    total_memories = collection.count()
    projects = []

    for doc, meta, proj_id in zip(res["documents"], res["metadatas"], res["ids"]):
        m = deserialize_meta(meta)
        count = 0
        if total_memories > 0:
            mem_res = collection.get(
                where={"$and": [
                    {"project": {"$eq": proj_id}},
                    {"archived": {"$eq": False}},
                ]},
                include=[],
            )
            count = len(mem_res["ids"])
        projects.append({
            "name": proj_id,
            "description": doc,
            "created_at": m.get("created_at", ""),
            "memory_count": count,
        })

    return {"projects": projects, "count": len(projects)}


def project_delete(args: dict) -> dict:
    name = args["name"].strip()

    if not projects_collection.get(ids=[name])["ids"]:
        raise ValueError(f"Projet introuvable : {name}")

    deleted_memories = 0
    if collection.count() > 0:
        mem_res = collection.get(where={"project": {"$eq": name}}, include=[])
        if mem_res["ids"]:
            collection.delete(ids=mem_res["ids"])
            deleted_memories = len(mem_res["ids"])

    projects_collection.delete(ids=[name])
    logger.info(f"Project deleted: {name} | memories deleted: {deleted_memories}")
    return {"status": "deleted", "project": name, "deleted_memories": deleted_memories}

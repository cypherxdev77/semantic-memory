from loguru import logger

from config import RELATION_TYPES
from db import collection
from helpers import deserialize_meta, format_memory, now_iso, serialize_meta


def memory_link(args: dict) -> dict:
    id_a, id_b = args["id_a"], args["id_b"]
    relation_type = args["relation_type"]

    if relation_type not in RELATION_TYPES:
        raise ValueError(f"relation_type invalide : {relation_type}")
    if id_a == id_b:
        raise ValueError("id_a et id_b doivent être différents")

    res_a = collection.get(ids=[id_a], include=["documents", "metadatas"])
    res_b = collection.get(ids=[id_b], include=["documents", "metadatas"])
    if not res_a["ids"]:
        raise ValueError(f"Souvenir introuvable : {id_a}")
    if not res_b["ids"]:
        raise ValueError(f"Souvenir introuvable : {id_b}")

    for src_id, tgt_id, src_res in [(id_a, id_b, res_a), (id_b, id_a, res_b)]:
        meta = deserialize_meta(src_res["metadatas"][0])
        related = meta.get("related_ids", [])
        if tgt_id not in related:
            related.append(tgt_id)
            meta["related_ids"] = related
            meta["updated_at"] = now_iso()
            collection.update(ids=[src_id], metadatas=[serialize_meta(meta)])

    archived_b = False
    if relation_type == "supersedes":
        meta_b = deserialize_meta(res_b["metadatas"][0])
        meta_b["archived"] = True
        meta_b["updated_at"] = now_iso()
        collection.update(ids=[id_b], metadatas=[serialize_meta(meta_b)])
        archived_b = True

    logger.info(f"Linked | {id_a[:8]} -{relation_type}-> {id_b[:8]} | archived_b={archived_b}")
    return {
        "status": "linked",
        "id_a": id_a,
        "id_b": id_b,
        "relation_type": relation_type,
        "id_b_archived": archived_b,
    }


def memory_get_neighbors(args: dict) -> dict:
    mem_id = args["id"]
    existing = collection.get(ids=[mem_id], include=["documents", "metadatas"])
    if not existing["ids"]:
        raise ValueError(f"Souvenir introuvable : {mem_id}")

    meta = deserialize_meta(existing["metadatas"][0])
    related_ids: list[str] = meta.get("related_ids", [])

    if not related_ids:
        return {"id": mem_id, "neighbors": [], "count": 0}

    nb_res = collection.get(ids=related_ids, include=["documents", "metadatas"])
    neighbors = [
        format_memory(doc, m, mid)
        for doc, m, mid in zip(nb_res["documents"], nb_res["metadatas"], nb_res["ids"])
    ]
    return {"id": mem_id, "neighbors": neighbors, "count": len(neighbors)}

from mcp.types import Tool

from config import MEMORY_TYPES, RELATION_TYPES

_MEM = sorted(MEMORY_TYPES)
_REL = sorted(RELATION_TYPES)


def get_tool_schemas() -> list[Tool]:
    return [
        Tool(
            name="memory_session_start",
            description=(
                "Appeler en début de session. Détecte le projet depuis le cwd, "
                "retourne souvenirs haute importance + dernière discussion + préférences globales."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "cwd": {"type": "string"},
                    "project_hint": {"type": "string"},
                    "importance_threshold": {"type": "integer", "default": 7},
                },
                "required": ["cwd"],
            },
        ),
        Tool(
            name="memory_store",
            description="Stocker un souvenir. Détecte doublons, contradictions, auto-tag LLM si tags vide.",
            inputSchema={
                "type": "object",
                "properties": {
                    "content": {"type": "string"},
                    "type": {"type": "string", "enum": _MEM},
                    "project": {"type": "string"},
                    "tags": {"type": "array", "items": {"type": "string"}},
                    "importance": {"type": "integer", "minimum": 1, "maximum": 10},
                    "force": {"type": "boolean", "default": False},
                    "dedup_threshold": {"type": "number", "default": 0.92},
                    "auto_tag": {"type": "boolean", "default": True},
                },
                "required": ["content", "type"],
            },
        ),
        Tool(
            name="memory_search",
            description="Recherche sémantique hybride. global=true pour chercher dans tous les projets.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "project": {"type": "string"},
                    "type": {"type": "string", "enum": _MEM},
                    "limit": {"type": "integer", "default": 10},
                    "recency_boost": {"type": "boolean", "default": True},
                    "include_graph_neighbors": {"type": "boolean", "default": True},
                    "global": {"type": "boolean", "default": False},
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="memory_get_project_context",
            description="Contexte complet d'un projet, trié par importance.",
            inputSchema={
                "type": "object",
                "properties": {
                    "project": {"type": "string"},
                    "limit": {"type": "integer", "default": 30},
                },
                "required": ["project"],
            },
        ),
        Tool(
            name="memory_list",
            description="Lister les souvenirs filtrés par projet/type.",
            inputSchema={
                "type": "object",
                "properties": {
                    "project": {"type": "string"},
                    "type": {"type": "string", "enum": _MEM},
                    "limit": {"type": "integer", "default": 50},
                    "include_archived": {"type": "boolean", "default": False},
                },
            },
        ),
        Tool(
            name="memory_update",
            description="Mettre à jour un souvenir existant par ID.",
            inputSchema={
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "content": {"type": "string"},
                    "tags": {"type": "array", "items": {"type": "string"}},
                    "importance": {"type": "integer", "minimum": 1, "maximum": 10},
                },
                "required": ["id"],
            },
        ),
        Tool(
            name="memory_delete",
            description="Supprimer un souvenir par ID.",
            inputSchema={
                "type": "object",
                "properties": {"id": {"type": "string"}},
                "required": ["id"],
            },
        ),
        Tool(
            name="memory_link",
            description="Créer un lien relationnel entre deux souvenirs. 'supersedes' archive id_b.",
            inputSchema={
                "type": "object",
                "properties": {
                    "id_a": {"type": "string"},
                    "id_b": {"type": "string"},
                    "relation_type": {"type": "string", "enum": _REL},
                },
                "required": ["id_a", "id_b", "relation_type"],
            },
        ),
        Tool(
            name="memory_get_neighbors",
            description="Récupérer tous les souvenirs liés (graph 1 hop).",
            inputSchema={
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "relation_type": {"type": "string", "enum": _REL},
                },
                "required": ["id"],
            },
        ),
        Tool(
            name="memory_consolidate",
            description="Consolider les souvenirs d'un projet via LLM. Originaux archivés. dry_run disponible.",
            inputSchema={
                "type": "object",
                "properties": {
                    "project": {"type": "string"},
                    "type": {"type": "string", "enum": _MEM},
                    "dry_run": {"type": "boolean", "default": False},
                },
                "required": ["project"],
            },
        ),
        Tool(
            name="memory_export",
            description="Exporter les souvenirs d'un projet en JSON.",
            inputSchema={
                "type": "object",
                "properties": {
                    "project": {"type": "string"},
                    "include_archived": {"type": "boolean", "default": False},
                },
            },
        ),
        Tool(
            name="memory_import",
            description="Importer des souvenirs depuis un export JSON. Skip les doublons par ID.",
            inputSchema={
                "type": "object",
                "properties": {
                    "data": {"type": "array", "items": {"type": "object"}},
                    "overwrite": {"type": "boolean", "default": False},
                },
                "required": ["data"],
            },
        ),
        Tool(
            name="memory_stats",
            description="Statistiques : count par projet/type, dernière activité.",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="project_create",
            description="Créer un projet.",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "description": {"type": "string"},
                },
                "required": ["name", "description"],
            },
        ),
        Tool(
            name="project_list",
            description="Lister tous les projets avec leur nombre de souvenirs.",
            inputSchema={"type": "object", "properties": {}},
        ),
        Tool(
            name="project_delete",
            description="Supprimer un projet et TOUS ses souvenirs.",
            inputSchema={
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"],
            },
        ),
        Tool(
            name="memory_todo_add",
            description=(
                "Ajouter un todo ou une intention. "
                "project vide = personnel. project='nom' = lié au projet. "
                "Capturer automatiquement quand Aurélien dit 'je dois', 'faudrait', 'demain je veux', 'penser à'."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "content": {"type": "string", "description": "Description de la tâche ou intention"},
                    "project": {"type": "string", "description": "Projet associé (vide = personnel)"},
                    "type": {
                        "type": "string",
                        "enum": ["todo", "intention"],
                        "default": "todo",
                        "description": "todo = action concrète, intention = idée/envie à creuser",
                    },
                    "priority": {
                        "type": "integer",
                        "enum": [1, 2, 3],
                        "default": 2,
                        "description": "1=urgent, 2=normal, 3=low",
                    },
                    "due": {"type": "string", "description": "Date ISO optionnelle (ex: 2026-05-15)"},
                    "tags": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["content"],
            },
        ),
        Tool(
            name="memory_todo_list",
            description="Lister les todos ouverts. Filtrable par projet, statut, personnel uniquement.",
            inputSchema={
                "type": "object",
                "properties": {
                    "project": {"type": "string", "description": "Filtrer par projet"},
                    "status": {
                        "type": "string",
                        "enum": ["open", "done", "cancelled"],
                        "default": "open",
                    },
                    "personal_only": {"type": "boolean", "default": False, "description": "Uniquement les todos personnels"},
                    "limit": {"type": "integer", "default": 50},
                },
            },
        ),
        Tool(
            name="memory_todo_done",
            description="Marquer un todo comme terminé (l'archive automatiquement).",
            inputSchema={
                "type": "object",
                "properties": {"id": {"type": "string"}},
                "required": ["id"],
            },
        ),
        Tool(
            name="memory_todo_cancel",
            description="Annuler un todo.",
            inputSchema={
                "type": "object",
                "properties": {"id": {"type": "string"}},
                "required": ["id"],
            },
        ),
        Tool(
            name="memory_todo_update",
            description="Modifier le contenu, la priorité ou la date d'un todo.",
            inputSchema={
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "content": {"type": "string"},
                    "priority": {"type": "integer", "enum": [1, 2, 3]},
                    "due": {"type": "string"},
                },
                "required": ["id"],
            },
        ),
        Tool(
            name="memory_overview",
            description=(
                "Vue d'ensemble de l'activité mémoire sur une période. "
                "Quoi a été le plus discuté, quels projets actifs, quelles décisions prises."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "period": {
                        "type": "string",
                        "enum": ["today", "yesterday", "7d", "30d", "year"],
                        "default": "7d",
                        "description": "today=aujourd'hui, yesterday=hier, 7d=semaine, 30d=mois, year=année",
                    },
                    "project": {"type": "string", "description": "Filtrer sur un projet (optionnel)"},
                },
            },
        ),
        Tool(
            name="memory_whats_up",
            description=(
                "Utiliser quand Aurélien dit 'on en était où ?', 'c'est quoi la suite ?', 'résume-moi'. "
                "Retourne : projets actifs, todos urgents, retards, décisions récentes, discussions, intentions."
            ),
            inputSchema={"type": "object", "properties": {}},
        ),
    ]

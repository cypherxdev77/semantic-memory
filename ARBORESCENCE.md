# ARBORESCENCE — semantic-memory
*Dernière mise à jour : 2026-05-13*

```
semantic-memory/
├── server.py              # Entry point MCP — wiring + dispatch (90 lignes)
├── config.py              # Constantes, variables d'env, logging loguru (75 lignes)
├── db.py                  # Init ChromaDB — collections memories + projects (19 lignes)
├── embedder.py            # Chargement modèle + fonction embed() (12 lignes)
├── helpers.py             # serialize/deserialize meta, scoring hybride, format_memory (128 lignes)
├── llm_client.py          # Tournante Mistral → Gemini, auto_tag() (100 lignes)
├── tools/
│   ├── __init__.py
│   ├── schemas.py         # Définitions Tool() MCP — 22 outils (280 lignes)
│   ├── session.py         # memory_session_start (105 lignes)
│   ├── memory.py          # store/update/delete/list/stats/get_project_context (203 lignes)
│   ├── search.py          # search hybride + global + dedup + contradictions (224 lignes)
│   ├── graph.py           # memory_link + memory_get_neighbors (68 lignes)
│   ├── consolidate.py     # memory_consolidate via LLM (158 lignes)
│   ├── export.py          # memory_export + memory_import (81 lignes)
│   ├── projects.py        # project_create/list/delete (67 lignes)
│   ├── todos.py           # memory_todo_add/list/done/cancel/update (175 lignes)
│   └── overview.py        # memory_overview + memory_whats_up (175 lignes)
├── .env                   # MISTRAL_API_KEY, GEMINI_API_KEY, seuils (non versionné)
├── .env.example           # Template .env
├── .gitignore             # venv/, data/, logs/, .env, __pycache__/
├── start.sh               # Démarrage daemon (PID dans server.pid)
├── stop.sh                # Arrêt propre
├── restart.sh             # stop + start
├── STATE.md               # État vivant cross-session
├── TODO.md                # Backlog priorisé
├── ARBORESCENCE.md        # Ce fichier
├── README.md              # Stack, lancement, outils, config MCP
├── data/
│   └── chroma/            # Stockage vectoriel persistant ChromaDB (non versionné)
├── logs/
│   └── server.log         # Logs runtime — rotation 10MB, 3 fichiers (non versionné)
└── venv/                  # Python 3.11 isolé (non versionné)
```

## 22 outils MCP exposés

| Outil | Module | Rôle |
|---|---|---|
| `memory_session_start` | session.py | Début de session — contexte complet en 1 appel |
| `memory_store` | memory.py | Stocker avec dédup + contradiction + auto-tag |
| `memory_search` | search.py | Recherche hybride, global cross-projet |
| `memory_get_project_context` | memory.py | Tous les souvenirs d'un projet |
| `memory_list` | memory.py | Liste filtrée par projet/type |
| `memory_update` | memory.py | Modifier un souvenir |
| `memory_delete` | memory.py | Supprimer |
| `memory_link` | graph.py | Lien relationnel entre souvenirs |
| `memory_get_neighbors` | graph.py | Voisins graph 1-hop |
| `memory_consolidate` | consolidate.py | Fusion LLM, dry_run |
| `memory_export` | export.py | Export JSON backup |
| `memory_import` | export.py | Import JSON |
| `memory_stats` | memory.py | Stats globales |
| `memory_todo_add` | todos.py | Ajouter todo/intention |
| `memory_todo_list` | todos.py | Lister par projet/statut/personnel |
| `memory_todo_done` | todos.py | Marquer terminé |
| `memory_todo_cancel` | todos.py | Annuler |
| `memory_todo_update` | todos.py | Modifier priorité/due/content |
| `memory_overview` | overview.py | Activité par période temporelle |
| `memory_whats_up` | overview.py | Vue complète état courant |
| `project_create` | projects.py | Créer un projet |
| `project_list` | projects.py | Lister projets |
| `project_delete` | projects.py | Supprimer projet + souvenirs |

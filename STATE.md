# STATE — semantic-memory
*Dernière mise à jour : 2026-05-13*

## Résumé de l'état actuel

MCP server v5.0 — **complet, fonctionnel, pushé sur GitHub**. 22 outils MCP exposés. Enregistré en user scope Claude Code (`~/.claude.json`), se lance automatiquement à chaque session. Architecture modulaire (14 fichiers, tous < 250 lignes). LLM tournante Mistral → Gemini fallback auto.

## Ce qui a été fait — session du 2026-05-13

- Projet créé de zéro : MCP server Python 3.11 + venv + ChromaDB + sentence-transformers
- Architecture modulaire : server.py (entry point) + config/db/embedder/helpers/llm_client + tools/
- Recherche hybride scorée : `hybrid_score = semantic × importance_weight × recency_decay`
- Déduplication sémantique au store (cosine > 0.92, param `force`)
- Contradiction detection (zone 0.80–0.92, warning non-bloquant)
- Graph relationnel : `memory_link` (5 types), `memory_get_neighbors`, neighbors 1-hop dans search
- Consolidation LLM : Mistral primaire → Gemini fallback, `dry_run` supporté
- Auto-tagging LLM si tags vides
- `memory_session_start` : détection projet depuis cwd, contexte haute importance, todos ouverts
- Todos & intentions : personnel + projet, priority 1-3, due date, statuts open/done/cancelled
- `memory_overview` : vue temporelle today/yesterday/7d/30d/year
- `memory_whats_up` : vue complète "on en était où ?" en un appel
- Export/import JSON (backup/migration, skip doublons par ID)
- Loguru logging, hot reload SIGHUP
- Remplacement Groq → Mistral + Gemini (Groq bloqué Cloudflare WAF + TPM 6000 insuffisant)
- Refactoring 1390 lignes → 14 modules < 250 lignes chacun
- CLAUDE.md mis à jour : session_start obligatoire, capture automatique todos/intentions
- Git init + push : https://github.com/trinityUwU/Semantic-Memory

## Décisions prises

| Décision | Raison | Date |
|---|---|---|
| Mistral primaire + Gemini fallback | Groq bloqué par Cloudflare WAF (error 1010 sur urllib), TPM 6000 trop bas pour consolidation | 2026-05-13 |
| `mistral-small-latest` par défaut | Meilleur quota que medium, suffisant pour auto-tag et consolidation | 2026-05-13 |
| `gemini-2.5-flash` fallback | seul modèle disponible sur cette clé free tier | 2026-05-13 |
| Pas d'Ollama | sentence-transformers chargé directement en Python — zéro dépendance externe pour les embeddings | 2026-05-13 |
| ChromaDB cosine normalisé | Distance cosine sur embeddings normalisés = similarité 0-1 directement lisible | 2026-05-13 |
| `paraphrase-multilingual-MiniLM-L12-v2` | 384 dim, ~420MB, optimisé français/multilingue, CPU-friendly | 2026-05-13 |
| Metadata ChromaDB sérialisée JSON | ChromaDB n'accepte que les types primitifs — les listes (tags, related_ids) sont JSON-sérialisées | 2026-05-13 |
| User scope MCP | `claude mcp add --scope user` — dispo dans toutes les sessions, pas juste le projet courant | 2026-05-13 |
| `todo_status` dans metadata plutôt que collection séparée | Simplifie les requêtes, archive automatique sur done/cancelled | 2026-05-13 |

## Contexte non-évident

- **Groq** : la clé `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` fonctionne mais urllib est bloqué par Cloudflare WAF (error 1010). Le SDK officiel groq passe. Mais le TPM de 6000 sur qwen3-32b est structurellement insuffisant pour la consolidation (> 6000 tokens sur projets avec > 5 souvenirs). Abandonné.
- **`openai/gpt-oss-20b`** sur Groq : listé dans les modèles mais retourne 403 — nécessite activation manuelle sur console.groq.com.
- **Qwen3 thinking mode** : sur Groq, `/no_think` dans le system prompt désactive le thinking mais laisse des `<think></think>` vides. Strippés via regex. Non pertinent depuis abandon de Groq.
- **opentelemetry conflict** : mistralai downgrade les packages opentelemetry, ce qui casse ChromaDB. Fix : réinstaller `opentelemetry-api==1.41.1` et dépendances.
- **ChromaDB where clause** : l'opérateur `$eq` seul sans `$and` fonctionne. Avec plusieurs filtres, obligatoire de wrapper dans `$and`. Pas d'opérateur vide (``) — erreur silencieuse.
- **`archived` flag** : les todos done/cancelled sont archivés automatiquement et filtrés par défaut dans tous les outils. `include_archived=True` pour les voir.
- **Data de test** : des souvenirs de projet `test` ont été créés pendant le développement et laissés en DB. Nettoyés manuellement.

## Prochaines étapes

1. **Test réel en session** — lancer une nouvelle session Claude Code sur un vrai projet et valider le comportement automatique (session_start, capture todos, whats_up)
2. **Alimenter la mémoire** — envoyer le prompt one-shot pour bootstrapper la mémoire avec le contexte de cette session de construction
3. **Activer `gpt-oss-20b`** sur console.groq.com si besoin de plus de capacité consolidation
4. **Ajouter projets dans CWD_PROJECT_MAP** — mettre à jour config.py quand de nouveaux projets sont créés

## Points en suspens

- Clé Gemini free tier — quota limité (RPD faible), surveiller si rate limit fréquent sur consolidation
- `memory_todo_list` filtre via Python (pas via ChromaDB where) — acceptable pour < 1000 todos, à optimiser si volume croît
- `memory_whats_up` scan toute la collection — acceptable pour < 10K souvenirs

## Historique

### Session 2026-05-12 — Construction v1.0 → v4.0
Création initiale : MCP server, ChromaDB, embeddings, 9 outils de base. Upgrades E (session_start), A (hybrid search), B (dedup), F (contradiction), C (consolidation Groq), D (graph), I (global search), H (auto-tag), G (export/import). Loguru, hot reload. Refactoring modulaire.

### Session 2026-05-13 — v4.0 → v5.0
Migration Groq → Mistral/Gemini. Todos & intentions (22 outils total). Overview temporel + whats_up. Git push GitHub.

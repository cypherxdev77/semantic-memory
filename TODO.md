# TODO — semantic-memory
*Dernière mise à jour : 2026-05-13*

## En cours

_(rien — v5.0 livrée et pushée)_

## À faire (priorité)

- [ ] Tester en session réelle sur un vrai projet (apex-nutrition, mira)
- [ ] Valider capture automatique todos depuis speech-to-text
- [ ] Ajouter nouveaux projets dans `CWD_PROJECT_MAP` (config.py) au fur et à mesure
- [ ] Activer `openai/gpt-oss-20b` sur console.groq.com si consolidation Gemini rate-limite trop souvent

## Backlog

- [ ] **[F+]** Contradiction detection LLM — au lieu d'heuristique cosine, envoyer les deux souvenirs suspects au LLM pour trancher vraiment
- [ ] **`memory_todo_list`** via ChromaDB where natif (actuellement filtre Python) — optimisation pour volume > 1000 todos
- [ ] **`memory_whats_up`** pagination — scan total collection, à optimiser si > 10K souvenirs
- [ ] **`memory_stats`** → ajouter taille disque ChromaDB
- [ ] Hot reload complet (rechargement embedder + DB sans restart) — actuellement SIGHUP reload uniquement `.env`
- [ ] Interface web légère pour visualiser/gérer la mémoire (optionnel)

## Terminé ✓

- [x] MCP server Python 3.11 + venv isolé
- [x] ChromaDB PersistentClient cosine
- [x] `paraphrase-multilingual-MiniLM-L12-v2` full local (384 dim, FR-optimisé)
- [x] **[E]** `memory_session_start` — cwd → projet, contexte haute importance, dernière discussion, todos
- [x] **[A]** Recherche hybride scorée (`semantic × importance × recency_decay`)
- [x] **[B]** Déduplication sémantique (cosine > 0.92, `force`, `dedup_threshold`)
- [x] **[F]** Contradiction detection (zone 0.80–0.92, warning non-bloquant)
- [x] **[C]** Consolidation LLM Mistral/Gemini (`dry_run`, originaux archivés)
- [x] **[D]** Graph relationnel (`memory_link` 5 types, `memory_get_neighbors`, 1-hop dans search)
- [x] **[I]** Recherche cross-projet (`global: true`, résultats groupés par projet)
- [x] **[H]** Auto-tagging LLM si tags vides
- [x] **[G]** Export/import JSON (backup/migration)
- [x] Todos & intentions — personnel + projet, priority 1-3, due date, statuts
- [x] `memory_overview` — vue temporelle (today/yesterday/7d/30d/year)
- [x] `memory_whats_up` — vue complète état courant
- [x] `memory_stats` — count total/actif/archivé, by_project, by_type, last_activity
- [x] Architecture modulaire (14 fichiers, tous < 250 lignes)
- [x] Loguru logging + hot reload SIGHUP
- [x] Migration Groq → Mistral primaire + Gemini fallback automatique
- [x] CLAUDE.md mis à jour (session_start, capture todos, whats_up, overview)
- [x] Enregistré user scope Claude Code
- [x] Git init + push GitHub : https://github.com/trinityUwU/Semantic-Memory

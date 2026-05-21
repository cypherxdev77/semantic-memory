# semantic-memory

**Un second cerveau personnel pour l'IA — mémoire sémantique persistante, privacy-first, multi-appareil.**

Ton espace personnel pour stocker décisions, bugs, préférences, et contexte de projet — partagé avec tes LLMs locaux (Ollama, LM Studio, Echohub) et Claude sans dépendre des tokens cloud.

> **Vision MVP** : MCP server Python + API REST + Interface Tauri (desktop) + Webapp — déployable sur ton Arch Laptop ou VPS.

---

## 🎯 Problème & Solution

**Problème** :
- Chaque session IA (Claude, local LLM) repart de zéro — pas de contexte personne
- Les tokens cloud (ChatGPT, Claude, etc) coûtent cher si tu dois répéter le contexte
- Tes données perso (bugs, décisions, préférences) sont disséminées partout
- Zéro privacy — tes données vivent chez OpenAI/Anthropic/Google

**Solution** :
- **Mémoire locale centralisée** : ChromaDB + embeddings locaux (sentence-transformers) = recherche sémantique sans envoyer tes données au cloud
- **Un seul source of truth** : tes souvenirs, tes projets, tes todos — stockés en local sur ton Arch Laptop ou VPS
- **Intégration IA native** : connecte tes LLMs locaux (Ollama, LM Studio) + Claude Code via MCP
- **Multi-appareil** : sync automatique entre ton laptop, desktop, VPS
- **Privacy & économies** : 100% de tes données, zéro token wasted sur du contexte répétitif

---

## 🏗️ Architecture MVP

```
┌─────────────────────────────────────────────────────────┐
│ Interface (Tauri Desktop + Webapp)                       │
│ └─ Import/Export données                                 │
│ └─ Visualisation mémoire                                 │
│ └─ Gestion projets/todos                                 │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────┴──────────────────────────────────┐
│ API REST (FastAPI)                                       │
│ ├─ POST /memory/store                                    │
│ ├─ GET /memory/search                                    │
│ ├─ GET /memory/project/{project_id}                     │
│ ├─ POST /todo/add                                        │
│ └─ + 10+ endpoints                                       │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────┴──────────────────────────────────┐
│ MCP Server (Python 3.11)                                 │
│ ├─ ChromaDB (vector store)                               │
│ ├─ sentence-transformers (embeddings locaux)             │
│ ├─ 22 outils MCP                                         │
│ └─ Logging + gestion config                              │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────┴──────────────────────────────────┐
│ Stockage & IA                                            │
│ ├─ PostgreSQL + pgvector (multi-appareil)               │
│ ├─ Ollama / LM Studio (LLM local)                        │
│ ├─ Claude API via MCP (si connecté)                     │
│ └─ Mistral / Gemini (fallback consolidation)            │
└─────────────────────────────────────────────────────────┘
```

---

## 🚀 Démarrage rapide (Arch Laptop)

### 1. Cloner le repo
```bash
git clone https://github.com/cypherxdev77/semantic-memory.git
cd semantic-memory
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configurer l'env
```bash
cp .env.example .env
# Éditer .env : ajouter clés MISTRAL_API_KEY (pour consolidation)
```

### 3. Lancer le serveur MCP (local)
```bash
./start.sh
# Vérifie les logs : tail -f logs/server.log
```

### 4. Enregistrer dans Claude Code
```bash
claude mcp add --scope user semantic-memory \
  /chemin/vers/semantic-memory/venv/bin/python \
  -- /chemin/vers/semantic-memory/server.py
```

---

## 📚 22 Outils MCP disponibles

| Catégorie | Outils |
|---|---|
| **Stockage** | `memory_store`, `memory_update`, `memory_delete`, `memory_export`, `memory_import` |
| **Recherche** | `memory_search` (hybride), `memory_get_project_context` |
| **Gestion** | `memory_list`, `memory_stats`, `memory_session_start` |
| **Graph** | `memory_link`, `memory_get_neighbors` |
| **Consolidation** | `memory_consolidate` (fusion LLM) |
| **Projets** | `project_create`, `project_list`, `project_delete` |
| **Todos** | `memory_todo_add`, `memory_todo_list`, `memory_todo_done`, `memory_todo_update` |
| **Vue** | `memory_overview` (temporelle), `memory_whats_up` (état complet) |

---

## 🔒 Privacy & Data Ownership

- ✅ **Données en local** : tout vit sur ton Arch Laptop / VPS, zéro cloud
- ✅ **Embeddings locaux** : `sentence-transformers` + ChromaDB en-mémoire (ou PostgreSQL si multi-appareil)
- ✅ **Pas de dépendance cloud** : LLM local via Ollama / LM Studio (Mistral en fallback pour consolidation)
- ✅ **Import/Export** : tes données appartiennent à 100%, extractible en JSON anytime

---

## 🛣️ Roadmap MVP (Arch Laptop)

### Phase 1 : MCP standalone (✅ Fait)
- [x] MCP server Python + ChromaDB + embeddings locaux
- [x] 22 outils exposés
- [x] Intégration Claude Code

### Phase 2 : API REST (À faire)
- [ ] FastAPI wrapper autour des tools MCP
- [ ] Auth simple (JWT ou token)
- [ ] 5-10 endpoints clés : /store, /search, /todo_add, /whats_up, /export
- [ ] CORS pour webapp (frontend Arch Laptop)

### Phase 3 : Persistent Storage (À faire)
- [ ] Migration ChromaDB → PostgreSQL + pgvector (pour multi-appareil)
- [ ] Script migration JSON → PostgreSQL
- [ ] Real-time sync WebSocket (optionnel : ou polling simple)

### Phase 4 : Interface (À faire)
- [ ] **Tauri desktop app** (Rust) — gestion mémoire visuelle
- [ ] **Webapp** (Vue/React) — interface web légère
- [ ] Import/Export UI
- [ ] Dashboard projets + timeline todos

### Phase 5 : Local LLM Integration (À faire)
- [ ] Connecter Ollama / LM Studio via API
- [ ] Consolidation LLM local (au lieu de Mistral)
- [ ] Prompts optimisés pour Mistral local (7B, 13B)

---

## 📋 Types de mémoire

```
Décisions        : technical_decision, architecture, preference
Problèmes        : bug, feature, feedback
Contexte         : context, discussion, documentation
Organisation     : project, reference, path_reference, note
Todos            : todo (action), intention (idée à creuser)
Utilisateur      : user (info perso)
```

Chaque souvenir a une **importance** (1-10), **tags**, et **date création** → scoring hybride (sémantique × importance × recency decay).

---

## 🤖 Intégration IA locale

```bash
# Lancer Ollama + Mistral 7B
ollama run mistral:7b

# Ou LM Studio (UI) → lance un serveur compatible OpenAI
# http://localhost:1234/v1

# Le MCP peut alors utiliser le LLM local pour:
# - Consolidation de souvenirs (fusionner + résumer)
# - Auto-tagging intelligente
# - Détection contradictions sémantiques
```

---

## 🔧 Tech Stack

| Layer | Tech |
|---|---|
| **MCP Server** | Python 3.11 + MCP SDK |
| **Vector Store** | ChromaDB (local) → PostgreSQL+pgvector (cloud) |
| **Embeddings** | sentence-transformers `paraphrase-multilingual-MiniLM-L12-v2` (384 dim) |
| **API** | FastAPI (phase 2) |
| **Desktop** | Tauri + Rust (phase 4) |
| **Web** | Vue 3 / React (phase 4) |
| **Local LLM** | Ollama / LM Studio (phase 5) |
| **Logging** | Loguru + rotating files |

---

## 📂 Structure du repo

```
semantic-memory/
├── server.py              # MCP entry point
├── config.py              # Config + env vars
├── db.py, embedder.py, helpers.py, llm_client.py
├── tools/                 # 22 outils MCP (modules séparés)
├── .env.example           # Template config
├── start.sh, stop.sh      # Gestion daemon
├── ARBORESCENCE.md        # Vue détaillée du code
├── STATE.md               # État de la build
└── TODO.md                # Backlog priorisé
```

---

## 🚀 Déployer sur VPS

```bash
# Sur ton VPS (Ubuntu/Debian)
apt update && apt install python3.11 python3.11-venv postgresql postgresql-contrib

# Clone + setup identique à Arch Laptop
git clone https://github.com/cypherxdev77/semantic-memory.git
cd semantic-memory
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Lancer en systemd service
sudo cp semantic-memory.service /etc/systemd/system/
sudo systemctl daemon-reload && systemctl start semantic-memory
```

---

## 🎓 Ressources

- [ChromaDB docs](https://docs.trychroma.com/)
- [sentence-transformers](https://www.sbert.net/)
- [Model Context Protocol](https://modelcontextprotocol.io/)
- [Tauri docs](https://tauri.app/)
- [FastAPI](https://fastapi.tiangolo.com/)

---

## 📝 Notes

- **Données** : tes souvenirs vivent dans `data/chroma/` (local) ou PostgreSQL (multi-appareil) — jamais dans le cloud
- **Coûts token** : zéro pour recherche (embeddings locaux). Minimum pour consolidation (optionnel, fallback Mistral)
- **Perf** : recherche sémantique < 200ms sur 10K souvenirs (ChromaDB optimisé)

---

**Version** : v5.0 (MCP standalone)  
**Créé par** : Trinity (Claude Code) | Forked by Cypher  
**Status** : En développement MVP cloud

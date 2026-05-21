# semantic-memory

Mémoire sémantique persistante pour Claude Code. MCP server Python avec ChromaDB + embeddings locaux.

## Stack

- Python 3.11 + venv
- [ChromaDB](https://www.trychroma.com/) — vector store persistant
- [sentence-transformers](https://www.sbert.net/) — `paraphrase-multilingual-MiniLM-L12-v2` (384 dim, ~420MB, optimisé FR)
- [MCP SDK Python](https://github.com/modelcontextprotocol/python-sdk) — transport stdio

## Lancement

```bash
# Démarrer
./start.sh

# Arrêter
./stop.sh

# Redémarrer (reset logs)
./restart.sh
```

Le serveur tourne en stdio — il est géré directement par Claude Code via MCP, pas besoin de le lancer manuellement.

## Configuration MCP

Enregistré en user scope :
```bash
claude mcp add --scope user semantic-memory \
  /home/trinity/Documents/DEVS/semantic-memory/venv/bin/python \
  -- /home/trinity/Documents/DEVS/semantic-memory/server.py
```

Vérifier :
```bash
claude mcp list
```

## Outils disponibles

| Outil | Description |
|---|---|
| `memory_store` | Stocker un souvenir (content, type, project, tags, importance) |
| `memory_search` | Recherche sémantique en langage naturel |
| `memory_get_project_context` | Contexte complet d'un projet |
| `memory_list` | Lister par projet/type |
| `memory_update` | Modifier un souvenir existant |
| `memory_delete` | Supprimer par ID |
| `project_create` | Créer un projet |
| `project_list` | Lister tous les projets |
| `project_delete` | Supprimer projet + tous ses souvenirs |

## Types mémoire

```
technical_decision  bug           feature      context
discussion          preference    documentation path_reference
note                architecture  user          feedback
project             reference
```

## Chemins importants

| Ressource | Chemin |
|---|---|
| Serveur | `~/Documents/DEVS/semantic-memory/server.py` |
| DB ChromaDB | `~/Documents/DEVS/semantic-memory/data/chroma/` |
| Logs | `~/Documents/DEVS/semantic-memory/logs/server.log` |
| Venv | `~/Documents/DEVS/semantic-memory/venv/` |

## Première utilisation

Au premier démarrage, le modèle est téléchargé depuis HuggingFace (~420MB) et mis en cache dans `~/.cache/huggingface/`. Les démarrages suivants sont instantanés.

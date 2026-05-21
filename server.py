"""
Semantic Memory MCP Server — v5.0
Entry point : MCP wiring uniquement. Logique métier dans tools/.
"""

import asyncio
import json
import os
import signal
from typing import Any

from dotenv import load_dotenv
from loguru import logger
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

from tools.schemas import get_tool_schemas
from tools.session import memory_session_start
from tools.memory import (
    memory_store, memory_get_project_context,
    memory_list, memory_update, memory_delete, memory_stats,
)
from tools.search import memory_search
from tools.graph import memory_link, memory_get_neighbors
from tools.consolidate import memory_consolidate
from tools.export import memory_export, memory_import
from tools.projects import project_create, project_list, project_delete
from tools.todos import (
    memory_todo_add, memory_todo_list, memory_todo_done,
    memory_todo_cancel, memory_todo_update,
)
from tools.overview import memory_overview, memory_whats_up

server = Server("semantic-memory")


def _handle_sighup(signum: int, frame: Any) -> None:
    logger.info("SIGHUP reçu — rechargement de la config .env")
    load_dotenv(os.path.join(os.path.dirname(__file__), ".env"), override=True)

signal.signal(signal.SIGHUP, _handle_sighup)


@server.list_tools()
async def list_tools():  # type: ignore[return]
    return get_tool_schemas()


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    logger.debug(f"Tool call: {name} | args: {list(arguments.keys())}")
    try:
        result = await _dispatch(name, arguments)
        return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
    except Exception as e:
        logger.error(f"Erreur tool {name}: {e}")
        return [TextContent(type="text", text=json.dumps({"error": str(e)}, ensure_ascii=False))]


async def _dispatch(name: str, args: dict) -> Any:
    match name:
        case "memory_session_start":        return memory_session_start(args)
        case "memory_store":                return memory_store(args)
        case "memory_search":               return memory_search(args)
        case "memory_get_project_context":  return memory_get_project_context(args)
        case "memory_list":                 return memory_list(args)
        case "memory_update":               return memory_update(args)
        case "memory_delete":               return memory_delete(args)
        case "memory_link":                 return memory_link(args)
        case "memory_get_neighbors":        return memory_get_neighbors(args)
        case "memory_consolidate":          return await memory_consolidate(args)
        case "memory_export":               return memory_export(args)
        case "memory_import":               return memory_import(args)
        case "memory_stats":                return memory_stats()
        case "project_create":              return project_create(args)
        case "project_list":                return project_list()
        case "project_delete":              return project_delete(args)
        case "memory_todo_add":             return memory_todo_add(args)
        case "memory_todo_list":            return memory_todo_list(args)
        case "memory_todo_done":            return memory_todo_done(args)
        case "memory_todo_cancel":          return memory_todo_cancel(args)
        case "memory_todo_update":          return memory_todo_update(args)
        case "memory_overview":             return memory_overview(args)
        case "memory_whats_up":             return memory_whats_up(args)
        case _:
            raise ValueError(f"Outil inconnu : {name}")


async def main() -> None:
    logger.info("semantic-memory MCP server démarré")
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())

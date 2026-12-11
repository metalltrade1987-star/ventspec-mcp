"""Smoke-тест: индексация demo_spec.pdf и fuzzy-поиск через in-memory MCP-сессию."""
import asyncio
import io
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import server
from mcp.shared.memory import create_connected_server_and_client_session


async def main():
    async with create_connected_server_and_client_session(server.mcp._mcp_server) as client:
        r = await client.call_tool(
            "index_document", {"path": str(ROOT / "demo_spec.pdf")}
        )
        print(r.structuredContent["result"])

        r = await client.call_tool("search_spec", {"query": "приточная установка"})
        print(r.structuredContent["result"])
        assert "100%" in r.structuredContent["result"], "поиск «приточная установка» должен находить стр. 1"

        print("---")
        r = await client.call_tool("search_spec", {"query": "клапан 245645"})
        print(r.structuredContent["result"])
        assert "клапан воздушный 245645" in r.structuredContent["result"].lower()

        print("OK: smoke-тест пройден")


asyncio.run(main())

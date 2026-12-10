import asyncio
import io
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import server
from mcp.shared.memory import create_connected_server_and_client_session


async def main():
    async with create_connected_server_and_client_session(server.mcp._mcp_server) as client:
        r = await client.call_tool("index_document", {"path": "D:/ventspec-mcp/demo_spec.pdf"})
        print(r.structuredContent["result"])
        r = await client.call_tool("search_spec", {"query": "приточная установка"})
        print(r.structuredContent["result"])
        print("---")
        r = await client.call_tool("search_spec", {"query": "клапан 245645"})
        print(r.structuredContent["result"])


asyncio.run(main())
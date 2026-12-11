"""Tes cepat server MCP tanpa LLM."""

import asyncio

from fastmcp import Client


async def main() -> None:
    async with Client("http://127.0.0.1:8000/sse") as client:
        tools = await client.list_tools()
        print("Tool tersedia:", [t.name for t in tools])

        for name, args in [
            ("list_tables", {}),
            ("get_latest_reading", {}),
            ("get_data_summary", {"hours": 12}),
            # harus ditolak dengan pesan jelas
            ("get_data_summary", {"hours": 99999}),
        ]:
            result = await client.call_tool(name, args)
            text = "\n".join(getattr(c, "text", str(c))
                             for c in result.content)
            print(f"\n=== {name} {args} ===\n{text}")


asyncio.run(main())

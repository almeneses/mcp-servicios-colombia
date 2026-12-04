
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcp_servicios_co.servers.datos_gov_co"],
    )
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = await s.list_tools()
            print("TOOLS:", [t.name for t in tools.tools])
            res = await s.call_tool("buscar_datasets", {"query": "contratacion", "limit": 2})
            out = res.content[0].text if res.content else ""
            print("RESULT:", out[:400])

asyncio.run(main())

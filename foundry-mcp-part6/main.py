"""Run the same local MCP connection with or without a Foundry model."""
import asyncio
import os
import sys
from pathlib import Path

from agent_framework import MCPStdioTool
from agent_framework.foundry import FoundryChatClient
from azure.identity import AzureCliCredential
from dotenv import load_dotenv
from show_data import show_data

ROOT = Path(__file__).resolve().parent
QUESTION = "Why did September electronics revenue fall compared with August 2026?"


async def investigate(offline=False):
    if not (ROOT / "retail.sqlite").exists():
        raise SystemExit("Run python retail.py first.")
    async with MCPStdioTool(name="Retail", command=sys.executable,
                            args=[str(ROOT / "server.py")], load_prompts=False) as tools:
        if offline:
            for function in tools.functions:
                print(function.name)
                result = await tools.call_tool(function.name)
                for item in result:
                    print(item.text or item.to_dict())
            return

        show_data()
        print()
        load_dotenv(ROOT / ".env")
        endpoint = os.getenv("FOUNDRY_PROJECT_ENDPOINT")
        model = os.getenv("FOUNDRY_MODEL")
        if not endpoint or not model:
            raise SystemExit("Set FOUNDRY_PROJECT_ENDPOINT and FOUNDRY_MODEL in .env.")
        client = FoundryChatClient(project_endpoint=endpoint, model=model,
                                   credential=AzureCliCredential())
        agent = client.as_agent(
            name="RetailAnalyst", tools=[tools],
            instructions=(
                "Always call compare_sales and stockout_history before answering. "
                "If either fails, say what is missing. Use only tool evidence. "
                "Give the total GBP change and percentage, then reconcile the change "
                "by product and store group. Compare zero-stock days. Separate "
                "observations from causal hypotheses. Suggest two follow-up checks."
            ),
        )
        print(QUESTION)
        response = await agent.run(QUESTION)
        print(response.text)


if __name__ == "__main__":
    asyncio.run(investigate("--offline" in sys.argv))






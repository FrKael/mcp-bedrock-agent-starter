"""Bedrock (Claude) agent that uses the support MCP server's tools.

Connects to the MCP server over stdio, advertises its tools to Claude through
the Bedrock Converse API, executes any tool calls, and loops until Claude
returns a final answer.

    export AWS_REGION=us-east-1
    export BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20240620-v1:0
    python client/bedrock_agent.py "Has customer C-1001 opened any billing tickets?"
"""
import asyncio
import os
import sys

import boto3
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

REGION = os.environ.get("AWS_REGION", "us-east-1")
MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20240620-v1:0")

SERVER = StdioServerParameters(
    command=sys.executable,
    args=["server/support_mcp_server.py"],
)


def _to_bedrock_tools(mcp_tools) -> list[dict]:
    """Map MCP tool definitions to Bedrock Converse toolSpec entries."""
    return [
        {
            "toolSpec": {
                "name": tool.name,
                "description": tool.description or "",
                "inputSchema": {"json": tool.inputSchema},
            }
        }
        for tool in mcp_tools
    ]


async def run(question: str) -> None:
    bedrock = boto3.client("bedrock-runtime", region_name=REGION)

    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            mcp_tools = (await session.list_tools()).tools
            tool_config = {"tools": _to_bedrock_tools(mcp_tools)}

            messages = [{"role": "user", "content": [{"text": question}]}]

            while True:
                response = bedrock.converse(
                    modelId=MODEL_ID,
                    messages=messages,
                    toolConfig=tool_config,
                )
                reply = response["output"]["message"]
                messages.append(reply)

                tool_uses = [c["toolUse"] for c in reply["content"] if "toolUse" in c]
                if not tool_uses:
                    answer = "".join(c.get("text", "") for c in reply["content"])
                    print(answer.strip())
                    return

                tool_results = []
                for use in tool_uses:
                    result = await session.call_tool(use["name"], use["input"])
                    text = "".join(
                        block.text for block in result.content if block.type == "text"
                    )
                    tool_results.append(
                        {
                            "toolResult": {
                                "toolUseId": use["toolUseId"],
                                "content": [{"text": text}],
                            }
                        }
                    )
                messages.append({"role": "user", "content": tool_results})


if __name__ == "__main__":
    prompt = sys.argv[1] if len(sys.argv) > 1 else "List open tickets for customer C-1001."
    asyncio.run(run(prompt))

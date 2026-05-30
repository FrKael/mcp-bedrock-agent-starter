# mcp-bedrock-agent-starter

A small starter that shows how to give an AI agent safe access to your own systems with a custom MCP (Model Context Protocol) server, and how to call it from an Amazon Bedrock agent using Claude.

## Why this exists

It is easy to build a chatbot demo. The hard and useful part is connecting an agent to your own systems (a database, an API, internal docs) with auth, audit logs and least privilege. This repo is a small example of that.

## What is inside

```
mcp-bedrock-agent-starter/
├── server/
│   └── support_mcp_server.py   # MCP server with 3 tools over an internal "support" system
├── client/
│   └── bedrock_agent.py        # Bedrock (Claude) agent that calls the MCP tools
├── pyproject.toml
└── README.md
```

### The MCP server (`server/support_mcp_server.py`)
It gives three tools to any MCP agent:
- `lookup_customer(customer_id)` reads a customer record.
- `search_tickets(query)` searches support tickets.
- `create_ticket(customer_id, subject, body)` opens a ticket. This is a write action and it is audit logged.

It uses the official [`mcp`](https://pypi.org/project/mcp/) Python SDK (`FastMCP`), runs over stdio and logs every tool call. The data layer is a stub. You replace it with your real database or API.

### The Bedrock agent (`client/bedrock_agent.py`)
A small loop that:
1. Sends the question to Claude on Amazon Bedrock with the MCP tools.
2. Runs any tool calls against the MCP server.
3. Sends the results back to Claude until it gives a final answer.

## Quickstart

```bash
# 1. Install
pip install -e .

# 2. Try the MCP server on its own (it lists tools and runs a call)
python server/support_mcp_server.py --selftest

# 3. Run the agent (you need AWS creds and Bedrock model access)
export AWS_REGION=us-east-1
export BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20240620-v1:0
python client/bedrock_agent.py "Has customer C-1001 opened any tickets about billing?"
```

## Production notes (what a real project adds)

- Auth: OAuth or mTLS between the agent and the server, with scoped tokens per tool.
- Least privilege: read tools and write tools on separate IAM roles.
- Audit: log every tool call with the caller, the arguments and a hash of the result.
- Guardrails: check the arguments, rate limit the write actions, and ask for confirmation on actions you cannot undo.
- Observability: traces per turn, token and latency metrics.

These are the parts I add when I take an MCP integration from a demo to production.

---

Built by Diego Chávez. AWS certified Cloud and DevOps engineer. Bedrock, MCP and Terraform.

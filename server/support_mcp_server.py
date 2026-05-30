"""MCP server exposing a stub internal "support" system to AI agents.

Runs as an MCP stdio server by default, or with --selftest to exercise the
tools without an agent. Replace the in-memory DATA layer with your real
database or API. Every tool call is audit-logged.
"""
import argparse
import datetime as dt
import logging

from mcp.server.fastmcp import FastMCP

logging.basicConfig(level=logging.INFO, format="%(asctime)s mcp-audit %(message)s")
log = logging.getLogger("support-mcp")

mcp = FastMCP("support")

# --- stub data layer (replace with your real DB / API) --------------------
_CUSTOMERS = {
    "C-1001": {"id": "C-1001", "name": "Acme Corp", "plan": "enterprise"},
    "C-1002": {"id": "C-1002", "name": "Globex", "plan": "startup"},
}
_TICKETS = [
    {"id": "T-1", "customer_id": "C-1001", "subject": "Billing question", "status": "open"},
    {"id": "T-2", "customer_id": "C-1002", "subject": "API timeout", "status": "closed"},
]


@mcp.tool()
def lookup_customer(customer_id: str) -> dict:
    """Return the customer record for the given customer id."""
    log.info("lookup_customer id=%s", customer_id)
    customer = _CUSTOMERS.get(customer_id)
    if not customer:
        return {"error": f"customer {customer_id} not found"}
    return customer


@mcp.tool()
def search_tickets(query: str) -> list[dict]:
    """Search support tickets by free text in the subject."""
    log.info("search_tickets query=%r", query)
    needle = query.lower()
    return [t for t in _TICKETS if needle in t["subject"].lower()]


@mcp.tool()
def create_ticket(customer_id: str, subject: str, body: str) -> dict:
    """Create a support ticket. Write action, audit-logged."""
    ticket_id = f"T-{len(_TICKETS) + 1}"
    ticket = {
        "id": ticket_id,
        "customer_id": customer_id,
        "subject": subject,
        "body": body,
        "status": "open",
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    _TICKETS.append(ticket)
    log.info("create_ticket id=%s customer=%s subject=%r", ticket_id, customer_id, subject)
    return ticket


def _selftest() -> None:
    print(lookup_customer("C-1001"))
    print(search_tickets("billing"))
    print(create_ticket("C-1002", "Test ticket", "hello from selftest"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true", help="run the tools locally and exit")
    args = parser.parse_args()
    if args.selftest:
        _selftest()
    else:
        mcp.run()

class TicketingClient:
    """Stub ticketing client for creating tickets in Zendesk/Freshdesk/HubSpot without n8n."""

    def __init__(self):
        pass

    def create_ticket(self, title: str, description: str, metadata: dict | None = None) -> dict:
        # TODO: Implement provider-specific API call; return created ticket info
        return {"id": None, "status": "created"}

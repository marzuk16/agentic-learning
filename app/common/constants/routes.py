"""Every inbound route, as a full path. Routers and tests both use these."""

from typing import Final


class Routes:
    HEALTH: Final = "/health"
    HEALTH_READY: Final = "/health/ready"
    CHAT_STREAM: Final = "/chat/stream"
    DOCUMENTS_UPLOAD: Final = "/documents/upload"
    SEARCH: Final = "/search"
    WORKFLOWS_PLAN_REVIEW: Final = "/workflows/plan-review"


class Tags:
    """Section names in the generated API documentation."""

    HEALTH: Final = "Health"
    CHAT: Final = "Chat"
    DOCUMENTS: Final = "Documents"
    SEARCH: Final = "Search"
    WORKFLOWS: Final = "Workflows"

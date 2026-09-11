"""Application entrypoint."""

import uvicorn

from mail_assistant.config import get_settings


def main() -> None:
    """Start the AI Inbox Operations API server."""
    settings = get_settings()

    uvicorn.run(
        "mail_assistant.api:create_app",
        factory=True,
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()

"""FastAPI application — API server for AI Inbox Operations."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from mail_assistant import __version__
from mail_assistant.api.routes import auth, dashboard, health, intelligence, mailboxes, operations, threads
from mail_assistant.config import get_settings
from mail_assistant.core import setup_logging
from mail_assistant.core.database import close_engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — setup and teardown."""
    settings = get_settings()
    setup_logging(settings.log_level)
    yield
    await close_engine()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title="AI Inbox Operations",
        description="Semantic mailbox intelligence and operations layer",
        version=__version__,
        lifespan=lifespan,
    )

    # CORS — restrictive for MVP (localhost only)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            f"http://{settings.api_host}:{settings.api_port}",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["*"],
    )

    # Register routes
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(mailboxes.router)
    app.include_router(dashboard.router)
    app.include_router(intelligence.router)
    app.include_router(threads.router)
    app.include_router(operations.router)

    return app


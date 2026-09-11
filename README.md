# AI Inbox Operations

A production-grade AI system that integrates with a user's existing email provider and intelligently manages their mailbox. 

**Current Status:** Phase 0 (Project Foundation) is complete. The database, core schemas, configuration, and foundational API structure are built.

## Prerequisites

- [uv](https://github.com/astral-sh/uv) (Python package and project manager)
- Python 3.13+
- Docker and Docker Compose (for PostgreSQL and Redis)

## Getting Started

Follow these steps to run the project locally.

### 1. Start Infrastructure

Start the PostgreSQL and Redis containers in the background:

```bash
make docker-up
```

*To stop the infrastructure later, run `make docker-down`.*

### 2. Install Dependencies

Install all dependencies using `uv` (our fast package manager):

```bash
make dev
```

### 3. Configure Environment

Copy the example environment file and configure it:

```bash
cp .env.example .env
```

Open `.env` and fill in any required variables. For development, the defaults for database URLs and Redis will work out of the box with our Docker Compose setup.

### 4. Run Database Migrations

Apply the Alembic migrations to set up the database tables in PostgreSQL:

```bash
make migrate
```

### 5. Run the API Server

Start the FastAPI development server:

```bash
make run
```

The API will be available at `http://127.0.0.1:8000`. You can check the health endpoint at `http://127.0.0.1:8000/health`.

## Development Workflows

We use a `Makefile` to simplify common tasks. You can view all available commands by running:

```bash
make help
```

### Common Commands:

- `make check`: Runs both the code formatter (Ruff) and the test suite (Pytest).
- `make test`: Runs the unit tests.
- `make format`: Formats code and fixes linting issues.
- `make migrate-create MSG="your message"`: Auto-generates a new database migration when you update ORM models.

## Project Architecture (Phase 0)

- **Configuration (`src/mail_assistant/config.py`):** Pydantic Settings for environment variables.
- **Database (`src/mail_assistant/core/database.py`):** Async SQLAlchemy setup with `asyncpg`.
- **Models (`src/mail_assistant/core/models.py`):** PostgreSQL relational tables (12 tables defining Users, Mailboxes, Threads, Messages, Classifications, etc.).
- **Security (`src/mail_assistant/core/security.py`):** Fernet encryption for tokens and PII sanitizers for LLM safety.
- **Provider Protocol (`src/mail_assistant/providers/__init__.py`):** The abstract interface that our upcoming Gmail integration will implement.

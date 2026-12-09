# Phase 2: Historical Sync Walkthrough

This document explains how to test and verify the Phase 2 Gmail Historical Sync.

## Prerequisites

Ensure the following infrastructure is running:
1. PostgreSQL (Port 5433)
2. Redis (Port 6379)
3. API Server (Port 8000)
4. Background Worker (ARQ)

### Starting the Infrastructure
```bash
docker compose up -d postgres redis
uv run mail-assistant
```

### Starting the Worker
In a separate terminal, start the background ARQ worker:
```bash
uv run arq mail_assistant.workers.settings.WorkerSettings
```

## Running the Sync

1. **Authenticate a Mailbox**:
   Navigate to `http://127.0.0.1:8000/auth/gmail/start` in your browser. Complete the OAuth flow. Upon success, you will see a JSON response containing your `mailbox_id`.

2. **Trigger the Sync**:
   Use `curl` or the Swagger UI (`http://127.0.0.1:8000/docs`) to trigger the sync endpoint using your `mailbox_id`.
   ```bash
   curl -X POST http://127.0.0.1:8000/mailboxes/<YOUR_MAILBOX_ID>/sync
   ```

3. **Monitor Progress**:
   You can monitor the progress by querying the status endpoint:
   ```bash
   curl http://127.0.0.1:8000/mailboxes/<YOUR_MAILBOX_ID>/sync/status
   ```
   
   Alternatively, watch the logs of the ARQ worker terminal. You will see output such as:
   ```
   [info     ] Starting historical sync       mailbox_id=...
   [info     ] Fetching thread list page      mailbox_id=... page_token=None
   [info     ] Fetching thread list page      mailbox_id=... page_token=...
   [info     ] Sync completed successfully    mailbox_id=...
   ```

4. **Verify Database**:
   You can connect to your local PostgreSQL instance to verify the ingestion of threads, messages, and participants.
   ```bash
   docker compose exec postgres psql -U postgres -d postgres
   ```
   ```sql
   SELECT count(*) FROM threads;
   SELECT count(*) FROM messages;
   SELECT count(*) FROM participants;
   ```

# Gmail Sync Architecture

The Mail Assistant uses a robust, paginated, and idempotent synchronization engine to mirror Gmail mailboxes into a local PostgreSQL database for AI processing.

## Core Design Principles
1. **Read-Only Operation (Phase 2)**: The sync engine currently only reads data from Gmail. It never modifies, deletes, or archives emails.
2. **Idempotency**: All database inserts use `INSERT ... ON CONFLICT DO UPDATE`. This allows the sync engine to safely retry or re-process identical messages without duplicating data.
3. **Resiliency**: Network errors and Gmail API rate limits (HTTP 429) are gracefully handled using the `tenacity` retry library with exponential backoff.
4. **State Checkpointing**: The synchronization process is broken into manageable pages (batches of 50 threads). After each successful batch, a `SyncCheckpoint` is updated with the `next_page_token`. If the worker crashes, the process can resume exactly where it left off.

## Components

### 1. Gmail Provider (`GmailProvider`)
A high-level wrapper around the `googleapiclient` configured with OAuth 2.0 credentials. It exposes strictly typed methods to interact with the Gmail API.

### 2. Message Parser (`parser.py`)
Responsible for traversing the complex MIME tree of Gmail messages, extracting the plaintext/HTML body, and decoding base64url payloads. It leverages `email.utils` to parse standard headers (From, To, Cc, Bcc) into structured `Participant` records.

### 3. Sync Engine (`engine.py`)
The orchestrator. It executes the following loop:
1. Fetch a `SyncCheckpoint` for the mailbox. If none exists in progress, create one.
2. Fetch a page of up to 50 threads using `provider.list_threads()`.
3. For each thread, fetch its full details and messages via `provider.get_thread()`.
4. Upsert the thread and its messages into the database.
5. Extract and upsert `Participant` records (senders/recipients).
6. Commit the database transaction and update the checkpoint with the `next_page_token`.
7. Loop until all pages are consumed.

## Error Handling & Resumes

- **Rate Limits (HTTP 429)**: The `GmailProvider` automatically retries requests up to 5 times using exponential backoff when it encounters 429s or 5xx errors.
- **Worker Crashes**: If the background worker is killed mid-sync (OOM, restart, etc.), the uncommitted transaction is rolled back. The next time the sync is triggered, it will query the database for the last `in_progress` checkpoint and resume fetching from the saved `last_page_token`.

## Database Schema Highlights

- **`threads`**: Stores thread-level metadata (first/last message dates, subject, counts).
- **`messages`**: Stores individual message data, raw text, and linkage to threads.
- **`participants`**: A unique table of all email addresses encountered.
- **`message_participants`**: A mapping table linking messages to participants with their respective roles (from, to, cc, bcc).

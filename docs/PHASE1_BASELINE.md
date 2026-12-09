# Phase 1 Baseline

## 1. Existing Provider Protocol
Defined in `src/mail_assistant/providers/__init__.py`.
Includes:
- `MailProvider` abstract protocol defining:
  - `authenticate`, `get_profile`, `list_threads`, `get_thread`, `get_message`
  - `list_labels`, `create_label`, `modify_thread_labels`, `batch_modify_labels`, `list_history`
- Standardized return dataclasses: `RawThread`, `RawMessage`, `RawMessagePart`, `ThreadListPage`, `HistoryPage`.

## 2. Relevant Database Tables
Defined in `src/mail_assistant/core/models.py`.
- **`Mailbox`**: Stores `provider_type`, `provider_email`, OAuth tokens (`encrypted_refresh_token`, `encrypted_access_token`, `token_expires_at`), and `last_history_id`.
- **`Thread`**: Canonical representation. Stores `provider_thread_id`, `message_count`, `subject`, `is_in_inbox`, `provider_label_ids`, etc.
- **`Message`**: Individual messages. Stores `provider_message_id`, `thread_id`, `body_text`, `internal_date`, `provider_label_ids`.
- **`SyncCheckpoint`**: Stores resumable sync states like `sync_type`, `checkpoint_data`, `status`, `last_page_token`.

## 3. Existing Gmail-related Code
- Minimal structure: `src/mail_assistant/providers/gmail/__init__.py` exists but is empty.
- Gmail configuration (scopes, client_secrets_path) exists in `src/mail_assistant/config.py`.

## 4. Existing OAuth/Security Functionality
- `src/mail_assistant/core/security.py` has `encrypt_token` and `decrypt_token` using Fernet.
- `sanitize_text_for_llm` exists to clean HTML/MIME text.

## 5. Gaps Required for Gmail Integration
- **OAuth Flow**: `google_auth_oauthlib.flow` must be integrated into `api/routes/auth.py`.
- **Gmail Client Implementation**: `GmailProvider` must implement `MailProvider` using `google-api-python-client` or similar.
- **MIME Parsing**: Code to decode Gmail API's base64url payload, parse multipart messages, and extract plain text.
- **Sync Engine**: The orchestration to list threads, fetch messages iteratively, save to DB, and update `SyncCheckpoint`.

## 6. Implementation Plan for Phase 1
*See `implementation_plan.md` in the agent artifacts.*

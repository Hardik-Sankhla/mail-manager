"""Safe MIME parsing for Gmail messages."""

import base64
import email.utils
from typing import TypedDict, Any

from mail_assistant.core.security import sanitize_text_for_llm
from mail_assistant.providers import RawMessage, RawMessagePart


class ParsedParticipant(TypedDict):
    """Normalized email participant."""
    name: str | None
    email: str
    domain: str | None


class ParsedMessage(TypedDict):
    """Normalized output from parsing a RawMessage."""
    body_text: str
    message_id_header: str | None
    in_reply_to_header: str | None
    references_headers: list[str]
    from_participant: ParsedParticipant | None
    to_participants: list[ParsedParticipant]
    cc_participants: list[ParsedParticipant]
    bcc_participants: list[ParsedParticipant]
    subject: str | None
    has_attachments: bool


def _decode_body(data: str | None) -> str:
    if not data:
        return ""
    try:
        # Gmail uses base64url encoding
        padding = 4 - (len(data) % 4)
        if padding != 4:
            data += "=" * padding
        return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
    except Exception:
        return ""


def _extract_text_and_html(part: RawMessagePart, text_parts: list[str], html_parts: list[str]) -> None:
    if part.mime_type == "text/plain" and part.body_data:
        text_parts.append(_decode_body(part.body_data))
    elif part.mime_type == "text/html" and part.body_data:
        html_parts.append(_decode_body(part.body_data))

    for child in part.parts:
        _extract_text_and_html(child, text_parts, html_parts)


def _parse_address_list(header_value: str | None) -> list[ParsedParticipant]:
    if not header_value:
        return []
    
    participants = []
    parsed_list = email.utils.getaddresses([header_value])
    for name, addr in parsed_list:
        if not addr:
            continue
        addr = addr.lower().strip()
        domain = addr.split("@")[-1] if "@" in addr else None
        
        participants.append({
            "name": name.strip() if name else None,
            "email": addr,
            "domain": domain,
        })
    return participants


def parse_gmail_message(message: RawMessage) -> ParsedMessage:
    """Safely parse a raw Gmail message into normalized data."""
    text_parts: list[str] = []
    html_parts: list[str] = []
    has_attachments = False

    def _check_attachments(p: RawMessagePart):
        nonlocal has_attachments
        if p.filename:
            has_attachments = True
        for c in p.parts:
            _check_attachments(c)

    if message.payload:
        _extract_text_and_html(message.payload, text_parts, html_parts)
        _check_attachments(message.payload)

    # Fallback to HTML if no plain text
    final_text = ""
    if text_parts:
        final_text = "\n\n".join(text_parts)
    elif html_parts:
        final_text = "\n\n".join(html_parts)

    sanitized_text = sanitize_text_for_llm(final_text)

    # Extract headers
    headers = {h.name.lower(): h.value for h in message.headers}
    if message.payload:
        for h in message.payload.headers:
            headers[h.name.lower()] = h.value

    references = headers.get("references", "")
    ref_list = [r.strip() for r in references.split()] if references else []

    from_list = _parse_address_list(headers.get("from"))
    from_participant = from_list[0] if from_list else None

    return {
        "body_text": sanitized_text,
        "message_id_header": headers.get("message-id"),
        "in_reply_to_header": headers.get("in-reply-to"),
        "references_headers": ref_list,
        "from_participant": from_participant,
        "to_participants": _parse_address_list(headers.get("to")),
        "cc_participants": _parse_address_list(headers.get("cc")),
        "bcc_participants": _parse_address_list(headers.get("bcc")),
        "subject": headers.get("subject"),
        "has_attachments": has_attachments,
    }

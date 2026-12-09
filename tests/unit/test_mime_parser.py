"""Tests for Gmail MIME parsing."""

import base64
from mail_assistant.providers import RawMessage, RawMessagePart, RawMessageHeader
from mail_assistant.providers.gmail.parser import parse_gmail_message


def test_parse_gmail_message_simple_text():
    # Encode 'Hello World'
    body_data = base64.urlsafe_b64encode(b"Hello World").decode("utf-8")

    msg = RawMessage(
        id="m1",
        thread_id="t1",
        headers=[
            RawMessageHeader("Subject", "Test Subject"),
            RawMessageHeader("From", "sender@example.com"),
            RawMessageHeader("Message-ID", "<m1@example.com>"),
        ],
        payload=RawMessagePart(
            mime_type="text/plain",
            body_data=body_data,
        ),
    )

    parsed = parse_gmail_message(msg)

    assert parsed["body_text"] == "Hello World"
    assert parsed["subject"] == "Test Subject"
    assert parsed["from_header"] == "sender@example.com"
    assert parsed["message_id_header"] == "<m1@example.com>"
    assert not parsed["has_attachments"]

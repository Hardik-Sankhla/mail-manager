"""Unit tests for Pydantic schemas — validation and data contracts."""

import pytest
from pydantic import ValidationError

from mail_assistant.core.schemas import (
    ActionCommand,
    HealthResponse,
    ThreadClassificationOutput,
)


class TestThreadClassificationOutput:
    """Test the LLM classification output schema."""

    def test_valid_classification(self, sample_classification):
        """Valid classification should parse without error."""
        assert sample_classification.domain == "work"
        assert sample_classification.importance == "medium"
        assert sample_classification.classification_confidence == "high"

    def test_rejects_invalid_importance(self):
        """Invalid importance value should be rejected."""
        with pytest.raises(ValidationError):
            ThreadClassificationOutput(
                subject_summary="Test",
                conversation_summary="Test",
                domain="work",
                intent="request",
                relationship="colleague",
                importance="super_important",  # Invalid
                urgency="soon",
                actionability="reply_required",
                workflow_state="active",
                classification_confidence="high",
                confidence_explanation="Test",
            )

    def test_rejects_invalid_confidence(self):
        """Invalid confidence level should be rejected."""
        with pytest.raises(ValidationError):
            ThreadClassificationOutput(
                subject_summary="Test",
                conversation_summary="Test",
                domain="work",
                intent="request",
                relationship="colleague",
                importance="medium",
                urgency="soon",
                actionability="reply_required",
                workflow_state="active",
                classification_confidence="very_high",  # Invalid — must be high/medium/low
                confidence_explanation="Test",
            )

    def test_allows_optional_fields(self):
        """Optional fields should default to None/empty."""
        classification = ThreadClassificationOutput(
            subject_summary="Test",
            conversation_summary="Test",
            domain="work",
            intent="notification",
            relationship="automated_system",
            importance="low",
            urgency="none",
            actionability="none",
            workflow_state="completed",
            classification_confidence="high",
            confidence_explanation="Automated notification",
        )
        assert classification.required_action is None
        assert classification.recommended_destination is None
        assert classification.classification_evidence == []

    def test_serialization_roundtrip(self, sample_classification):
        """Classification should serialize to JSON and back."""
        json_str = sample_classification.model_dump_json()
        restored = ThreadClassificationOutput.model_validate_json(json_str)
        assert restored.domain == sample_classification.domain
        assert restored.importance == sample_classification.importance


class TestActionCommand:
    """Test action command schema."""

    def test_rejects_invalid_action_type(self):
        """Invalid action types should be rejected."""
        import uuid

        with pytest.raises(ValidationError):
            ActionCommand(
                action_type="DELETE",  # Not in allowed list
                thread_id=uuid.uuid4(),
                provider_thread_id="thread_001",
            )

    def test_valid_label_action(self):
        """Valid LABEL action should pass validation."""
        import uuid

        cmd = ActionCommand(
            action_type="LABEL",
            thread_id=uuid.uuid4(),
            provider_thread_id="thread_001",
            label_name="Work",
            label_id="Label_1",
        )
        assert cmd.action_type == "LABEL"


class TestHealthResponse:
    """Test health check response."""

    def test_healthy_response(self):
        """Healthy system produces ok status."""
        resp = HealthResponse(version="0.1.0", database="ok", redis="ok")
        assert resp.status == "ok"

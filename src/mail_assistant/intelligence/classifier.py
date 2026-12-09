import json
import logging
from typing import List, Dict, Any

from google import genai
from google.genai import types

from mail_assistant.config import get_settings
from mail_assistant.intelligence.schemas import ThreadClassification
from mail_assistant.intelligence.prompts import CLASSIFICATION_SYSTEM_PROMPT

logger = logging.getLogger(__name__)

class ThreadClassifier:
    """Service to classify email threads using Gemini."""

    def __init__(self):
        settings = get_settings()
        # Initialize the new google-genai Client
        # It automatically picks up GEMINI_API_KEY from environment variables
        api_key = settings.gemini_api_key.get_secret_value() if settings.gemini_api_key else None
        self.client = genai.Client(api_key=api_key)
        self.model_name = "gemini-3.7-flash"

    def _format_thread_contents(self, thread_subject: str, messages: List[Dict[str, Any]]) -> str:
        """Format the thread messages into a chronological textual representation."""
        output = []
        output.append(f"Subject: {thread_subject or '(No Subject)'}")
        output.append("-" * 40)
        
        for msg in messages:
            output.append(f"From: {msg.get('from_email')}")
            output.append(f"Date: {msg.get('internal_date')}")
            output.append("Body:")
            output.append(msg.get('body_text') or msg.get('body_snippet') or '(Empty Body)')
            output.append("-" * 40)
            
        return "\n".join(output)

    def classify_thread(self, thread_subject: str, messages: List[Dict[str, Any]]) -> ThreadClassification:
        """Classify a thread based on its messages using Gemini Structured Output."""
        
        thread_content = self._format_thread_contents(thread_subject, messages)
        
        config = types.GenerateContentConfig(
            system_instruction=CLASSIFICATION_SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=ThreadClassification,
            temperature=0.0,
        )

        logger.info(f"Sending thread to Gemini for classification: '{thread_subject}'")
        
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=thread_content,
                config=config
            )
            
            # The google-genai SDK when given a Pydantic response_schema 
            # might return parsed objects via `response.parsed`, or we parse response.text
            try:
                # If the SDK parsed it automatically (depending on SDK version)
                if hasattr(response, 'parsed') and response.parsed is not None:
                    return response.parsed
                # Fallback to json parsing
                return ThreadClassification.model_validate_json(response.text)
            except Exception as e:
                logger.error(f"Failed to parse Gemini output as ThreadClassification: {e}")
                logger.debug(f"Raw Gemini output: {response.text}")
                raise

        except Exception as e:
            logger.error(f"Gemini API error during classification: {e}")
            raise

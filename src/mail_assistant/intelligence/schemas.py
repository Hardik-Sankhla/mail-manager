from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field

class IntentEnum(str, Enum):
    UPDATE = "UPDATE"
    REQUEST = "REQUEST"
    INQUIRY = "INQUIRY"
    ANNOUNCEMENT = "ANNOUNCEMENT"
    TRANSACTION = "TRANSACTION"
    NEWSLETTER = "NEWSLETTER"
    SOCIAL = "SOCIAL"
    ALERT = "ALERT"
    PERSONAL = "PERSONAL"
    OTHER = "OTHER"

class RelationshipTypeEnum(str, Enum):
    COLLEAGUE = "COLLEAGUE"
    CLIENT = "CLIENT"
    VENDOR = "VENDOR"
    SERVICE = "SERVICE"
    FRIEND = "FRIEND"
    UNKNOWN = "UNKNOWN"

class ImportanceEnum(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    NONE = "NONE"

class UrgencyEnum(str, Enum):
    URGENT = "URGENT"
    SOON = "SOON"
    ROUTINE = "ROUTINE"
    NONE = "NONE"

class ActionabilityEnum(str, Enum):
    REPLY_REQUIRED = "REPLY_REQUIRED"
    TASK_GENERATED = "TASK_GENERATED"
    REVIEW_NEEDED = "REVIEW_NEEDED"
    INFO_ONLY = "INFO_ONLY"
    NO_ACTION = "NO_ACTION"

class WorkflowStateEnum(str, Enum):
    NEEDS_YOU = "NEEDS_YOU"
    WAITING = "WAITING"
    UPCOMING = "UPCOMING"
    REVIEW_QUEUE = "REVIEW_QUEUE"
    ARCHIVE_READY = "ARCHIVE_READY"
    IGNORED = "IGNORED"

class ClassificationConfidenceEnum(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

class RiskLevelEnum(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    NONE = "NONE"

class ThreadClassification(BaseModel):
    """The structured output format for Gemini's classification of an email thread."""
    
    intent: IntentEnum = Field(description="The primary intent of the email thread.")
    relationship_type: RelationshipTypeEnum = Field(description="The inferred relationship with the sender.")
    importance: ImportanceEnum = Field(description="How important this thread is to the user.")
    urgency: UrgencyEnum = Field(description="How urgently this thread needs attention.")
    actionability: ActionabilityEnum = Field(description="What kind of action is required from the user.")
    workflow_state: WorkflowStateEnum = Field(description="The recommended inbox category/state for this thread.")
    
    required_action: Optional[str] = Field(description="A short description of the action required, if any.")
    
    subject_summary: str = Field(description="A concise, normalized 1-sentence summary of the subject.")
    conversation_summary: str = Field(description="A summary of the conversation so far, focusing on decisions and next steps.")
    
    classification_confidence: ClassificationConfidenceEnum = Field(description="How confident the model is in its classification.")
    confidence_explanation: Optional[str] = Field(description="Brief explanation of why this confidence level was chosen.")
    classification_evidence: List[str] = Field(default_factory=list, description="Specific quotes or signals from the email justifying the classification.")
    
    risk_level: RiskLevelEnum = Field(description="Any detected risks (e.g. phishing, urgent deadline missed, tone escalation).")
    recommended_destination: Optional[str] = Field(description="A suggested folder or label name.")
    recommended_actions: List[str] = Field(default_factory=list, description="A list of suggested next steps or macro actions.")

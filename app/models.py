"""
Voice Connection App — Pydantic Models
Structured schemas for voice intents, n8n payloads, and API responses.
"""
from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


# --- Intent Categories ---

class IntentCategory(str, Enum):
    FOOD_ORDER = "food_order"
    TAXI = "taxi"
    DELIVERY = "delivery"
    SHOPPING = "shopping"
    ESCROW = "escrow"
    WALLET = "wallet"
    HANDYMAN = "handyman"
    PHARMACY = "pharmacy"
    RECOMMENDATION = "recommendation"
    GIFT = "gift"
    STATUS = "status"
    PUDO_CHECKIN = "pudo_checkin"
    PUDO_CHECKOUT = "pudo_checkout"
    DOCUMENT = "document"
    UNKNOWN = "unknown"


class ServiceProvider(str, Enum):
    WOLT = "wolt"
    GLOVO = "glovo"
    BOLT = "bolt"
    YANDEX = "yandex"
    MISTER_MASTER = "mister_master"
    POSTA_GE = "posta_ge"
    ALIBABU = "alibabu"
    ESCROW = "escrow"


# --- Request Schemas ---

class VoiceIntentRequest(BaseModel):
    """Incoming voice transcription for intent parsing."""
    text: str = Field(..., description="Transcribed voice text", min_length=1, max_length=2000)
    language: str = Field(default="en", description="Language code (en, ka)")
    user_id: Optional[str] = Field(default=None, description="Alibabu user ID")
    session_id: Optional[str] = Field(default=None, description="Voice session ID")
    metadata: Optional[dict] = Field(default=None, description="Additional context")


class PUDOEventRequest(BaseModel):
    """PUDO logistics event for n8n document extraction."""
    event_type: str = Field(..., description="checkin | checkout | transfer | exception")
    parcel_id: str = Field(..., description="Parcel tracking ID")
    location_id: str = Field(..., description="PUDO point location ID")
    operator_id: Optional[str] = Field(default=None, description="Operator user ID")
    notes: Optional[str] = Field(default=None, description="Voice-transcribed notes")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# --- Response Schemas ---

class ParsedIntent(BaseModel):
    """Result of intent parsing — sent to n8n and returned to client."""
    category: IntentCategory
    provider: Optional[ServiceProvider] = None
    confidence: float = Field(ge=0.0, le=1.0, description="Match confidence 0-1")
    extracted_query: Optional[str] = Field(default=None, description="Cleaned search query")
    deep_link: Optional[str] = Field(default=None, description="App deep link if available")
    search_url: Optional[str] = Field(default=None, description="Web fallback URL")
    original_text: str
    language: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class N8NWebhookPayload(BaseModel):
    """Structured payload sent to n8n for document extraction."""
    source: str = "alibabu_voice_commander"
    event_type: str = Field(..., description="intent | pudo_event | document")
    intent: Optional[ParsedIntent] = None
    pudo_event: Optional[PUDOEventRequest] = None
    raw_text: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class VoiceIntentResponse(BaseModel):
    """API response to the Voice Commander client."""
    success: bool
    intent: ParsedIntent
    n8n_dispatched: bool = False
    message: str = ""

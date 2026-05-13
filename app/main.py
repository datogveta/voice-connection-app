"""
Alibabu Voice Connection App — FastAPI Application
===================================================
Standalone SaaS API that bridges the Alibabu Voice Commander
with n8n for automated document extraction and logistics orchestration.

Endpoints:
    POST /api/v1/voice/parse       — Parse voice text → structured intent → n8n
    POST /api/v1/pudo/event        — Log PUDO logistics event → n8n
    GET  /api/v1/health            — Health check
    GET  /api/v1/intents           — List supported intent categories
    GET  /                         — API landing page
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .models import (
    IntentCategory,
    PUDOEventRequest,
    VoiceIntentRequest,
    VoiceIntentResponse,
)
from .n8n_connector import n8n
from .voice_commander import parse_intent

# Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)


# --- Lifespan ---

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown hooks."""
    logger.info("🚀 %s v%s starting...", settings.APP_NAME, settings.APP_VERSION)
    logger.info("📡 n8n endpoint: %s", settings.N8N_WEBHOOK_URL)
    yield
    logger.info("🛑 Shutting down — closing n8n connector...")
    await n8n.close()


# --- App ---

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Voice-driven intent parsing and document extraction API. "
        "Bridges the Alibabu Voice Commander with n8n for autonomous "
        "logistics documentation and structured filing."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Routes ---

@app.get("/", tags=["Root"])
async def root():
    """API landing page."""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "operational",
        "docs": "/docs",
        "endpoints": {
            "parse_voice": "POST /api/v1/voice/parse",
            "pudo_event": "POST /api/v1/pudo/event",
            "health": "GET /api/v1/health",
            "intents": "GET /api/v1/intents",
        },
    }


@app.get("/api/v1/health", tags=["Health"])
async def health_check():
    """Health check for Azure App Service probes."""
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "n8n_endpoint": settings.N8N_WEBHOOK_URL,
    }


@app.get("/api/v1/intents", tags=["Voice"])
async def list_intents():
    """List all supported intent categories."""
    return {
        "categories": [c.value for c in IntentCategory],
        "count": len(IntentCategory),
    }


@app.post("/api/v1/voice/parse", response_model=VoiceIntentResponse, tags=["Voice"])
async def parse_voice(request: VoiceIntentRequest):
    """
    Parse voice-transcribed text into a structured intent and dispatch to n8n.

    Flow:
    1. Regex pattern matching (English + Georgian)
    2. Build structured intent with provider + deep links
    3. POST structured payload to n8n webhook
    4. Return intent + n8n dispatch status to client
    """
    try:
        # Step 1: Parse intent
        intent = parse_intent(request.text, request.language)
        logger.info(
            "Parsed intent: %s (confidence=%.2f, provider=%s)",
            intent.category.value,
            intent.confidence,
            intent.provider.value if intent.provider else "none",
        )

        # Step 2: Dispatch to n8n
        n8n_result = await n8n.dispatch_intent(
            intent=intent,
            user_id=request.user_id,
            session_id=request.session_id,
        )

        return VoiceIntentResponse(
            success=True,
            intent=intent,
            n8n_dispatched=n8n_result.get("success", False),
            message=f"Intent '{intent.category.value}' parsed and dispatched."
            if n8n_result.get("success")
            else f"Intent parsed; n8n dispatch failed: {n8n_result.get('error', 'unknown')}",
        )

    except Exception as e:
        logger.error("Voice parse error: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/pudo/event", tags=["PUDO"])
async def log_pudo_event(event: PUDOEventRequest):
    """
    Log a PUDO logistics event and dispatch to n8n for document extraction.

    Supported event types: checkin, checkout, transfer, exception.
    """
    try:
        result = await n8n.dispatch_pudo_event(
            event=event,
            user_id=event.operator_id,
        )

        return {
            "success": True,
            "event_type": event.event_type,
            "parcel_id": event.parcel_id,
            "n8n_dispatched": result.get("success", False),
            "message": "PUDO event logged and dispatched to n8n."
            if result.get("success")
            else f"Event logged; n8n error: {result.get('error', 'unknown')}",
        }

    except Exception as e:
        logger.error("PUDO event error: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))

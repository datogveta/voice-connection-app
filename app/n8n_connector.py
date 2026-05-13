"""
Voice Connection App — n8n Webhook Connector
Dispatches structured intent payloads to the tradolive n8n instance
for automated document extraction and filing.
"""
import logging
from datetime import datetime
from typing import Optional

import httpx

from .config import settings
from .models import (
    N8NWebhookPayload,
    ParsedIntent,
    PUDOEventRequest,
)

logger = logging.getLogger(__name__)


class N8NConnector:
    """Manages communication with the n8n webhook endpoint."""

    def __init__(self, webhook_url: Optional[str] = None, secret: Optional[str] = None):
        self.webhook_url = webhook_url or settings.N8N_WEBHOOK_URL
        self.secret = secret or settings.N8N_WEBHOOK_SECRET
        self._client = httpx.AsyncClient(timeout=15.0)

    async def dispatch_intent(
        self,
        intent: ParsedIntent,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> dict:
        """
        Send a parsed voice intent to n8n for document extraction.

        Returns:
            dict with 'success', 'status_code', and optional 'response' or 'error'.
        """
        payload = N8NWebhookPayload(
            event_type="intent",
            intent=intent,
            raw_text=intent.original_text,
            user_id=user_id,
            session_id=session_id,
            timestamp=datetime.utcnow(),
        )
        return await self._send(payload)

    async def dispatch_pudo_event(
        self,
        event: PUDOEventRequest,
        user_id: Optional[str] = None,
    ) -> dict:
        """
        Send a PUDO logistics event to n8n for structured documentation.

        Returns:
            dict with 'success', 'status_code', and optional 'response' or 'error'.
        """
        payload = N8NWebhookPayload(
            event_type="pudo_event",
            pudo_event=event,
            raw_text=event.notes,
            user_id=user_id,
            timestamp=datetime.utcnow(),
        )
        return await self._send(payload)

    async def _send(self, payload: N8NWebhookPayload) -> dict:
        """Internal: POST the payload to the n8n webhook."""
        headers = {"Content-Type": "application/json"}
        if self.secret:
            headers["X-Webhook-Secret"] = self.secret

        try:
            logger.info(
                "Dispatching %s to n8n: %s",
                payload.event_type,
                self.webhook_url,
            )

            response = await self._client.post(
                self.webhook_url,
                content=payload.model_dump_json(),
                headers=headers,
            )

            if response.status_code in (200, 201, 202):
                logger.info("n8n accepted payload (HTTP %d)", response.status_code)
                return {
                    "success": True,
                    "status_code": response.status_code,
                    "response": response.text,
                }
            else:
                logger.warning(
                    "n8n returned HTTP %d: %s",
                    response.status_code,
                    response.text[:200],
                )
                return {
                    "success": False,
                    "status_code": response.status_code,
                    "error": response.text[:500],
                }

        except httpx.TimeoutException:
            logger.error("n8n webhook timeout: %s", self.webhook_url)
            return {"success": False, "status_code": 0, "error": "Timeout"}

        except httpx.ConnectError as e:
            logger.error("n8n connection failed: %s", str(e))
            return {"success": False, "status_code": 0, "error": f"Connection error: {e}"}

        except Exception as e:
            logger.error("n8n dispatch failed: %s", str(e))
            return {"success": False, "status_code": 0, "error": str(e)}

    async def close(self):
        """Close the underlying HTTP client."""
        await self._client.aclose()


# Module-level singleton
n8n = N8NConnector()

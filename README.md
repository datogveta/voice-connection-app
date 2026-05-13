# 🗣️ Alibabu Voice Connection App

**Voice-driven intent parsing & n8n document extraction API — Azure Marketplace ready.**

[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)](https://fastapi.tiangolo.com)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue)](https://docker.com)
[![Azure](https://img.shields.io/badge/Azure-Marketplace-0078D4)](https://azure.microsoft.com)

## Overview

The Voice Connection App is a standalone SaaS extraction of the [Alibabu](https://alibabu.ge) Voice Commander — a bilingual (English/Georgian) voice intent router that:

1. **Parses** natural-language voice commands into structured intents
2. **Routes** to 6 service providers (Wolt, Glovo, Bolt, Yandex, MisterMaster, Posta.ge)
3. **Dispatches** structured JSON payloads to [n8n](https://n8n.io) for automated document extraction
4. **Logs** PUDO logistics events for autonomous filing

## Architecture

```
Voice Input → FastAPI /api/v1/voice/parse
                    ↓
            Voice Commander Engine
         (14 EN + 9 KA regex patterns)
                    ↓
              ParsedIntent
         ┌──────────┴──────────┐
    Deep Link            n8n Webhook
  (Wolt/Bolt/etc)    (Document Filing)
```

## Quick Start

```bash
# Clone
git clone https://github.com/neostreamgit/voice-connection-app.git
cd voice-connection-app

# Install
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env with your n8n webhook URL

# Run
uvicorn app.main:app --reload --port 8000
```

API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

## Docker

```bash
docker build -t voice-connection-app .
docker run -p 8000:8000 --env-file .env voice-connection-app
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Landing page |
| `GET` | `/api/v1/health` | Health check (Azure probes) |
| `GET` | `/api/v1/intents` | List supported categories |
| `POST` | `/api/v1/voice/parse` | Parse voice → intent → n8n |
| `POST` | `/api/v1/pudo/event` | Log PUDO event → n8n |

## Example Request

```bash
curl -X POST http://localhost:8000/api/v1/voice/parse \
  -H "Content-Type: application/json" \
  -d '{"text": "Order sushi from Wolt", "language": "en"}'
```

Response:
```json
{
  "success": true,
  "intent": {
    "category": "food_order",
    "provider": "wolt",
    "confidence": 0.85,
    "deep_link": "wolt://",
    "search_url": "https://wolt.com/en/geo/tbilisi/search?q=sushi from Wolt"
  },
  "n8n_dispatched": true
}
```

## Supported Intent Categories

| Category | Providers | Languages |
|----------|-----------|-----------|
| 🍣 Food Order | Wolt, Glovo | EN, KA |
| 🚕 Taxi | Bolt, Yandex | EN, KA |
| 🔧 Handyman | MisterMaster | EN, KA |
| 💊 Pharmacy | Glovo | EN, KA |
| 🛡️ Escrow | Alibabu | EN, KA |
| 💰 Wallet | Alibabu | EN, KA |
| 🎁 Gift | Alibabu | EN, KA |
| 📦 Status | Alibabu | EN, KA |
| 📄 Document | Alibabu | EN, KA |
| 📦 PUDO Check-in/out | Alibabu | EN |

## Azure Deployment

This app is packaged for Azure App Service:

```bash
az webapp up --name voice-connection-app --resource-group alibabu-rg --runtime PYTHON:3.11
```

Or use the Dockerfile for containerized deployment.

## License

© 2026 Alibabu — Sovereign Digital Utility

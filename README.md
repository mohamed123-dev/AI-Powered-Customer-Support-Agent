# AI-Powered Customer Support Agent

A modular Flask API with FAISS vector search, OpenAI GPT integration, and n8n workflows for multi-channel customer support automation.

## Features
- Multi-channel via n8n (Gmail, Twilio WhatsApp, Slack, web chat)
- Knowledge retrieval using FAISS + OpenAI embeddings
- Response generation with GPT
- Confidence-based auto-reply vs. escalation
- Logging to PostgreSQL and MongoDB
- Dockerized services + n8n

## Architecture
- Flask API: `/message`, `/train`, `/analytics`
- FAISS index on disk (`FAISS_INDEX_DIR`)
- PostgreSQL for structured logs, MongoDB for analytics
- n8n handles triggers, escalations, and weekly email reports

## Setup

### 1) Environment
Create `.env` with keys (or edit `.env.docker`):

```
SECRET_KEY=change-me
OPENAI_API_KEY=sk-...
DB_URL=postgresql+psycopg2://support:support@localhost:5432/support
MONGO_URL=mongodb://localhost:27017
MONGO_DB=support
FAISS_INDEX_DIR=faiss_index
EMBEDDING_MODEL=text-embedding-3-small
GPT_MODEL=gpt-4o-mini
CONFIDENCE_THRESHOLD=0.65
```

### 2) Run with Docker

```
cd docker
# On Windows PowerShell, run:
docker compose up --build
```

API: http://localhost:8000
n8n: http://localhost:5678

### 3) Train the Knowledge Base

POST `/train`
```
{
  "docs": [
    {"id": 1, "text": "You can track orders at https://example.com/track", "meta": {"source": "faq"}},
    {"id": 2, "text": "Refunds take 5-7 business days.", "meta": {"source": "policy"}}
  ]
}
```

### 4) Send a Message

POST `/message`
```
{
  "channel": "web",
  "user_id": "user-123",
  "text": "Where is my order #456?"
}
```

The API embeds the question, searches FAISS, builds a prompt with context, generates an answer, and returns a decision: `auto` or `escalate`.

### 5) Analytics

GET `/analytics?days=7`

Returns counts, escalation rate, and average confidence.

### 6) Channel Setup in n8n

- Gmail: Add Gmail node (OAuth2) with trigger "New Email", map subject/body to `{user_id, text}` (e.g., user_id=email address) and connect to "Send to API".
- Twilio WhatsApp: Use "Webhook" node as Twilio webhook target; map `From` as `user_id`, `Body` as `text`, set channel to `whatsapp`.
- Slack: Use Slack Events (App Bot) and subscribe to message channels; map `event.user` to `user_id`, `event.text` to `text`, set channel `slack`.
- Web chat: Point your frontend to the provided webhook path `/webhook/webchat` and include `{user_id, text}`.
- Escalation: Configure Zendesk/Freshdesk/HubSpot node with credentials. The IF node routes `decision == escalate` to ticket creation and a Slack notification.

Weekly report: The Cron node triggers GET `/analytics`, then an Email node sends a summary to your ops list.

## n8n Workflow
Import `n8n/workflow.json` in n8n.
- Triggers: Gmail (new email), Twilio WhatsApp (webhook), Slack (events), webhook for website chat.
- Each trigger posts message to `POST http://api:8000/message` with `X-API-Key` header from env.
- Auto replies: If decision is `auto`, replies on the originating channel (Slack/Email/WhatsApp).
- Escalations: If `escalate`, create ticket via Zendesk/Freshdesk/HubSpot and notify Slack.
- Weekly Cron triggers a report that calls `/analytics` and emails a summary.

## Security
- API keys in `.env`
- Validate inputs with Pydantic
- Sanitize and log minimally

## Extending Channels
Add a new n8n trigger; map incoming payload to `{channel, user_id, text, metadata}` then POST to `/message`.

## Local Dev (optional)
```
python -m venv .venv
. .venv/Scripts/Activate.ps1
pip install -r requirements.txt
$env:FLASK_ENV="development"; python -m app.main
```

Quick demo
```
$env:OPENAI_API_KEY="sk-..."; $env:DB_URL="sqlite:///support.db"; $env:MONGO_URL="mongodb://localhost:27017"; $env:MONGO_DB="support"; $env:FAISS_INDEX_DIR="faiss_index"; $env:CONFIDENCE_THRESHOLD="0.65"; python scripts/demo_client.py
```

## Next steps
- Add unit/integration tests for FAISS search and API endpoints.
- Add optional direct ticketing API adapter (Zendesk/Freshdesk/HubSpot) for non-n8n escalations.
- Add rate limiting and API key auth for API routes.
- Add deduplication/versioning for FAISS metadata lines to prevent index/meta mismatch on rebuild.
- Add CRM integration for order lookups when order numbers present.
- Add Alembic migrations for SQL schema evolution.

Alembic quickstart (optional):
```
pip install alembic
alembic init migrations
# Edit alembic.ini sqlalchemy.url to match DB_URL or set env var at runtime
# In env.py, import Base from app.models.models and target_metadata = Base.metadata
alembic revision -m "init"
alembic upgrade head
```

from flask import Blueprint, request, jsonify, current_app
from pydantic import BaseModel, Field, ValidationError
from typing import Optional, List, Dict
from ..services.db import get_db_session, get_mongo_db
from ..utils.auth import require_api_key
from ..services.faiss_store import FaissStore
from ..services.llm import generate_response
from ..models.models import Base, Conversation, Message
from sqlalchemy import text
from sqlalchemy.orm import Session
import os

api_bp = Blueprint("api", __name__)


class MessageIn(BaseModel):
    channel: str = Field(..., description="slack|whatsapp|email|web")
    user_id: str
    text: str
    metadata: Optional[Dict] = None


class TrainIn(BaseModel):
    docs: List[Dict]  # {text, meta}


class AnalyticsQuery(BaseModel):
    days: int = 7


# Tables are created at app startup in app.main


@api_bp.post("/message")
def handle_message():
    require_api_key()
    try:
        payload = MessageIn(**request.json)
    except ValidationError as e:
        return jsonify({"error": e.errors()}), 400

    # Log to SQL
    session: Session = get_db_session()
    conv = Conversation(channel=payload.channel, user_id=payload.user_id)

    try:
        session.add(conv)
        session.flush()
        msg = Message(conversation_id=conv.id, sender="user", content=payload.text, metadata=payload.metadata)
        session.add(msg)
        session.commit()
    except Exception as ex:
        session.rollback()
        return jsonify({"error": str(ex)}), 500
    finally:
        session.close()

    # Retrieve context
    fs = FaissStore(current_app.config["FAISS_INDEX_DIR"])
    results = fs.search(payload.text, k=5)
    context_snippets = [r[1].get("text", "") for r in results]
    context = "\n\n".join(context_snippets)

    # Simple confidence: top score threshold
    top_score = results[0][0] if results else 0.0
    threshold = current_app.config["CONFIDENCE_THRESHOLD"]

    prompt = f"Context:\n{context}\n\nUser: {payload.text}\n\nProvide a concise, professional answer. If order numbers appear, ask for confirmation and check CRM if available."
    ai_text = generate_response(prompt)

    decision = "auto" if top_score >= threshold else "escalate"

    # Store full transcript also in Mongo for analytics
    mongo = get_mongo_db()
    from datetime import datetime
    mongo.conversations.insert_one({
        "conversation_id": conv.id,
        "channel": payload.channel,
        "user_id": payload.user_id,
        "user_text": payload.text,
        "ai_text": ai_text,
        "confidence": top_score,
        "decision": decision,
        "context_ids": [r[1].get("id") for r in results],
        "created_at": datetime.utcnow(),
    })

    if decision == "escalate":
        # n8n can pick this up via webhook or we can call ticket API here. For now, return signal.
        return jsonify({
            "conversation_id": conv.id,
            "response": ai_text,
            "confidence": top_score,
            "decision": "escalate",
            "note": "Confidence below threshold; escalate via n8n to human/ticketing.",
        })

    # Save AI response message
    session = get_db_session()
    try:
        msg_ai = Message(conversation_id=conv.id, sender="agent", content=ai_text, metadata={"confidence": top_score})
        session.add(msg_ai)
        session.commit()
    except Exception:
        session.rollback()
    finally:
        session.close()

    return jsonify({
        "conversation_id": conv.id,
        "response": ai_text,
        "confidence": top_score,
        "decision": "auto",
    })


@api_bp.post("/train")
def train_kb():
    require_api_key()
    try:
        payload = TrainIn(**request.json)
    except ValidationError as e:
        return jsonify({"error": e.errors()}), 400

    texts = []
    metas = []
    for i, d in enumerate(payload.docs):
        text = d.get("text", "").strip()
        if not text:
            continue
        meta = {**d.get("meta", {}), "id": d.get("id", i), "text": text}
        texts.append(text)
        metas.append(meta)

    fs = FaissStore(current_app.config["FAISS_INDEX_DIR"])
    fs.add_texts(texts, metas)

    return jsonify({"added": len(texts)})


@api_bp.get("/analytics")
def analytics():
    require_api_key()
    try:
        q = AnalyticsQuery(**request.args)
    except ValidationError as e:
        return jsonify({"error": e.errors()}), 400

    mongo = get_mongo_db()
    days = int(q.days)
    from datetime import datetime, timedelta
    since = datetime.utcnow() - timedelta(days=days)

    convs = list(mongo.conversations.find({"created_at": {"$gte": since}}))
    total = len(convs)
    escalations = sum(1 for c in convs if c.get("decision") == "escalate")
    avg_conf = sum(c.get("confidence", 0) for c in convs) / total if total else 0

    return jsonify({
        "total": total,
        "escalations": escalations,
        "avg_confidence": round(avg_conf, 3),
        "since": since.isoformat() + "Z",
    })

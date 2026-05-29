"""WhatsApp Sales Assistant — FastAPI application entry point."""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request, Response

from bot import agent, sales_flow, supabase_client, whatsapp

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


# ---------------------------------------------------------------------------
# Scheduler jobs
# ---------------------------------------------------------------------------

async def _send_pending_reminders() -> None:
    """Fired on a schedule to dispatch queued reminders."""
    reminders = supabase_client.get_pending_reminders()
    for reminder in reminders:
        phone = reminder.get("leads", {}).get("phone")
        if not phone:
            continue
        try:
            whatsapp.send_text(phone, reminder["message"])
            supabase_client.mark_reminder_sent(reminder["id"])
            logger.info("Reminder sent to %s", phone)
        except Exception:
            logger.exception("Failed to send reminder %s", reminder["id"])


async def _follow_up_stale_leads() -> None:
    """Send a follow-up message to leads that went silent."""
    stale_hours = int(os.getenv("REMINDER_STALE_HOURS", "24"))
    leads = supabase_client.get_stale_leads(stale_hours)
    follow_up = (
        "Olá! 👋 Sou o Max, seu assistente de vendas. "
        "Percebi que nossa conversa ficou em aberto — posso ajudar com alguma dúvida?"
    )
    for lead in leads:
        try:
            whatsapp.send_text(lead["phone"], follow_up)
            supabase_client.update_lead(lead["id"], {})  # touch last_activity_at
            logger.info("Follow-up sent to stale lead %s", lead["phone"])
        except Exception:
            logger.exception("Failed to follow-up lead %s", lead["id"])


# ---------------------------------------------------------------------------
# App lifecycle
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.add_job(_send_pending_reminders, "interval", minutes=5)
    # Standard cron: minute hour day month day_of_week
    cron_expr = os.getenv("REMINDER_CRON", "0 9 * * *").split()
    if len(cron_expr) == 5:
        scheduler.add_job(
            _follow_up_stale_leads,
            "cron",
            minute=cron_expr[0],
            hour=cron_expr[1],
            day=cron_expr[2],
            month=cron_expr[3],
            day_of_week=cron_expr[4] if cron_expr[4] != "*" else None,
        )
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(title="WhatsApp Sales Assistant", lifespan=lifespan)


# ---------------------------------------------------------------------------
# Webhook verification (GET)
# ---------------------------------------------------------------------------

@app.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    verify_token = os.environ["WHATSAPP_VERIFY_TOKEN"]
    if hub_mode == "subscribe" and hub_verify_token == verify_token:
        logger.info("Webhook verified successfully")
        return Response(content=hub_challenge, media_type="text/plain")
    raise HTTPException(status_code=403, detail="Verification failed")


# ---------------------------------------------------------------------------
# Webhook handler (POST)
# ---------------------------------------------------------------------------

@app.post("/webhook")
async def handle_webhook(request: Request):
    payload = await request.json()
    incoming = whatsapp.parse_webhook(payload)

    for msg in incoming:
        # Atomic deduplication: unique constraint prevents double-processing
        if not supabase_client.try_mark_message_processed(msg.message_id):
            logger.info("Skipping duplicate message %s", msg.message_id)
            continue
        whatsapp.mark_as_read(msg.message_id)

        try:
            await _handle_message(msg)
        except Exception:
            logger.exception("Error processing message %s", msg.message_id)

    # WhatsApp requires a 200 OK even when we have nothing to process
    return {"status": "ok"}


async def _handle_message(msg: whatsapp.IncomingMessage) -> None:
    # Load or create lead
    lead = supabase_client.get_or_create_lead(msg.from_number, msg.contact_name)
    conversation = supabase_client.get_or_create_conversation(lead["id"])

    # Load history for context
    history = supabase_client.get_conversation_history(conversation["id"])

    # Detect intent (fast, uses Haiku)
    intent = agent.detect_intent(msg.text)
    logger.info("Lead %s | stage %s | intent %s", msg.from_number, lead["stage"], intent)

    # Determine if stage should advance
    if sales_flow.should_advance_stage(intent, lead["stage"]):
        new_stage = sales_flow.next_stage(lead["stage"])
        if new_stage:
            lead = supabase_client.update_lead(lead["id"], {"stage": new_stage})

    # Apply any lead-level updates (budget, qualification, etc.)
    updates = sales_flow.extract_lead_updates(intent, msg.text, lead)
    if updates:
        lead = supabase_client.update_lead(lead["id"], updates)

    # Load products for system prompt
    products = supabase_client.get_active_products()

    # Build system prompt and get Claude reply
    system = sales_flow.build_system_prompt(lead, products)
    reply = agent.chat(system, history, msg.text)

    # Persist both turns
    supabase_client.save_message(conversation["id"], "user", msg.text)
    supabase_client.save_message(conversation["id"], "assistant", reply)

    # Send reply via WhatsApp
    whatsapp.send_text(msg.from_number, reply)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/health")
async def health():
    return {"status": "healthy"}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=int(os.getenv("PORT", 8000)), reload=False)

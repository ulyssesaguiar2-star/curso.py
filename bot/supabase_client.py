"""All Supabase database operations."""

from __future__ import annotations

import os
from typing import Optional
from supabase import create_client, Client

_client: Optional[Client] = None


def get_client() -> Client:
    global _client
    if _client is None:
        url = os.environ["SUPABASE_URL"]
        key = os.environ["SUPABASE_SERVICE_KEY"]
        _client = create_client(url, key)
    return _client


# ---------------------------------------------------------------------------
# Deduplication
# ---------------------------------------------------------------------------

def try_mark_message_processed(whatsapp_message_id: str) -> bool:
    """Atomically mark a message as processed. Returns True if this is the
    first time we've seen this message_id, False if it's a duplicate.
    Relies on the unique constraint on whatsapp_message_id to prevent races.
    """
    db = get_client()
    try:
        db.table("processed_messages").insert(
            {"whatsapp_message_id": whatsapp_message_id}
        ).execute()
        return True
    except Exception:
        # Unique constraint violation → duplicate message
        return False


# ---------------------------------------------------------------------------
# Leads
# ---------------------------------------------------------------------------

def get_or_create_lead(phone: str, name: Optional[str] = None) -> dict:
    db = get_client()
    result = db.table("leads").select("*").eq("phone", phone).execute()
    if result.data:
        lead = result.data[0]
        if name and not lead.get("name"):
            db.table("leads").update({"name": name}).eq("phone", phone).execute()
            lead["name"] = name
        return lead

    payload: dict = {"phone": phone, "stage": "GREETING"}
    if name:
        payload["name"] = name
    insert = db.table("leads").insert(payload).execute()
    return insert.data[0]


def update_lead(lead_id: str, updates: dict) -> dict:
    db = get_client()
    from datetime import datetime, timezone
    updates["last_activity_at"] = datetime.now(timezone.utc).isoformat()
    db.table("leads").update(updates).eq("id", lead_id).execute()
    # Re-fetch to get the full, current row
    result = db.table("leads").select("*").eq("id", lead_id).execute()
    return result.data[0]


def get_stale_leads(stale_hours: int) -> list[dict]:
    db = get_client()
    from datetime import datetime, timedelta, timezone
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=stale_hours)).isoformat()
    result = (
        db.table("leads")
        .select("*")
        .lte("last_activity_at", cutoff)
        .not_.in_("stage", ["CLOSED", "LOST"])
        .execute()
    )
    return result.data


# ---------------------------------------------------------------------------
# Conversations & messages
# ---------------------------------------------------------------------------

def get_or_create_conversation(lead_id: str) -> dict:
    db = get_client()
    result = (
        db.table("conversations").select("*").eq("lead_id", lead_id).execute()
    )
    if result.data:
        return result.data[0]
    insert = db.table("conversations").insert({"lead_id": lead_id}).execute()
    return insert.data[0]


def save_message(conversation_id: str, role: str, content: str) -> None:
    db = get_client()
    db.table("messages").insert(
        {"conversation_id": conversation_id, "role": role, "content": content}
    ).execute()


def get_conversation_history(conversation_id: str, limit: int = 20) -> list[dict]:
    db = get_client()
    result = (
        db.table("messages")
        .select("role, content")
        .eq("conversation_id", conversation_id)
        .order("created_at", desc=False)
        .limit(limit)
        .execute()
    )
    return result.data


# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------

def get_active_products() -> list[dict]:
    db = get_client()
    result = db.table("products").select("*").eq("active", True).execute()
    return result.data


# ---------------------------------------------------------------------------
# Reminders
# ---------------------------------------------------------------------------

def create_reminder(lead_id: str, scheduled_at: str, message: str) -> dict:
    db = get_client()
    result = db.table("reminders").insert(
        {"lead_id": lead_id, "scheduled_at": scheduled_at, "message": message}
    ).execute()
    return result.data[0]


def get_pending_reminders() -> list[dict]:
    db = get_client()
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat()
    result = (
        db.table("reminders")
        .select("*, leads(phone)")
        .eq("sent", False)
        .lte("scheduled_at", now)
        .execute()
    )
    return result.data


def mark_reminder_sent(reminder_id: str) -> None:
    db = get_client()
    from datetime import datetime, timezone
    db.table("reminders").update(
        {"sent": True, "sent_at": datetime.now(timezone.utc).isoformat()}
    ).eq("id", reminder_id).execute()

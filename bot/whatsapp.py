"""WhatsApp Cloud API client — send messages and parse incoming webhooks."""

from __future__ import annotations

import os
import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

WHATSAPP_API_VERSION = "v21.0"
WHATSAPP_API_BASE = f"https://graph.facebook.com/{WHATSAPP_API_VERSION}"


def _phone_number_id() -> str:
    return os.environ["WHATSAPP_PHONE_NUMBER_ID"]


def _token() -> str:
    return os.environ["WHATSAPP_TOKEN"]


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {_token()}",
        "Content-Type": "application/json",
    }


def send_text(to: str, text: str) -> dict:
    """Send a plain text message to a WhatsApp number."""
    url = f"{WHATSAPP_API_BASE}/{_phone_number_id()}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "text",
        "text": {"preview_url": False, "body": text},
    }
    with httpx.Client(timeout=10) as client:
        resp = client.post(url, json=payload, headers=_headers())
    if resp.status_code != 200:
        logger.error("WhatsApp send error %s: %s", resp.status_code, resp.text)
    resp.raise_for_status()
    return resp.json()


def send_list(to: str, header: str, body: str, button_label: str, sections: list[dict]) -> dict:
    """Send an interactive list message."""
    url = f"{WHATSAPP_API_BASE}/{_phone_number_id()}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "header": {"type": "text", "text": header},
            "body": {"text": body},
            "action": {"button": button_label, "sections": sections},
        },
    }
    with httpx.Client(timeout=10) as client:
        resp = client.post(url, json=payload, headers=_headers())
    resp.raise_for_status()
    return resp.json()


def send_buttons(to: str, body: str, buttons: list[dict]) -> dict:
    """Send an interactive reply-buttons message (max 3 buttons)."""
    url = f"{WHATSAPP_API_BASE}/{_phone_number_id()}/messages"
    formatted = [
        {"type": "reply", "reply": {"id": b["id"], "title": b["title"]}}
        for b in buttons[:3]
    ]
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": body},
            "action": {"buttons": formatted},
        },
    }
    with httpx.Client(timeout=10) as client:
        resp = client.post(url, json=payload, headers=_headers())
    resp.raise_for_status()
    return resp.json()


def mark_as_read(message_id: str) -> None:
    """Mark an incoming message as read (shows blue ticks)."""
    url = f"{WHATSAPP_API_BASE}/{_phone_number_id()}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "status": "read",
        "message_id": message_id,
    }
    with httpx.Client(timeout=5) as client:
        client.post(url, json=payload, headers=_headers())


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

class IncomingMessage:
    def __init__(
        self,
        message_id: str,
        from_number: str,
        text: str,
        contact_name: Optional[str] = None,
    ):
        self.message_id = message_id
        self.from_number = from_number
        self.text = text
        self.contact_name = contact_name


def parse_webhook(payload: dict) -> list[IncomingMessage]:
    """Extract text messages from a WhatsApp webhook payload.

    Returns an empty list for status updates, reactions, and unsupported types.
    """
    messages: list[IncomingMessage] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            contacts = value.get("contacts", [])
            for msg in value.get("messages", []):
                if msg.get("type") != "text":
                    continue  # ignore images, audio, reactions, etc.
                contact = next(
                    (c for c in contacts if c.get("wa_id") == msg.get("from")), {}
                )
                name = contact.get("profile", {}).get("name")
                messages.append(
                    IncomingMessage(
                        message_id=msg["id"],
                        from_number=msg["from"],
                        text=msg["text"]["body"].strip(),
                        contact_name=name,
                    )
                )
    return messages

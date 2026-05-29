"""Claude AI interface — pure LLM calls, no business logic."""

from __future__ import annotations

import os
import anthropic

_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    return _client


def chat(
    system_prompt: str,
    history: list[dict],
    user_message: str,
    max_tokens: int = 1024,
) -> str:
    """Send a conversation turn to Claude and return the assistant's reply.

    Args:
        system_prompt: Role + context injected as the system message.
        history: List of {"role": "user"|"assistant", "content": str} dicts.
        user_message: The new message from the user.
        max_tokens: Maximum tokens in the response.
    """
    messages = [*history, {"role": "user", "content": user_message}]
    response = _get_client().messages.create(
        model="claude-sonnet-4-6",
        max_tokens=max_tokens,
        system=system_prompt,
        messages=messages,
    )
    return response.content[0].text


def detect_intent(user_message: str) -> str:
    """Classify user intent into one of: GREETING, PRODUCT_INTEREST, FAQ,
    NEGOTIATION, COMPLAINT, CLOSING, OTHER.
    Returns the label string only.
    """
    prompt = (
        "Classifique a intenção da mensagem do usuário em exatamente uma das categorias: "
        "GREETING, PRODUCT_INTEREST, FAQ, NEGOTIATION, COMPLAINT, CLOSING, OTHER.\n"
        "Responda APENAS com a categoria, sem explicação.\n\n"
        f"Mensagem: {user_message}"
    )
    response = _get_client().messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=10,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text.strip().upper()

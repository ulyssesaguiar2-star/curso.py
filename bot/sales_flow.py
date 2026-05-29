"""Sales funnel state machine and system prompt construction."""

from __future__ import annotations

from typing import Optional

# ---------------------------------------------------------------------------
# Stage definitions
# ---------------------------------------------------------------------------

STAGES = ["GREETING", "QUALIFICATION", "PRESENTATION", "NEGOTIATION", "CLOSED", "LOST"]

STAGE_TRANSITIONS = {
    "GREETING": "QUALIFICATION",
    "QUALIFICATION": "PRESENTATION",
    "PRESENTATION": "NEGOTIATION",
    "NEGOTIATION": "CLOSED",
}


def next_stage(current: str) -> Optional[str]:
    return STAGE_TRANSITIONS.get(current)


# ---------------------------------------------------------------------------
# System prompt builder
# ---------------------------------------------------------------------------

def build_system_prompt(
    lead: dict,
    products: list[dict],
) -> str:
    stage = lead.get("stage", "GREETING")
    lead_name = lead.get("name") or "cliente"
    interest = lead.get("interest") or "não informado"
    budget = lead.get("budget") or "não informado"

    products_text = _format_products(products)

    stage_guidance = _stage_guidance(stage, lead_name, interest, budget)

    return f"""Você é um assistente de vendas profissional chamado **Max**, trabalhando via WhatsApp.
Seu objetivo é ajudar clientes, qualificar leads e fechar negócios.
Você se comunica em **português brasileiro** de forma amigável, clara e objetiva.
Nunca seja invasivo. Adapte o tom ao cliente — mais formal se ele for formal, mais descontraído se ele for descontraído.

## Catálogo de produtos/serviços disponíveis
{products_text}

## Informações do lead atual
- Nome: {lead_name}
- Estágio atual no funil: {stage}
- Interesse identificado: {interest}
- Orçamento mencionado: {budget}

## Orientações para este estágio
{stage_guidance}

## Regras gerais
- Mensagens curtas: máximo 3 parágrafos por resposta no WhatsApp.
- Nunca invente informações sobre preços ou características que não estejam no catálogo.
- Se o cliente mencionar orçamento, registre mentalmente para usar nas negociações.
- Em caso de dúvidas técnicas complexas, diga que vai acionar um especialista humano.
- Sempre termine com uma pergunta ou próximo passo claro para manter o diálogo fluindo.
"""


def _format_products(products: list[dict]) -> str:
    if not products:
        return "Nenhum produto cadastrado ainda. Use informações gerais da empresa."
    lines = []
    for p in products:
        price = ""
        if p.get("price_from") and p.get("price_to"):
            price = f" (R$ {p['price_from']:,.2f} – R$ {p['price_to']:,.2f})"
        elif p.get("price_from"):
            price = f" (a partir de R$ {p['price_from']:,.2f})"
        lines.append(f"- **{p['name']}**{price}: {p.get('description', '')}")
    return "\n".join(lines)


def _stage_guidance(stage: str, name: str, interest: str, budget: str) -> str:
    guides = {
        "GREETING": (
            f"Você acabou de receber a primeira mensagem de {name}. "
            "Dê as boas-vindas de forma calorosa, apresente-se brevemente como Max e pergunte "
            "como pode ajudar. Se o cliente já informou um interesse, reconheça-o diretamente."
        ),
        "QUALIFICATION": (
            "Agora você está qualificando o lead. Faça perguntas abertas para entender: "
            "1) o que exatamente o cliente precisa, 2) qual o contexto/problema a resolver, "
            "3) qual o prazo e orçamento disponível. "
            "Não faça todas as perguntas de uma vez — conduza uma conversa natural."
        ),
        "PRESENTATION": (
            f"O cliente está qualificado (interesse: {interest}, orçamento: {budget}). "
            "Apresente a solução mais adequada do catálogo de forma personalizada. "
            "Destaque os benefícios que se encaixam no problema específico dele. "
            "Use exemplos e resultados quando possível. Pergunte se ele tem dúvidas."
        ),
        "NEGOTIATION": (
            "O cliente demonstrou interesse. Agora trabalhe a negociação: "
            "reforce o valor entregue, trate objeções com empatia e dados, "
            "explore condições de pagamento se relevante. "
            "Conduza gentilmente para o fechamento perguntando sobre disponibilidade ou próximos passos."
        ),
        "CLOSED": (
            "Negócio fechado! Parabenize o cliente, confirme os próximos passos combinados "
            "e informe que a equipe entrará em contato em breve para dar continuidade."
        ),
        "LOST": (
            "O cliente optou por não seguir em frente. Agradeça o contato, deixe a porta aberta "
            "e informe que pode retornar a qualquer momento. Não force a venda."
        ),
    }
    return guides.get(stage, "Mantenha a conversa fluindo e ajude o cliente da melhor forma possível.")


# ---------------------------------------------------------------------------
# Stage advancement logic
# ---------------------------------------------------------------------------

def should_advance_stage(intent: str, current_stage: str) -> bool:
    """Determine if the lead should move to the next stage based on intent."""
    rules = {
        "GREETING": intent in ("PRODUCT_INTEREST", "FAQ", "GREETING"),
        "QUALIFICATION": intent in ("PRODUCT_INTEREST", "CLOSING"),
        "PRESENTATION": intent in ("NEGOTIATION", "CLOSING"),
        "NEGOTIATION": intent == "CLOSING",
    }
    return rules.get(current_stage, False)


def extract_lead_updates(intent: str, user_message: str, current_lead: dict) -> dict:
    """Return a dict of lead fields to update based on the conversation turn."""
    updates: dict = {}

    if intent == "CLOSING" and current_lead.get("stage") == "NEGOTIATION":
        updates["stage"] = "CLOSED"
        updates["qualified"] = True

    # Simple heuristic: detect budget mentions like "R$ 500", "500 reais", "mil reais"
    import re
    budget_match = re.search(
        r"(r\$\s?[\d.,]+|[\d.,]+\s?(reais|mil|k))", user_message.lower()
    )
    if budget_match and not current_lead.get("budget"):
        updates["budget"] = budget_match.group(0)

    return updates

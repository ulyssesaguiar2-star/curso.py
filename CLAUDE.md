# CLAUDE.md — Aprendizados do Projeto

## Visão Geral

Este repositório contém um **assistente virtual de vendas para WhatsApp** implementado em duas formas paralelas:

1. **Python/FastAPI** — servidor webhook standalone (`main.py` + `bot/`)
2. **n8n** — workflow visual de automação (ID: `YFnR1MXU14kaWOXu`)

---

## Stack Técnica

| Componente | Tecnologia |
|---|---|
| Webhook server | FastAPI + Uvicorn |
| IA conversacional | Claude (anthropic SDK) — Sonnet para respostas, Haiku para intenção |
| Banco de dados | Supabase (PostgreSQL) |
| Mensageria | WhatsApp Cloud API (Meta) |
| Agendamento | APScheduler (Python) / Schedule Trigger (n8n) |
| Automação visual | n8n workflow |

---

## Arquitetura Python

```
main.py                  FastAPI: webhook GET (verificação) + POST (handler)
bot/agent.py             Interface Claude: chat() + detect_intent()
bot/whatsapp.py          WhatsApp Cloud API: send_text, send_buttons, parse_webhook
bot/supabase_client.py   Todas operações de BD
bot/sales_flow.py        Funil de vendas + construção de system prompt
migrations/001_initial.sql  Schema completo do banco
```

### Variáveis de ambiente necessárias (ver .env.example)
- `WHATSAPP_TOKEN` — token permanente Meta
- `WHATSAPP_PHONE_NUMBER_ID` — ID do número WhatsApp Business
- `WHATSAPP_VERIFY_TOKEN` — token customizado para verificação do webhook
- `ANTHROPIC_API_KEY`
- `SUPABASE_URL` + `SUPABASE_SERVICE_KEY` (usar service role, não anon)

---

## Funil de Vendas

```
GREETING → QUALIFICATION → PRESENTATION → NEGOTIATION → CLOSED
                                                       ↘ LOST
```

O agente Max avança estágios baseado na intenção detectada pelo Claude Haiku.

---

## Schema do Banco (Supabase)

Tabelas: `leads`, `conversations`, `messages`, `processed_messages`, `products`, `reminders`

**Constraint adicional necessária para o workflow n8n:**
```sql
ALTER TABLE conversations ADD CONSTRAINT uq_lead UNIQUE (lead_id);
```

---

## Workflow n8n

**ID:** `YFnR1MXU14kaWOXu`
**URL:** `https://n8n.vps8247.panel.icontainer.net/workflow/YFnR1MXU14kaWOXu`

### Variáveis n8n (Settings > Variables)
- `SUPABASE_URL`
- `SUPABASE_SERVICE_KEY`

### Credenciais n8n
- `WhatsApp Trigger API`
- `WhatsApp Business Cloud`
- `Supabase API` — já auto-atribuída
- `Anthropic API` — já auto-atribuída

### Padrão de upsert usado nos HTTP Request nodes
```
POST {SUPABASE_URL}/rest/v1/{tabela}
Headers:
  Prefer: resolution=merge-duplicates,return=representation
  apikey: {SUPABASE_SERVICE_KEY}
  Authorization: Bearer {SUPABASE_SERVICE_KEY}
```
Isso resolve o problema de "find or create" atomicamente usando a constraint UNIQUE da tabela.

---

## Decisões de Design

### Deduplicação de mensagens
WhatsApp pode reenviar o mesmo webhook. A solução usada foi **inserção atômica com unique constraint** na tabela `processed_messages`. Em Python: `try_mark_message_processed()` que captura violação de constraint. No n8n, o agente recebe o mesmo `messageId` mas a lógica fica no Claude.

### Por que dois HTTP Request nodes no n8n?
O nó dedicado `n8n-nodes-base.supabase` não suporta upsert (INSERT ON CONFLICT). Para operações que precisam de find-or-create, usar HTTP Request com o header `Prefer: resolution=merge-duplicates`.

### Separação agent.py vs sales_flow.py
- `agent.py` — pura interface LLM (sem lógica de negócio)
- `sales_flow.py` — estado do funil, transições, construção de prompts

### Claude Haiku para intenção
Detecção de intenção usa `claude-haiku-4-5-20251001` (rápido e barato) em vez do Sonnet, pois é uma classificação simples de uma palavra.

### Cron no APScheduler
Formato correto para campos: `minute[0] hour[1] day[2] month[3] day_of_week[4]`
```python
# "0 9 * * *" → dispara diariamente às 9h
minute=cron_expr[0], hour=cron_expr[1], day=cron_expr[2],
month=cron_expr[3], day_of_week=cron_expr[4]
```

---

## Workflow Clínica Odontológica (n8n)

**ID:** `1fuGok0a3BGO2wbL`
**URL:** `https://n8n.vps8247.panel.icontainer.net/workflow/1fuGok0a3BGO2wbL`
**Agente:** Dra. Sofia — atendente IA da clínica dental

### Problema: Workflow "aparece na área de trabalho mas não abre"

**Causa raiz:** JSONs gerados pelo antigo construtor de IA do n8n têm inconsistências internas nos schemas de parâmetros que não correspondem às versões atuais dos nodes. O n8n falha silenciosamente ao tentar carregar o editor.

**Solução:** Identificar um workflow funcional na mesma instância como referência, extrair seus tipos/versões exatos de nodes e reconstruir do zero com o SDK.

**Workflow de referência usado:** `5ZIuWiek5auvt8rg` (Atendente Clínica Estética) — padrão comprovado de WhatsApp + Anthropic nesta instância.

### Nodes comprovados nesta instância n8n

| Node | Versão | Credencial |
|---|---|---|
| `n8n-nodes-base.whatsAppTrigger` | v1 | `WhatsApp Trigger API` |
| `n8n-nodes-base.whatsApp` | v1.1 | `WhatsApp Business Cloud` |
| `n8n-nodes-base.httpRequest` (mídia) | v4.4 | `predefinedCredentialType: whatsAppApi` |
| `@n8n/n8n-nodes-langchain.lmChatAnthropic` | v1.3 | `Anthropic account` (auto-atribuída) |
| `@n8n/n8n-nodes-langchain.memoryBufferWindow` | v1.3 | — |
| `@n8n/n8n-nodes-langchain.agent` | v1.8 | — |
| `n8n-nodes-base.set` | v3.4 | — |
| `n8n-nodes-base.switch` | v3.4 | — |
| `n8n-nodes-base.if` | v2.3 | — |

### Estrutura do payload WhatsApp Trigger

```javascript
// CORRETO — WhatsApp Trigger nativo
$json.entry[0].changes[0].value.messages[0]

// ERRADO — não existe no trigger nativo (era padrão do webhook genérico)
$json.body.entry[0].changes[0].value.messages[0]
```

### Arquitetura do workflow (16 nodes)

```
WhatsApp Trigger → [É Mensagem Recebida?]
  → Extrair Dados → [Tipo de Mensagem]
    ├── Texto  → Preparar Texto ──────────────────────────┐
    ├── Imagem → Obter URL → Baixar Imagem → Preparar ────┤
    └── Áudio  → Obter URL → Baixar Áudio  → Preparar ────┘
                                              → Dra. Sofia (AI Agent)
                                              → Enviar Resposta WhatsApp
```

### Memória de sessão (memoryBufferWindow)

```javascript
// sessionKey para isolar memória por conversa
sessionIdType: 'customKey'
sessionKey: $json.sessionId  // definido no nó Extrair Dados
```

### Erro crítico de sintaxe no SDK n8n

**Problema:** `new WorkflowBuilder(...)` / `new NodeBuilder(...)` causa erro de segurança ("new expressions are not allowed"). O SDK proíbe `new` e a variável `workflow` é reservada.

**Solução:** Usar exclusivamente as funções factory do SDK:
```javascript
import { workflow, node, trigger, sticky, ifElse, switchCase, languageModel, memory } from '@n8n/workflow-sdk';

// ERRADO
const workflow = new WorkflowBuilder('nome');
workflow.addNode(new NodeBuilder('tipo', 'nome')...);

// CORRETO
export default workflow('id', 'nome')
  .add(trigger({ type: '...', version: 1, config: {...}, output: [{}] }))
  .to(node({ type: '...', version: 1, config: { name: '...', parameters: {...} }, output: [{}] }));
```

**Erro crítico de estrutura no Switch node:**

O campo `options` do nó `n8n-nodes-base.switch` deve estar no **nível de `parameters`**, não dentro de `rules`:

```javascript
// ERRADO — options dentro de rules (causa erro Vue "useInjectWorkflowId")
parameters: { rules: { values: [...], options: { fallbackOutput: 'extra' } } }

// CORRETO — options no mesmo nível que rules
parameters: { mode: 'rules', rules: { values: [...] }, options: { fallbackOutput: 'extra' } }
```

**Subnodes do AI Agent com memória:**
```javascript
const draSofia = node({
  type: '@n8n/n8n-nodes-langchain.agent',
  version: 3.1,
  config: {
    subnodes: { model: claudeSonnet, memory: memoriaConversa },
    ...
  }
});
```

### Por que substituir OpenAI por Anthropic

- Consistência com o padrão já comprovado na instância (Clínica Estética usa Anthropic)
- Evita dependência de credencial separada (OpenAI) quando Anthropic já está configurado
- Claude Sonnet (`claude-sonnet-4-5-20250929`) suporta visão via `passthroughBinaryImages: true`

---

## Como Rodar (Python)

```bash
pip install -r requirements.txt
cp .env.example .env
# preencher .env com credenciais reais
python main.py
# expor porta 8000 com ngrok ou similar para o webhook da Meta
```

---

## Branch de Desenvolvimento

`claude/affectionate-bardeen-m09Nu`

# CLAUDE.md — Aprendizado e Skills do Projeto

## Sobre este repositório

Repositório de estudos Python + automações com n8n via Claude Code (web, remoto).

---

## Skills disponíveis nesta sessão

> Use `/nome-da-skill` no chat para invocar.

| Skill | Quando usar |
|---|---|
| `autopilot` | Tarefa de código completa end-to-end sem supervisão |
| `bugfix` | Corrigir um bug específico com repro + teste de regressão |
| `deep-research` | Pesquisa profunda multi-fonte com relatório citado |
| `docs` | Gerar ou atualizar documentação |
| `investigate` | Investigar causa raiz de erro ou comportamento estranho |
| `code-review` | Revisar diff por bugs e simplificações |
| `simplify` | Limpar e simplificar código já escrito |
| `security-review` | Revisar segurança das mudanças no branch atual |
| `update-config` | Configurar `settings.json` (hooks, permissões, env vars) |
| `run` | Rodar o app e confirmar que a mudança funciona |
| `verify` | Verificar se um PR/fix funciona de verdade |
| `init` | Criar CLAUDE.md inicial com documentação da base de código |
| `session-start-hook` | Criar hook de startup para sessões web do Claude Code |

---

## Aprendizado: Construção de Workflows n8n

### Processo obrigatório (nunca pular etapas)

1. `get_sdk_reference` — ler padrões, expressões, regras e design guidance
2. `search_nodes` — descobrir IDs e discriminadores dos nós necessários
3. `get_node_types` com **todos** os nós + discriminadores — obter parâmetros exatos
4. Escrever o código usando **apenas** os parâmetros retornados (nunca adivinhar)
5. `validate_workflow` — validar; corrigir erros; revalidar até passar
6. `create_workflow_from_code` — criar com `description` curta

### Padrões SDK aprendidos

**Importação:**
```javascript
import { workflow, node, trigger, sticky, placeholder, newCredential,
         ifElse, switchCase, merge, languageModel, memory, tool,
         outputParser, expr } from '@n8n/workflow-sdk';
```

**Credenciais — sempre `newCredential()`:**
```javascript
credentials: { anthropicApi: newCredential('Anthropic API') }
```
Nunca usar strings falsas ou hardcoded.

**Expressões — sempre dentro de `expr()` com `{{ }}`:**
```javascript
expr('{{ $json.campo }}')
expr('{{ $("NomeNo").item.json.campo }}')   // referenciar nó anterior
expr('{{ $json.a?.b ?? "fallback" }}')       // optional chaining ok
```

**Placeholder para campos que o usuário deve preencher:**
```javascript
systemMessage: placeholder('Cole aqui seu prompt')
```
Usar diretamente como valor, nunca dentro de `expr()`.

**Convergência após branches (fan-in):**
Para referenciar um nó que sempre executa antes do branch:
```javascript
expr('{{ $("Extrair Dados").item.json.phoneNumberId }}')
```

**Cadeia com Switch multi-branch:**
```javascript
.to(routeByType
  .onCase(0, prepareText.to(agente).to(enviar))
  .onCase(1, obterUrl.to(download).to(prepareImage).to(agente))
  .onCase(2, obterUrl2.to(download2).to(prepareAudio).to(agente))
)
```
O mesmo nó (`agente`) referenciado em múltiplos casos cria fan-in correto.

**Memória simples (sem credenciais):**
```javascript
const mem = memory({
  type: '@n8n/n8n-nodes-langchain.memoryBufferWindow',
  version: 1.3,
  config: {
    name: 'Memoria da Conversa',
    parameters: {
      sessionIdType: 'customKey',
      sessionKey: expr('{{ $json.sessionId }}'),
      contextWindowLength: 10
    },
    position: [x, y]
  }
});
```

**Agente IA com Claude:**
```javascript
const modelo = languageModel({
  type: '@n8n/n8n-nodes-langchain.lmChatAnthropic',
  version: 1.3,
  config: { name: 'Claude Sonnet', parameters: { model: { __rl: true, mode: 'list', value: 'claude-sonnet-4-5-20250929', cachedResultName: 'Claude Sonnet 4.5' } }, credentials: { anthropicApi: newCredential('Anthropic API') }, position: [x, y] }
});

const agente = node({
  type: '@n8n/n8n-nodes-langchain.agent',
  version: 3.1,
  config: {
    name: 'Nome do Agente',
    parameters: {
      promptType: 'define',
      text: expr('{{ $json.prompt }}'),
      options: {
        systemMessage: placeholder('Prompt do sistema aqui'),
        passthroughBinaryImages: true,  // permite visão (imagens)
        maxIterations: 5
      }
    },
    subnodes: { model: modelo, memory: mem },
    position: [x, y]
  },
  output: [{ output: 'resposta exemplo' }]
});
```

### Nós descobertos (IDs validados)

| Nó | ID | Discriminador |
|---|---|---|
| WhatsApp Trigger | `n8n-nodes-base.whatsAppTrigger` | nenhum |
| WhatsApp Send | `n8n-nodes-base.whatsApp` | `resource: message, operation: send` |
| WhatsApp Media URL | `n8n-nodes-base.whatsApp` | `resource: media, operation: mediaUrlGet` |
| Evolution API Trigger | `n8n-nodes-evolution.evolutionApiV2Trigger` | nenhum (tipo sem def. disponível no MCP) |
| Evolution API | `n8n-nodes-evolution.evolutionApiV2` | vários recursos (tipo sem def. disponível) |
| Webhook | `n8n-nodes-base.webhook` | nenhum |
| Claude (LM) | `@n8n/n8n-nodes-langchain.lmChatAnthropic` | nenhum |
| Agente IA | `@n8n/n8n-nodes-langchain.agent` | nenhum |
| Memória Simples | `@n8n/n8n-nodes-langchain.memoryBufferWindow` | nenhum |
| Edit Fields | `n8n-nodes-base.set` | `mode: manual` ou `mode: raw` |
| If/Else | `n8n-nodes-base.if` | nenhum |
| Switch | `n8n-nodes-base.switch` | `mode: rules` ou `mode: expression` |
| HTTP Request | `n8n-nodes-base.httpRequest` | nenhum |
| Google Calendar Tool | `n8n-nodes-base.googleCalendarTool` | `resource: event, operation: create/getAll` e `resource: calendar, operation: availability` |

### Credenciais necessárias por nó

| Nó | Chave da credencial | Tipo n8n |
|---|---|---|
| WhatsApp Trigger | `whatsAppTriggerApi` | WhatsApp Business Account |
| WhatsApp API (send/media) | `whatsAppApi` | WhatsApp Business API |
| Evolution API (HTTP) | `httpHeaderAuth` | Header Auth (`apikey: valor`) |
| Claude | `anthropicApi` | Anthropic API |
| Google Calendar | `googleCalendarOAuth2Api` | Google Calendar OAuth2 |

### Evolution API — integração via Webhook + HTTP Request

Quando `get_node_types` retorna "not found" para um nó de comunidade (ex: Evolution API), a abordagem correta é:
- **Trigger:** usar `n8n-nodes-base.webhook` (POST) e registrar a URL na Evolution API (evento `messages.upsert`)
- **Envio:** usar `n8n-nodes-base.httpRequest` com `httpHeaderAuth` (header `apikey`)

**Payload Evolution API — `messages.upsert`:**
```json
{
  "event": "messages.upsert",
  "instance": "nome-da-instancia",
  "data": {
    "key": { "remoteJid": "5511999999999@s.whatsapp.net", "fromMe": false },
    "pushName": "Nome do Cliente",
    "message": {
      "conversation": "texto",
      "imageMessage": { "url": "...", "caption": "..." },
      "audioMessage": { "url": "..." },
      "pttMessage": { "url": "..." }
    },
    "messageType": "conversation | imageMessage | audioMessage | pttMessage | extendedTextMessage"
  }
}
```

**Filtros obrigatórios no webhook Evolution:**
- `event === 'messages.upsert'` — evita outros eventos
- `data.key.fromMe === false` — evita loop infinito com mensagens do próprio bot

**Normalização de messageType** (transformar para categorias simples):
```javascript
expr('{{ ["conversation","extendedTextMessage","buttonsResponseMessage","listResponseMessage"].includes($json.body.data.messageType) ? "text" : $json.body.data.messageType === "imageMessage" ? "image" : ["audioMessage","pttMessage"].includes($json.body.data.messageType) ? "audio" : "outros" }}')
```

**Endpoint para enviar texto:**
```
POST {baseUrl}/message/sendText/{instanceName}
Headers: { apikey: "sua-chave" }
Body: { "number": "5511999999999", "text": "resposta" }
```

### Google Calendar Tool como ferramenta do agente

Usar `tool()` (não `node()`) para subnodes de ferramentas do agente. Parâmetros dinâmicos usam `fromAi()`.

```javascript
import { tool, fromAi, placeholder } from '@n8n/workflow-sdk';

// Verificar disponibilidade
const toolDisponibilidade = tool({
  type: 'n8n-nodes-base.googleCalendarTool',
  version: 1.3,
  config: {
    name: 'Verificar Disponibilidade',
    parameters: {
      resource: 'calendar',
      operation: 'availability',
      calendar: { __rl: true, mode: 'id', value: placeholder('ID do calendario (email@gmail.com)') },
      timeMin: fromAi('inicio', 'Inicio do intervalo ISO 8601'),
      timeMax: fromAi('fim', 'Fim do intervalo ISO 8601'),
      options: { outputFormat: 'availability', timezone: { __rl: true, mode: 'id', value: 'America/Sao_Paulo' } }
    },
    credentials: { googleCalendarOAuth2Api: newCredential('Google Calendar') },
    position: [x, y]
  }
});

// Listar eventos
const toolListar = tool({
  type: 'n8n-nodes-base.googleCalendarTool',
  version: 1.3,
  config: {
    name: 'Listar Agendamentos',
    parameters: {
      resource: 'event',
      operation: 'getAll',
      calendar: { __rl: true, mode: 'id', value: placeholder('ID do calendario') },
      returnAll: false,
      limit: 10,
      timeMin: fromAi('data_inicio', 'Data inicio ISO 8601'),
      timeMax: fromAi('data_fim', 'Data fim ISO 8601'),
      options: { singleEvents: true, orderBy: 'startTime', timezone: { __rl: true, mode: 'id', value: 'America/Sao_Paulo' } }
    },
    credentials: { googleCalendarOAuth2Api: newCredential('Google Calendar') },
    position: [x, y]
  }
});

// Criar agendamento
const toolCriar = tool({
  type: 'n8n-nodes-base.googleCalendarTool',
  version: 1.3,
  config: {
    name: 'Criar Agendamento',
    parameters: {
      resource: 'event',
      operation: 'create',
      calendar: { __rl: true, mode: 'id', value: placeholder('ID do calendario') },
      start: fromAi('inicio_agendamento', 'Inicio ISO 8601'),
      end: fromAi('fim_agendamento', 'Fim ISO 8601'),
      useDefaultReminders: true,
      additionalFields: {
        summary: fromAi('titulo', 'Titulo do evento'),
        description: fromAi('descricao', 'Descricao com dados do cliente'),
        sendUpdates: 'none'
      }
    },
    credentials: { googleCalendarOAuth2Api: newCredential('Google Calendar') },
    position: [x, y]
  }
});

// Vincular ferramentas ao agente
const agente = node({
  ...
  config: {
    ...
    subnodes: {
      model: claudeModel,
      memory: mem,
      tools: [toolDisponibilidade, toolListar, toolCriar]   // array de tools
    }
  }
});
```

**Regras do `fromAi()`:**
- Primeiro argumento: nome do parâmetro (sem espaços, snake_case)
- Segundo argumento: descrição clara do que o agente deve fornecer
- O agente (Claude) decide o valor em tempo de execução com base na conversa
- Nunca usar `fromAi()` fora de subnodes `tool()`

**`calendar` com `__rl`:** campos de seletor de recursos do n8n usam o formato `{ __rl: true, mode: 'id' | 'list', value: '...' }`. Para ID fixo usar `mode: 'id'`.

### Regras de design importantes

- **Contar itens:** se nó A retorna N itens e B não precisa de todos, usar `executeOnce: true` ou branches + Merge.
- **Após branches:** usar `$('NomeNo').item.json.campo` para acessar nó que sempre executa.
- **Binary/imagens:** `options.passthroughBinaryImages: true` no agente passa imagens automaticamente para o Claude.
- **Set node preserva binários** por padrão (`includeBinary: true`) mesmo com `includeOtherFields: false`.

---

## Workflow: Atendente Clínica Estética — Evolution + Calendar

**ID n8n:** `e6OQtjiYlvddogdF`  
**Nome:** `Atendente Clinica Estetica - Evolution + Calendar`  
**Nós:** 18  
**Arquitetura:**

```
Evolution API Webhook (POST)
  → Mensagem Valida? (If: event=messages.upsert AND fromMe=false)
      [true] → Extrair Dados (Set — normaliza payload Evolution)
                 → Tipo de Mensagem (Switch: text / image / audio)
                     [Texto]  → Preparar Texto  → Atendente IA → Enviar Resposta Evolution
                     [Imagem] → Baixar Imagem → Preparar Imagem → Atendente IA
                     [Audio]  → Baixar Audio  → Preparar Audio  → Atendente IA
```

**Subnodes do Atendente IA:**
- Claude Sonnet 4.5
- Memória por sessão (sessionId = número do cliente)
- Tool: Verificar Disponibilidade (Google Calendar)
- Tool: Listar Agendamentos (Google Calendar)
- Tool: Criar Agendamento (Google Calendar)

**Pendente (preencher pelo usuário):**
- Credencial `Evolution API Key` (Header Auth: `apikey`)
- Credencial `Google Calendar` (OAuth2 — criar se não existir)
- Em cada tool de Calendar: substituir placeholder pelo ID do calendário da clínica
- No nó `Enviar Resposta Evolution`: substituir URL pela URL real da instância Evolution
- No nó `Atendente IA`: substituir placeholder do `systemMessage` pelo prompt escrito à mão
- Registrar URL do Webhook na instância Evolution (evento: `messages.upsert`)

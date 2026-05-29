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
| Claude (LM) | `@n8n/n8n-nodes-langchain.lmChatAnthropic` | nenhum |
| Agente IA | `@n8n/n8n-nodes-langchain.agent` | nenhum |
| Memória Simples | `@n8n/n8n-nodes-langchain.memoryBufferWindow` | nenhum |
| Edit Fields | `n8n-nodes-base.set` | `mode: manual` ou `mode: raw` |
| If/Else | `n8n-nodes-base.if` | nenhum |
| Switch | `n8n-nodes-base.switch` | `mode: rules` ou `mode: expression` |
| HTTP Request | `n8n-nodes-base.httpRequest` | nenhum |

### Credenciais necessárias por nó

| Nó | Chave da credencial | Tipo n8n |
|---|---|---|
| WhatsApp Trigger | `whatsAppTriggerApi` | WhatsApp Business Account |
| WhatsApp API (send/media) | `whatsAppApi` | WhatsApp Business API |
| Claude | `anthropicApi` | Anthropic API |

### Regras de design importantes

- **Contar itens:** se nó A retorna N itens e B não precisa de todos, usar `executeOnce: true` ou branches + Merge.
- **Após branches:** usar `$('NomeNo').item.json.campo` para acessar nó que sempre executa.
- **Binary/imagens:** `options.passthroughBinaryImages: true` no agente passa imagens automaticamente para o Claude.
- **Set node preserva binários** por padrão (`includeBinary: true`) mesmo com `includeOtherFields: false`.

---

## Workflow criado: Atendente Clínica Estética - WhatsApp

**Nome:** `Atendente Clinica Estetica - WhatsApp`  
**Nós:** 16  
**Arquitetura:**

```
WhatsApp Trigger
  → E Mensagem Recebida? (If)
      [true] → Extrair Dados (Set)
                 → Tipo de Mensagem (Switch)
                     [Texto]  → Preparar Texto  → Atendente IA → Enviar Resposta
                     [Imagem] → Obter URL → Baixar → Preparar Imagem → Atendente IA
                     [Audio]  → Obter URL → Baixar → Preparar Audio  → Atendente IA
```

**Subnodes do Atendente IA:** Claude Sonnet 4.5 + Memória por sessão (telefone do cliente)

**Pendente (preencher pelo usuário):**
- Credenciais: WhatsApp Business Account, WhatsApp Business API, Anthropic API
- `systemMessage` do agente: prompt da clínica (tom formal e gentil, triagem, agendamento, recepção)

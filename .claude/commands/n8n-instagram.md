# Skill: n8n — Automação de Posts no Instagram

Conhecimento acumulado sobre como construir workflows n8n para publicação automática no Instagram via Instagram Graph API.

---

## Fluxo obrigatório da Instagram Graph API

O Instagram **não permite publicação direta**. São sempre duas chamadas à API:

```
POST /{ig_user_id}/media          → cria container, retorna { id: "CONTAINER_ID" }
POST /{ig_user_id}/media_publish  → publica o container, retorna { id: "POST_ID" }
```

**Parâmetros do container (POST body):**
- `image_url` — URL pública da imagem (deve ser acessível pela internet)
- `caption` — legenda com hashtags
- Autenticação: Bearer Token no header `Authorization`

**Base URL:** `https://graph.facebook.com/v23.0/`

---

## Credencial no n8n para o Instagram

Usar `httpBearerAuth` (não httpQueryAuth). Configurar nos nós HTTP Request:

```typescript
authentication: 'genericCredentialType',
genericAuthType: 'httpBearerAuth',
// ...
credentials: { httpBearerAuth: newCredential('Instagram Access Token') }
```

O token é obtido no Meta for Developers vinculando uma conta Instagram Business.

---

## Padrão SDK para agendamento diário (Schedule Trigger)

```typescript
trigger({
  type: 'n8n-nodes-base.scheduleTrigger',
  version: 1.3,
  config: {
    parameters: {
      rule: {
        interval: [{
          field: 'days',
          daysInterval: 1,
          triggerAtHour: 9,   // hora (0-23)
          triggerAtMinute: 0
        }]
      }
    }
  },
  output: [{}]
});
```

---

## Integração com Google Sheets

### Ler linha por filtros dinâmicos (data de hoje + horário + status)

```typescript
node({
  type: 'n8n-nodes-base.googleSheets',
  version: 4.7,
  config: {
    parameters: {
      resource: 'sheet',
      operation: 'read',
      documentId: { __rl: true, mode: 'id', value: 'ID_DA_PLANILHA' },
      sheetName: { __rl: true, mode: 'name', value: 'NomeAba' },
      filtersUI: {
        values: [
          { lookupColumn: 'data',      lookupValue: expr("new Date().toLocaleDateString('pt-BR')") },
          { lookupColumn: 'horario',   lookupValue: 'manha' },
          { lookupColumn: 'publicado', lookupValue: '' }  // vazio = não publicado
        ]
      },
      combineFilters: 'AND',
      options: { returnAllMatches: 'returnFirstMatch' }
    },
    credentials: { googleSheetsOAuth2Api: newCredential('Google Sheets') }
  }
});
```

- `lookupValue` aceita `expr()` para valores dinâmicos
- `combineFilters: 'AND'` aplica todos os filtros juntos
- `returnFirstMatch` retorna apenas a primeira linha que bate

### Atualizar linha após publicar (marcar como publicado)

Usar um nó **Set** antes para preparar o payload:

```typescript
// Set node — prepara dados para update
assignments: [
  { id: 'u1', name: 'data',      value: expr("$('Ler Planilha').item.json.data"), type: 'string' },
  { id: 'u2', name: 'horario',   value: 'manha',                                  type: 'string' },
  { id: 'u3', name: 'publicado', value: 'Sim',                                    type: 'string' },
  { id: 'u4', name: 'post_id',   value: expr('$json.id'),                         type: 'string' }
]
```

Depois usar `appendOrUpdate` no Google Sheets. **Atenção:** o campo `columns` não pode ser configurado via SDK — precisa ser configurado manualmente na UI do n8n:
- Modo: **Map Each Column Manually** (ou autoMapInputData)
- Colunas de match: `data` + `horario`

---

## Estrutura recomendada da planilha

| data | horario | image_url | legenda | ig_user_id | publicado | post_id |
|------|---------|-----------|---------|------------|-----------|---------|
| DD/MM/AAAA | manha | https://... | texto + #tags | ID_NUMERICO | (vazio) | (vazio) |

- **`horario`**: usar sem acento — `manha` / `tarde`
- **`publicado`**: deixar vazio; o fluxo preenche com `Sim`
- **`ig_user_id`**: ID numérico da conta Instagram Business (ex: `17841400000000000`)

---

## Limitações e gotchas

| Problema | Causa | Solução |
|----------|-------|---------|
| `columns` field warning no SDK | Campo é um componente UI interativo do n8n | Configurar manualmente na UI após criar o workflow |
| Imagem não publica | `image_url` não é publicamente acessível | Hospedar em S3, Cloudflare, Imgur, etc. |
| Token expira | Access tokens do Instagram expiram | Usar Long-Lived Token (60 dias) ou System User Token |
| Sticky note warning | SDK `sticky()` content não aceita template literals com `\n` | Usar string simples com separadores de texto |

---

## Arquitetura de workflow com duas trilhas paralelas

```
Trigger Manhã (9h) → Ler Planilha (manhã) → Criar Container → Publicar → Set → Atualizar Planilha
Trigger Tarde (18h) → Ler Planilha (tarde) → Criar Container → Publicar → Set → Atualizar Planilha
```

No SDK, duas trilhas independentes usam `.add()` para iniciar cada uma:

```typescript
export default workflow('id', 'Nome')
  .add(morningTrigger).to(A).to(B).to(C)
  .add(eveningTrigger).to(D).to(E).to(F);
```

---

## Referência de nós utilizados

| Nó | Tipo SDK | Versão |
|----|---------|--------|
| Schedule Trigger | `trigger` | 1.3 |
| Google Sheets | `node` | 4.7 |
| HTTP Request | `node` | 4.4 |
| Edit Fields (Set) | `node` | 3.4 |

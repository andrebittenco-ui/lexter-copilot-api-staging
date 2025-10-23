# Knowledge Blocks – Requisitos & Primeira Especificação (v0.1)

## 1. Objetivo
Fornecer uma maneira simples e configurável de injetar trechos de conhecimento (Knowledge Blocks – KBs) nas mensagens dos agentes **somente quando condições pré-definidas forem atendidas**.

---

## 2. Conceitos-chave
* **Knowledge Block (KB):** texto curto, reutilizável e independente de idioma.
* **Trigger:** condição que dispara a inclusão do KB (ex.: tempo sem resposta, etapa do funil, probabilidade de churn, etc.).
* **Target:** agente(s) ou estágio(s) onde o KB pode ser aplicado.
* **Frequency / Cool-down:** regras de quantas vezes o KB pode aparecer.

---

## 3. Tipos de KB (versão inicial)
| Tipo | Descrição Rápida | Uso principal |
|------|-----------------|---------------|
| `incentive_message` | Gera urgência apontando ganho financeiro ao avançar | Engajamento & Documentos |
| `progress_update` | Mostra ao cliente o que já foi feito e o que falta | Transparência |
| `follow_up_reminder` | Reativa conversa após X horas de silêncio do agente | Retomada |
| `problem_hint` | Sugere próximo passo quando o cliente demonstra bloqueio | Suporte |
| `random_engagement` | Pequenas mensagens positivas enviadas de forma esporádica | Manter relacionamento |

> Mantenha a lista curta – novos tipos só com justificativa clara.

---

## 4. Esquema de Configuração (YAML)
```yaml
id: "incentivo_valor_beneficio"
type: "incentive_message"
content: |
  Você sabia que ao concluir esta etapa você pode começar a receber **R$ {{salario_minimo}} por mês**? Vamos avançar agora para garantir esse valor o quanto antes!
triggers:
  - when_agent in ["ASK_DOCS_TO_CLIENT_AGENT", "RETRY_CONTACT"]
  - stage == "ADMINISTRATIVE_CASE_INSTRUCTION"
  - only_once_per_conversation: true
frequency:
  cooldown_hours: 6  # evita repetição excessiva
```
Campos mínimos obrigatórios:
* `id` (string única)
* `type` (um dos Tipos acima)
* `content` (markdown ou texto cru)

Campos opcionais recomendados:
* `triggers` (lista de expressões simples ou funções registradas)
* `frequency` (regras de repetição)
* `priority` (0-100, default 50)
* `enabled` (bool, default true)

---

### 4.1 Estrutura de Arquivos & Loader Atual
Os Knowledge Blocks vigentes ficam em **arquivos YAML** dentro de
`lexter_copilot/services/knowledge_blocks/assets/*.yml`.

Formato real já utilizado (trecho de `engajamento.yml`):
```yaml
urgencia_prazo_responsavel:
  name: Urgência de Prazo Responsável
  description: Técnicas para comunicar urgência de forma responsável e empática
  content: |
    Texto completo do bloco...
  examples:
    - Exemplo 1
    - Exemplo 2
```
O loader `services/knowledge_blocks/crud.py` percorre esse diretório,
cria instâncias do modelo `KnowledgeBlock` de `schemas.py` e as mantém
em cache:
```python
knowledge_blocks = load_all_knowledge_blocks()  # chave = code
```
Campos existentes no modelo atual:
* `code`: identificador único (string)
* `name`: título legível
* `description`: descrição curta
* `content`: corpo em Markdown
* `examples`: lista de frases exemplo (opcional)

⚠️ *Ainda não existem campos de* `type`, `triggers`, `frequency`, etc.
Esses campos fazem parte da **extensão** proposta nesta especificação.

---

## 5. Snippet de Integração Proposto (Python)
```python
from pydantic import BaseModel, Field
from typing import List, Literal, Optional

class KBTrigger(BaseModel):
    expression: str  # ex. "stage == 'ADMINISTRATIVE_CASE_INSTRUCTION'"

class ExtendedKnowledgeBlock(BaseModel):
    """Modelo que **estende** o KnowledgeBlock atual com metadados de ativação"""

    code: str  # mantém compatibilidade com o loader atual
    type: Literal[
        "incentive_message",
        "progress_update",
        "follow_up_reminder",
        "problem_hint",
        "random_engagement",
    ]
    content: str
    triggers: List[KBTrigger] = Field(default_factory=list)
    frequency_hours: Optional[int] = 0
    priority: int = 50
    enabled: bool = True
```
A validação é leve – complexidade deve ficar nos avaliadores de trigger.

---

## 6. DOs & DONTs
**DOs**
1. Mantenha mensagens curtas, claras e sem jargões.
2. Use placeholders (`{{variavel}}`) para dados dinâmicos.
3. Defina triggers simples e fáceis de auditar.
4. Limite a frequência para evitar spam.

**DONTs**
1. Não criar KBs gigantes (máx. ~3 frases).
2. Não duplicar conteúdo que já exista no fluxo principal.
3. Evitar condições de trigger complexas demais para uma primeira versão.

---

## 7. Casos & Exemplos
### Caso 1 – *Incentivo Monetário Inicial*
*Objetivo*: motivar o cliente destacando que o benefício é igual a um salário mínimo mensal.
```yaml
id: "incentivo_beneficio_salario_minimo"
type: "incentive_message"
content: |
  Lembre-se: o BPC paga **R$ {{salario_minimo}} por mês**. Cada dia de atraso é um salário que você deixa de receber. Vamos avançar? 💰
triggers:
  - when_agent == "ASK_DOCS_TO_CLIENT_AGENT"
  - position == "first_message"  # somente na primeira interação do agente
```

### Caso 2 – *Atualização de Progresso*
*Objetivo*: informar o cliente sobre avanço na coleta de documentos.
```yaml
id: "progress_update_docs"
type: "progress_update"
content: |
  Progresso: **{{docs_coletados}}/{{docs_totais}} documentos recebidos**. Faltam apenas {{docs_restantes}} para concluirmos esta etapa!
triggers:
  - when_agent == "ASK_DOCS_TO_CLIENT_AGENT"
  - every_n_messages: 3  # a cada 3 mensagens do agente
```

---

## 8. Roadmap Próximo Passo
1. Implementar parser de YAML → `KnowledgeBlock`.
2. Adaptar `SubAgent` em `schemas.py` para receber lista de KBs filtradas por trigger.
3. Guardar métricas de uso (para ajuste de frequência/prioridade).

> Este documento foca **apenas** nos requisitos; alterações no código serão feitas em arquivos específicos em próximas versões.

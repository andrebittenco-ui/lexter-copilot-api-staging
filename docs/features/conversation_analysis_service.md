# Serviço de Análise de Conversa

## Visão Geral

O serviço de análise de conversa (`conversation_analysis.py`) foi criado para implementar o controle inteligente de conversas conforme especificado na arquitetura do Concierge Universal Agent.

## Funcionalidades

### 1. Análise de Qualidade da Conversa

- **HOT**: Cliente engajado, respondendo rapidamente, fazendo perguntas
- **WARM**: Cliente interessado mas cauteloso, respostas moderadas
- **COLD**: Cliente desengajado, respostas curtas/tardias, pouco interesse

### 2. Determinação de Fase da Conversa

- **DISCOVERY**: Descobrindo o problema, baixa confiança no benefício
- **QUALIFICATION**: Benefício identificado com confiança, coletando detalhes
- **REENGAGEMENT**: Cliente frio, precisa reaquecer o interesse

### 3. Métricas de Engajamento

- **Engagement Level** (0-1): Nível quantificado de engajamento
- **Transfer Readiness Score** (0-1): Prontidão para transferência
- **Escalation Signals**: Sinais que indicam necessidade de escalação

## Uso

```python
from lexter_copilot.services.claim_configs.functions.conversation_analysis import analyze_conversation
from lexter_copilot.memory.base import AgentMemory, MemoryKey
from lexter_copilot.memory.laas_messages import LaasMessagesMemoryPiece
from lexter_copilot.schemas.base import HeaderArgs

# Configurar memória
memory = AgentMemory(pieces={
    MemoryKey.LAAS_MESSAGES: LaasMessagesMemoryPiece(
        partner_id=partner_id,
        claim_id=claim_id
    )
})

# Executar análise
result = analyze_conversation(
    memory=memory,
    header_args=HeaderArgs(claim_id=claim_id, partner_id=partner_id)
)

# Usar resultados
if result.conversation_quality == ConversationQuality.HOT:
    # Cliente engajado - acelerar processo
elif result.transfer_readiness_score >= 0.8:
    # Pronto para transferência
elif "explicit_human_request" in result.escalation_signals:
    # Escalar para humano imediatamente
```

## Schemas

### ConversationAnalysisResult

```python
class ConversationAnalysisResult(BaseModel):
    conversation_quality: ConversationQuality  # HOT, WARM, COLD
    engagement_level: float  # 0.0 - 1.0
    conversation_phase: ConversationPhase  # DISCOVERY, QUALIFICATION, REENGAGEMENT
    transfer_readiness_score: float  # 0.0 - 1.0
    escalation_signals: List[str]  # Lista de sinais de escalação
    context_analysis: str  # Análise detalhada
    engagement_indicators: List[str]  # Indicadores específicos
    conversation_insights: List[str]  # Insights sobre padrões
```

## Sinais de Escalação

- `explicit_human_request`: Cliente pediu para falar com advogado/pessoa
- `conversation_cold_too_long`: Conversa fria por muito tempo
- `multiple_benefit_confusion`: Confusão entre vários benefícios
- `legal_complexity_detected`: Complexidade jurídica alta
- `technical_issues`: Problemas técnicos na conversa

## Integração com Arquitetura

Este serviço faz parte do pipeline de processamento pré-prompt proposto na arquitetura do Concierge Universal, permitindo:

1. **Controle de Qualidade**: Monitorar engajamento em tempo real
2. **Decisões Inteligentes**: Basear transferências em dados quantitativos
3. **Adaptação Dinâmica**: Ajustar estratégia conforme o estado da conversa
4. **Prevenção de Problemas**: Detectar sinais de escalação precocemente

## Exemplo Completo

Veja `docs/examples/conversation_analysis_example.py` para um exemplo completo de uso.

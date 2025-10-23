# Cenário Complexo: Mudança de Trilha Durante Conversa

## Contexto do Cenário
Este documento exemplifica um caso real onde o agente inicialmente classifica o problema como um tipo de benefício, atinge o threshold de confiança, entra numa trilha específica, mas depois descobre que se trata de outro tipo de benefício completamente diferente.

## Caso: "Problema no Trabalho" → Trabalhista → Previdenciário

### Timeline da Conversa

| **#** | **Mensagem do Usuário** | **Classificação Atual** | **Contexto do Agente** | **Ação do Agente** |
|-------|-------------------------|-------------------------|------------------------|-------------------|
| 1 | "Oi, estou com um problema no trabalho" | **Trabalhista**: 45%<br/>**Civil**: 25%<br/>**Previdenciário**: 20%<br/>**Criminal**: 10% | **Fase 1 - Classificação**<br/>Memória: Todos os Benefits<br/>Threshold: 70% | "Posso te ajudar! Pode me contar mais sobre que tipo de problema está enfrentando no trabalho?" |
| 2 | "Meu chefe está me tratando mal e acho que é perseguição" | **Trabalhista**: 70%<br/>**Civil**: 20%<br/>**Criminal**: 10% | **THRESHOLD ATINGIDO**<br/>**Fase 2 - Trilha Específica**<br/>Benefit: trabalhista_assedio<br/>Stage: trabalhista_001 | **ENTRA NA TRILHA TRABALHISTA**<br/>"Entendo que pode ser assédio moral. Vou te fazer algumas perguntas para entender melhor. Há quanto tempo isso acontece?" |
| 3 | "Faz uns 6 meses. Ele me xinga, me humilha na frente dos colegas" | **Trabalhista**: 85%<br/>**Assédio Moral**: 90% | **Trilha Ativa**: Trabalhista<br/>Stage: trabalhista_001<br/>Key Questions da etapa atual | "Isso é muito sério. Você tem testemunhas? Algum colega presenciou essas situações?" |
| 4 | "Sim, vários colegas viram. Inclusive o pessoal do RH já sabe" | **Trabalhista**: 90%<br/>**Assédio Moral**: 95% | **Trilha Ativa**: Trabalhista<br/>Stage: trabalhista_001<br/>Coletando evidências | "Perfeito. Você documentou alguma dessas situações? E-mails, mensagens, atas de reunião?" |
| 5 | "Tenho alguns e-mails dele sendo grosseiro. Mas olha, tem uma coisa... isso começou depois que pedi afastamento médico por depressão" | **Trabalhista**: 75%<br/>**Previdenciário**: 60%<br/>**⚠️ NOVA INFORMAÇÃO** | **CONFLITO DETECTADO**<br/>Trilha ativa vs. nova classificação<br/>Necessita reavaliação | "Entendi. Quando você pediu esse afastamento médico? E qual foi a reação da empresa?" |
| 6 | "Pedi em janeiro, tenho laudo médico dizendo que a depressão foi causada pelo trabalho. A empresa negou o afastamento e disse que eu estava 'inventando'" | **Previdenciário**: 80%<br/>**Auxílio-Doença**: 85%<br/>**Trabalhista**: 70% | **⚠️ RECLASSIFICAÇÃO NECESSÁRIA**<br/>Novo threshold atingido<br/>Benefício principal mudou | **PONTO DE DECISÃO**<br/>"Essa informação muda muito o cenário. Você tem um caso tanto trabalhista quanto previdenciário. O principal agora é garantir seus direitos ao auxílio-doença. Posso focar nisso?" |
| 7 | "Sim, preciso muito desse auxílio. Não estou conseguindo trabalhar" | **Previdenciário**: 95%<br/>**Auxílio-Doença**: 90%<br/>**Trabalhista**: 60% (secundário) | **MIGRAÇÃO DE TRILHA**<br/>**Nova trilha ativa**: Previdenciário<br/>Stage: previdenciario_001<br/>Contexto preservado da trilha anterior | **MUDANÇA DE TRILHA EXECUTADA**<br/>"Perfeito! Vou te ajudar com o auxílio-doença. Você já deu entrada no INSS? E esse laudo médico, ele especifica que a depressão tem relação com o trabalho?" |

## Estados Técnicos do Sistema

### Estado 1-4: Trilha Trabalhista Ativa
```python
agent_state = {
    "phase": "specific_track",
    "active_benefit": "trabalhista_assedio",
    "current_stage": "trabalhista_001",
    "confidence": 0.90,
    "classification": {
        "trabalhista": 0.90,
        "civil": 0.05,
        "previdenciario": 0.05
    },
    "collected_info": [
        "duration: 6 months",
        "witnesses: yes",
        "hr_aware: yes",
        "evidence: emails"
    ]
}
```

### Estado 5: Conflito Detectado
```python
agent_state = {
    "phase": "conflict_resolution",
    "active_benefit": "trabalhista_assedio",  # Trilha atual
    "current_stage": "trabalhista_001",
    "conflict_detected": True,
    "new_classification": {
        "previdenciario": 0.60,  # Nova informação
        "trabalhista": 0.75      # Trilha atual
    },
    "trigger_info": "afastamento médico por depressão",
    "action_needed": "reclassify_or_continue"
}
```

### Estado 6-7: Migração de Trilha
```python
agent_state = {
    "phase": "track_migration",
    "previous_benefit": "trabalhista_assedio",
    "active_benefit": "previdenciario_auxilio_doenca",
    "current_stage": "previdenciario_001",
    "confidence": 0.95,
    "classification": {
        "previdenciario": 0.95,
        "trabalhista": 0.60  # Mantido como secundário
    },
    "preserved_context": {
        "from_trabalhista": [
            "employer_harassment: confirmed",
            "witnesses: available",
            "evidence: emails",
            "hr_involvement: yes"
        ]
    },
    "migration_reason": "user_priority_shifted"
}
```

## Regras de Migração de Trilha

### 1. Detecção de Conflito
```python
def detect_track_conflict(current_classification, new_info_classification):
    """
    Detecta quando nova informação cria conflito significativo
    """
    if new_info_classification.max_confidence > 0.70:
        confidence_gap = abs(
            current_classification.max_confidence -
            new_info_classification.max_confidence
        )

        if confidence_gap < 0.15:  # Conflito próximo
            return "MINOR_CONFLICT"
        elif new_info_classification.max_confidence > current_classification.max_confidence:
            return "MAJOR_CONFLICT"

    return "NO_CONFLICT"
```

### 2. Estratégias de Resolução

#### **Conflito Menor** (gap < 15%)
- **Ação**: Pergunta de esclarecimento
- **Exemplo**: "Você quer focar no assédio ou no auxílio médico primeiro?"

#### **Conflito Maior** (nova classificação > atual)
- **Ação**: Propõe migração de trilha
- **Exemplo**: "Essa informação muda o foco. Sugiro priorizarmos o auxílio-doença."

#### **Múltiplos Benefícios Válidos**
- **Ação**: Oferece escolha ao usuário
- **Exemplo**: "Você tem direito aos dois. Qual quer resolver primeiro?"

### 3. Preservação de Contexto

```python
def migrate_track(from_benefit, to_benefit, collected_info):
    """
    Migra de uma trilha para outra preservando informações relevantes
    """
    preserved_context = {}

    # Identifica informações reutilizáveis
    for info in collected_info:
        if is_relevant_across_benefits(info, from_benefit, to_benefit):
            preserved_context[info.key] = info.value

    # Adiciona contexto da trilha anterior
    preserved_context["previous_track"] = {
        "benefit": from_benefit,
        "stage_reached": current_stage,
        "completion_level": calculate_completion(collected_info)
    }

    return preserved_context
```

## Cenários de Teste Adicionais

### Cenário A: Civil → Trabalhista
**Situação**: Cliente reclama de vizinho barulhento, mas revela que o vizinho é seu chefe.

### Cenário B: Previdenciário → Criminal
**Situação**: Cliente quer aposentadoria, mas revela que sofreu fraude previdenciária.

### Cenário C: Três Trilhas Simultâneas
**Situação**: Acidente de trabalho que gera direitos trabalhistas, previdenciários e civis.

## Métricas de Sucesso

1. **Taxa de Migração Bem-Sucedida**: > 90%
2. **Preservação de Contexto**: > 95% das informações relevantes mantidas
3. **Satisfação do Usuário**: Não há confusão perceptível na transição
4. **Tempo de Detecção**: Conflito identificado em < 2 turnos da nova informação

## Implementação Técnica

### Hooks de Monitoramento
```python
@monitor_classification_changes
def process_user_message(message, current_state):
    new_classification = classify_message(message)

    if detect_track_conflict(current_state.classification, new_classification):
        trigger_conflict_resolution(current_state, new_classification)

    return updated_state
```

### Interface de Decisão
```python
def resolve_track_conflict(conflict_type, user_preferences, context):
    if conflict_type == "MAJOR_CONFLICT":
        return propose_track_migration(context)
    elif conflict_type == "MINOR_CONFLICT":
        return request_clarification(context)
    else:
        return continue_current_track(context)
```

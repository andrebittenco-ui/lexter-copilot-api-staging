# Abandono Automático de Claims Inativos

## Objetivo
Implementar um job automatizado que gerencia claims inativos através de uma abordagem híbrida: auto-abandono para estágio SCREENING (alto volume) após 5 dias e alertas para todos os outros estágios após 15 dias para revisão manual. A reativação acontece automaticamente através do sistema de agentes existente quando o requerente envia novas mensagens.

## Contexto
O time comercial identificou a necessidade de gerenciar automaticamente processos onde o requerente não responde após a última mensagem do agente. A solução implementa diferentes estratégias por estágio:

- **SCREENING (Auto-abandon)**: Abandono automático após 5 dias devido ao alto volume e menor complexidade
- **Outros estágios (Alert-only)**: Alertas após 15 dias para revisão manual devido à complexidade/importância
- **Reativação automática**: Processos abandonados voltam automaticamente quando requerente responde
- **Organização do pipeline**: Claims abandonados saem da visualização ativa
- **Métricas precisas**: Controle de abandono mais eficiente por tipo de processo

## Esquema/Estrutura

### Tabelas Envolvidas (Data Lake)
```sql
-- Claims principais
gold_data_eng_{environment}.laas_claims
- partner_id: string
- _id: string (claim_id)
- status: string (ACTIVE, ARCHIVED, PENDING_APPROVAL)
- stage: string (incluindo ABANDONED)
- ai_enabled: boolean
- last_contact: timestamp
- last_message: json (sender, timestamp)

-- Messages para validação
gold_data_eng_{environment}.laas_messages
- claim_id: string
- sender: string (APPLICANT, USER, AI)
- timestamp: timestamp
```

### API Endpoints Utilizados
```typescript
// Obter claim individual
GET /claims/{claim_id}

// Abandonar claim
PATCH /claims/{claim_id}/abandon
Body: { reason: string }

// Atualizar stage (para desabandono)
PATCH /claims/{claim_id}/stage
Body: { stage: ClaimStage }
```

### Schemas de Dados
```python
class AbandonmentCandidate(BaseModel):
    partner_id: str
    claim_id: str
    stage: str
    status: str
    last_contact: str
    last_agent_message_timestamp: int
    days_since_last_agent_message: int

class StageAbandonmentConfig(BaseModel):
    threshold: int                  # Dias sem resposta antes da ação
    auto_abandon_enabled: bool      # Se deve abandonar automaticamente
    send_slack_alerts: bool         # Se deve enviar alertas de abandono
    alert_threshold_reached: bool   # Se deve alertar quando threshold atingido

class AbandonmentJobConfig(BaseModel):
    days_threshold: int = 15        # Threshold padrão para estágios não configurados
    query_limit: int = 1000
    enabled: bool = True
    stage_configs: Dict[str, StageAbandonmentConfig] # Configurações por estágio
    slack_channel_override: str = None
```

## Requisitos Funcionais

### 1. Identificação de Claims por Estágio
- Buscar claims com status ACTIVE
- AI habilitado (`ai_enabled = true`)
- Última mensagem enviada por agente (USER ou AI) há mais de threshold específico do estágio
- Não receberam resposta do APPLICANT após a última mensagem do agente
- Excluir números de teste configurados

### 2. Processamento Híbrido por Estágio

#### SCREENING (Auto-abandon)
- **Threshold**: 5 dias sem resposta
- **Ação**: Abandono automático
- **Motivo**: "Abandono automático - sem resposta por 5 dias"
- **Notificação**: Não envia alertas (evita ruído por alto volume)
- **Justificativa**: Estágio de triagem com alto volume e menor complexidade

#### Outros Estágios (Alert-only)
- **Threshold**: 15 dias sem resposta (padrão)
- **Ação**: Apenas alertas para revisão manual
- **Notificação**: Alertas detalhados com informações do estágio
- **Justificativa**: Estágios complexos requerem análise manual
- **Estágios incluídos**:
  - COMMERCIAL_CLOSURE, ADMINISTRATIVE_*, COMMERCIAL_RENEGOTIATION
  - JUDICIAL_*, IN_COLLECTION

### 3. Configuração Flexível por Estágio
- Cada estágio pode ter threshold personalizado
- Modo auto-abandon ou alert-only configurável
- Padrões inteligentes para estágios não configurados:
  - Threshold: 15 dias
  - Auto-abandon: desabilitado
  - Alertas de threshold: habilitados

### 4. Reativação Automática
- Claims abandonados são automaticamente reativados pelo sistema de agentes existente
- Quando uma nova mensagem do requerente é recebida, o agente restaura o claim para o stage anterior
- Processo transparente que não requer job separado

### 5. Configuração por Ambiente
- **Staging**: Execução a cada 2 horas, limite de 100 candidatos
- **Production**: Execução a cada 1 hora em horário comercial, limite de 1000 candidatos
- Feature flag: `FUP_AUTO_ABANDON_INACTIVE_CLAIMS`

### 6. Monitoramento e Alertas Diferenciados

#### Notificações de Abandono (SCREENING)
- Enviadas quando claims são realmente abandonados
- Resumo por parceiro com IDs dos processos
- Canal Slack configurável

#### Notificações de Threshold (Outros Estágios)
- Enviadas quando threshold é atingido mas claim não foi abandonado
- Detalhes por estágio para decisão manual
- Informações para revisão: parceiros, estágios, quantities

## Casos de Uso

### Caso 1: Auto-abandon SCREENING
```
Situação: Claim em SCREENING onde agente enviou mensagem há 6 dias sem resposta
Ação:
1. Job identifica claim como candidato para auto-abandon
2. Valida via API que não houve resposta do requerente
3. Marca como ABANDONED automaticamente
4. Preserva stage anterior (SCREENING)
5. Não envia notificação (evita ruído)
```

### Caso 2: Alert-only para Outros Estágios
```
Situação: Claim em IN_JUDICIAL_PROCESS onde agente enviou mensagem há 16 dias sem resposta
Ação:
1. Job identifica claim como candidato
2. Valida via API que não houve resposta do requerente
3. NÃO abandona automaticamente
4. Envia alerta Slack para revisão manual
5. Equipe decide se deve abandonar ou continuar
```

### Caso 3: Reativação Automática
```
Situação: Claim ABANDONED recebe nova mensagem do requerente
Ação:
1. Sistema de agentes detecta nova mensagem em claim ABANDONED
2. Agente automaticamente restaura claim para stage anterior
3. Status permanece ACTIVE
4. Conversa continua normalmente
```

### Caso 4: Configuração Personalizada
```
Situação: Estágio específico precisa de threshold diferente
Configuração:
1. Adicionar estágio em stage_configs
2. Definir threshold personalizado
3. Configurar modo (auto-abandon ou alert-only)
4. Job aplica regras específicas
```

## DOs e DON'Ts

### DOs ✅
1. **Usar abordagem híbrida por estágio**: Auto-abandon apenas para SCREENING, alertas para outros
2. **Preservar contexto**: Sempre salvar stage anterior para possível restauração
3. **Validar individualmente**: Confirmar elegibilidade via API antes de qualquer ação
4. **Configurar diferenciadamente**: Thresholds e comportamentos específicos por estágio
5. **Isolar falhas**: Uma claim com erro não deve impedir processamento das outras
6. **Configurar por ambiente**: Diferentes frequências e limites para staging/production
7. **Usar feature flag**: Permitir ativação/desativação rápida
8. **Excluir testes**: Filtrar números de telefone de teste
9. **Notificação inteligente**: Alertas apenas quando necessário (evitar spam)

### DON'Ts ❌
1. **Não abandonar sem validação**: Sempre confirmar via API antes de qualquer ação
2. **Não perder contexto**: Nunca abandonar sem preservar stage anterior
3. **Não processar testes**: Evitar contaminar métricas com dados de teste
4. **Não falhar silenciosamente**: Sempre logar erros e continuar processamento
5. **Não sobrecarregar**: Usar limites de query e timeouts apropriados
6. **Não spam de notificações**: Alertas apenas para ações relevantes
7. **Não abandonar recém-criados**: Garantir período mínimo antes de considerar abandono
8. **Não aplicar regra única**: Respeitar especificidades de cada estágio
9. **Não abandonar estágios complexos**: Apenas alert-only para estágios que requerem revisão manual

## Roadmap/Próximos Passos

### Fase 1: Implementação Híbrida (Concluída) ✅
1. ✅ Query SQL com thresholds por estágio
2. ✅ Lambda handler com processamento diferenciado
3. ✅ Schemas flexíveis com configuração por estágio
4. ✅ Feature flag e configuração por ambiente
5. ✅ Notificações Slack diferenciadas
6. ✅ Integração com sistema de agentes para reativação
7. ✅ Modo auto-abandon para SCREENING
8. ✅ Modo alert-only para outros estágios

### Fase 2: Melhorias e Monitoramento (Sprint +1)
1. Dashboard de métricas de abandono por estágio
2. Análise de padrões de abandono por parceiro e estágio
3. Configuração de thresholds personalizados por parceiro
4. Otimizações de performance
5. Limite de frequência de alertas para evitar spam

### Fase 3: Expansão (Futuro)
1. Thresholds baseados em machine learning
2. Notificações personalizadas por parceiro
3. Integração com CRM para follow-up
4. Predição de abandono por estágio
5. Workflows automáticos por tipo de processo

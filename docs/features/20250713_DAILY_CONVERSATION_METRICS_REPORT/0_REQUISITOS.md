# Daily Conversation Metrics Report - Requisitos

## Objetivo

Desenvolver um job automatizado que gera relatórios diários de métricas de conversas no sistema LAAS, fornecendo insights quantitativos sobre atividade, performance e engajamento das conversas para suporte à tomada de decisões estratégicas.

## Contexto

O sistema LAAS processa centenas de conversas diariamente com clientes, advogados e assistentes IA. Atualmente, não existe uma visão consolidada das métricas de conversas que permita avaliar:
- Volume de atividade diária
- Eficiência do atendimento
- Padrões de engajamento
- Performance dos assistentes IA
- Distribuição de tipos de mensagem

A criação deste relatório automatizado permitirá:
- Monitoramento contínuo da performance do sistema
- Identificação de tendências e padrões
- Suporte à tomada de decisões sobre otimizações
- Transparência para stakeholders sobre métricas operacionais

## Esquema/Estrutura

### Estrutura do Job
```
lexter_copilot/jobs/daily_conversation_metrics/
├── Dockerfile.daily-conversation-metrics
├── lambda_handler.py
├── schemas.py
├── data_lake_queries.py  # NEW: Athena queries for data lake
├── metrics_processor.py
└── report_generator.py
```

### Arquitetura de Dois Estágios

#### Estágio 1: Query do Data Lake (Athena)
- Consulta eficiente no data lake para obter dataset candidato
- Identificação de claims com possível atividade no período
- Filtragem inicial por data/timestamps
- Dados podem estar desatualizados mas servem como filtro

#### Estágio 2: Validação via API (LAAS Core)
- Validação com dados em tempo real
- Verificação de critérios específicos
- Obtenção de dados precisos para métricas
- Processamento apenas do subset filtrado

### Estrutura de Dados de Entrada
```python
class MetricsJobInput(BaseModel):
    partner_id: str
    start_date: str  # YYYY-MM-DD
    end_date: str    # YYYY-MM-DD

class DataLakeQueryResult(BaseModel):
    claim_id: str
    partner_id: str
    last_activity_timestamp: int
    message_count_estimate: int
    stage: Optional[str] = None

class ConversationMetrics(BaseModel):
    total_active_conversations: int
    total_messages_exchanged: int
    messages_by_type: Dict[str, int]
    average_response_time: float
    conversations_by_stage: Dict[str, int]
    ai_vs_human_messages: Dict[str, int]
```

### Integração com Data Lake (Athena)
- **Database**: `gold_data_eng_production` ou `silver_lexter_bsp_production`
- **Tables**: Claims, messages, conversas
- **Query Engine**: AWS Athena com AWS Data Wrangler
- **Propósito**: Filtrar grandes volumes de dados eficientemente

### Integração com APIs
- **LAAS Core API**: Validação e dados em tempo real
- **Documents Pipeline**: Upload e processamento do HTML
- **Slack API**: Compartilhamento do link do relatório

## Requisitos Funcionais

### RF001 - Execução Automatizada
- O job deve executar diariamente às 9h (horário de Brasília)
- Deve analisar conversas com atividade no dia anterior (D-1)
- Deve ser configurável por ambiente (staging/production)

### RF002 - Coleta de Dados em Dois Estágios

#### RF002.1 - Query do Data Lake
- Consultar data lake via Athena para obter claims candidatos
- Filtrar por período específico (D-1)
- Identificar claims com possível atividade no período
- Retornar dataset reduzido para processamento

#### RF002.2 - Validação via API
- Validar dados do data lake com APIs em tempo real
- Verificar critérios específicos de atividade
- Obter dados precisos para cálculo de métricas
- Processar apenas subset filtrado

### RF003 - Processamento de Métricas
- **Total de conversas ativas**: Contagem de claims únicos validados
- **Total de mensagens**: Soma de todas as mensagens do período
- **Métricas por tipo**: Distribuição por MessageType
- **Tempo médio de resposta**: Intervalo entre mensagens user/assistant
- **Distribuição por stage**: Agrupamento por ClaimStage
- **Atividade AI vs Humana**: Comparação entre mensagens AI e USER

### RF004 - Geração do Relatório
- Criar template HTML responsivo com métricas
- Incluir gráficos e visualizações (Chart.js)
- Formatação profissional com branding Lexter
- Geração de arquivo único autocontido

### RF005 - Distribuição do Relatório
- Upload do HTML para documents pipeline
- Obtenção do link público do documento
- Envio de notificação via Slack com link e resumo
- Armazenamento do link para histórico

### RF006 - Monitoramento e Logs
- Logs detalhados de execução
- Métricas de performance do job
- Tratamento de erros e fallbacks
- Alertas em caso de falha

## Casos de Uso

### UC001 - Execução Diária Normal
**Cenário**: Job executando automaticamente às 9h
**Dados de entrada**: Data automática (D-1)
**Fluxo**:
1. Job inicia às 9h via cron
2. **Etapa 1**: Query no data lake via Athena
   - Consulta claims com atividade no período
   - Obtém dataset candidato (ex: 500 claims)
3. **Etapa 2**: Validação via API
   - Valida 500 claims com dados em tempo real
   - Filtra para claims realmente ativos (ex: 200 claims)
4. Processa mensagens dos 200 claims validados
5. Calcula métricas consolidadas
6. Gera relatório HTML
7. Envia para documents pipeline
8. Compartilha link via Slack

**Resultado esperado**: Relatório completo com dados precisos

### UC002 - Cenário de Alto Volume
**Cenário**: Dia com alta atividade (2000+ claims no data lake)
**Dados de entrada**: Data específica com alto volume
**Fluxo**:
1. Query no data lake retorna 2000 claims candidatos
2. Validação via API com paginação eficiente
3. Processa apenas subset validado (ex: 800 claims ativos)
4. Gera relatório normal

**Resultado esperado**: Performance otimizada mesmo com alto volume

### UC003 - Discrepância entre Data Lake e API
**Cenário**: Data lake desatualizado com dados incorretos
**Dados de entrada**: Claims no data lake que não existem mais na API
**Fluxo**:
1. Query no data lake retorna 300 claims candidatos
2. Validação via API filtra para 150 claims existentes
3. Processa apenas claims validados
4. Gera relatório com dados precisos

**Resultado esperado**: Relatório com dados corretos apesar de discrepâncias

### UC004 - Exemplo de Métricas Otimizadas
**Dados de entrada**:
- Data Lake: 1000 claims candidatos
- API Validation: 400 claims realmente ativos
- Processamento: 400 claims × média 8 mensagens = 3200 mensagens

**Métricas esperadas**:
```json
{
  "total_active_conversations": 400,
  "total_messages_exchanged": 3200,
  "messages_by_type": {
    "TEXT": 2800,
    "IMAGE": 200,
    "DOCUMENT": 200
  },
  "average_response_time": 2.1,
  "conversations_by_stage": {
    "SCREENING": 120,
    "IN_ADMINISTRATIVE_PROCESS": 160,
    "ADMINISTRATIVE_CASE_INSTRUCTION": 80,
    "JUDICIAL_CASE_INSTRUCTION": 40
  },
  "ai_vs_human_messages": {
    "AI": 1600,
    "USER": 1600
  }
}
```

## DOs e DON'Ts

### ✅ DOs
1. **Use Athena para filtro inicial**: Sempre consulte o data lake primeiro para reduzir volume
2. **Valide com APIs**: Sempre confirme dados do data lake com APIs em tempo real
3. **Implemente cache**: Cache resultados intermediários para otimizar performance
4. **Pagine eficientemente**: Use paginação tanto no Athena quanto nas APIs
5. **Monitore performance**: Inclua métricas de tempo de execução para ambos os estágios
6. **Trate discrepâncias**: Prepare-se para dados inconsistentes entre data lake e API
7. **Use feature flags**: Permita desabilitar o job remotamente
8. **Otimize queries**: Use filtros apropriados nas consultas Athena
9. **Mantenha logs detalhados**: Registre todas as etapas importantes
10. **Teste com dados reais**: Valide com cenários de produção

### ❌ DON'Ts
1. **Não confie apenas no data lake**: Sempre valide com dados em tempo real
2. **Não processe dados desnecessários**: Use o data lake para filtrar primeiro
3. **Não ignore timeouts**: Configure timeouts apropriados para Athena e APIs
4. **Não hardcode queries**: Use templates parametrizados para queries SQL
5. **Não gere relatórios vazios**: Sempre inclua contexto mesmo sem dados
6. **Não falhe por discrepâncias**: Implemente fallbacks para dados inconsistentes
7. **Não sobrecarregue APIs**: Use o data lake para reduzir chamadas à API
8. **Não ignore feature flags**: Sempre verifique se o job está habilitado
9. **Não misture responsabilidades**: Separe queries, validação e processamento
10. **Não esqueça de limpar recursos**: Libere conexões Athena e cache

## Vantagens da Abordagem de Dois Estágios

### Performance
- **Redução de 80-90%** no volume de dados processados via API
- **Queries paralelas** no data lake para múltiplos períodos
- **Cache eficiente** de resultados intermediários

### Confiabilidade
- **Dados em tempo real** para métricas críticas
- **Fallback gracioso** para discrepâncias
- **Validação dupla** de critérios de atividade

### Escalabilidade
- **Processamento eficiente** mesmo com milhares de claims
- **Paginação otimizada** em ambos os estágios
- **Arquitetura preparada** para crescimento

## Roadmap/Próximos Passos

### Fase 1: Configuração Base (Semana 1)
- [ ] Configurar estrutura do job no sistema
- [ ] Implementar Dockerfile e configurações
- [ ] Configurar deploy via jobs stack
- [ ] Adicionar configurações por ambiente

### Fase 2: Integração com Data Lake (Semana 2)
- [ ] Implementar queries Athena para claims candidatos
- [ ] Desenvolver sistema de cache para otimização
- [ ] Criar filtros eficientes por período
- [ ] Implementar tratamento de erros Athena

### Fase 3: Validação via API (Semana 3)
- [ ] Implementar validação em tempo real
- [ ] Desenvolver processador de métricas
- [ ] Criar sistema de reconciliação de dados
- [ ] Implementar paginação eficiente

### Fase 4: Geração e Distribuição (Semana 4)
- [ ] Criar template HTML responsivo
- [ ] Implementar geração de gráficos
- [ ] Integrar com documents pipeline
- [ ] Desenvolver sistema de distribuição via Slack

### Fase 5: Monitoramento e Otimização (Semana 5)
- [ ] Implementar logs detalhados
- [ ] Configurar alertas e monitoramento
- [ ] Otimizar performance de queries
- [ ] Documentar métricas e processos

### Melhorias Futuras
- [ ] Relatórios semanais e mensais
- [ ] Dashboard interativo
- [ ] Alertas automáticos para anomalias
- [ ] Integração com sistemas de BI
- [ ] Comparação histórica de métricas
- [ ] Machine learning para previsão de tendências

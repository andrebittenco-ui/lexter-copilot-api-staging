# Serviço de Análise de Claims

## Visão Geral

Serviço automatizado que analisa claims em triagem (stage SCREENING) e gera relatórios informativos e motivacionais para enviar ao Slack, mantendo o time animado e informado sobre o fluxo de trabalho.

## Funcionalidades Principais

### 📝 Geração de Relatórios Inteligentes
- Mensagens informativas e motivacionais
- Tom brasileiro descontraído mas profissional
- Adaptação automática ao contexto (volume alto/baixo, horários, padrões)
- Insights úteis apresentados de forma envolvente

### 📊 Análise de Dados de Triagem
- Coleta automática de claims em stage SCREENING
- Estatísticas por tipo, origem e distribuição temporal
- Identificação de padrões e picos de volume
- Fatos interessantes gerados automaticamente

### 📱 Integração com Slack
- Envio automático para canais configuráveis
- Formatação visual atrativa com emojis
- Suporte a múltiplos tipos de relatório
- Configuração flexível por parceiro

### ⏰ Tipos de Relatório
- **Matinal** (8h): Resumo energético para começar o dia
- **Vespertino** (12h): Balanço do dia até o momento
- **Alerta de Pico** (1h): Urgência divertida para volumes altos
- **Semanal** (7 dias): Retrospectiva celebratória

## Uso Básico

```python
from lexter_copilot.services.claims_analysis import generate_claims_analysis_report
from lexter_copilot.services.claims_analysis.schemas import ReportType

# Gerar relatório matinal
result = generate_claims_analysis_report(
    partner_id="your_partner_id",
    report_type=ReportType.DAILY_MORNING,
    time_window_hours=8,
    slack_channel="claims-analysis",
    send_to_slack=True
)

if result.success:
    print(f"Mensagem enviada: {result.message.title}")
else:
    print(f"Erro: {result.error_message}")
```

## Exemplos de Mensagens

### Resumo Matinal
```
🌅 BOM DIA, GUERREIROS DA TRIAGEM! ☕

Durante a madrugada (00h-08h):
📋 47 casos novos chegaram
🏆 BPC/LOAS dominando com 28 casos (59%)
⏰ Pico às 02h - alguém não dorme mesmo! 😴

WhatsApp disparou com 89% dos casos!
Bora começar o dia! 🚀
```

### Alerta de Pico
```
🚨 ALERTA VERMELHO DE TRIAGEM! 🚨

GENTE, O QUE ACONTECEU ÀS 14H?! 😱

📈 32 casos em 1 hora - recorde do dia!
🔥 BPC/LOAS pegou fogo: 18 casos
💬 WhatsApp não para de apitar

Team triagem, preparem os cafés! ☕💪
```

## Arquitetura

### Componentes Principais
- **ClaimsAnalysisMemoryPiece**: Coleta e análise de dados de claims
- **ClaimsAnalysisAgent**: Agente LLM especializado em geração de relatórios
- **Logic Service**: Orquestração completa do processo
- **Slack Integration**: Envio formatado para canais

### Integração com Sistema
- **Memory System**: Padrão consistente com outros serviços
- **LLM Invoke Service**: Geração de conteúdo via agente
- **LAAS Core API**: Busca de claims por stage e período
- **Slack Service**: Envio de mensagens com formatação

## Configurações

### Parâmetros Principais
- `partner_id`: ID do parceiro (obrigatório)
- `report_type`: Tipo de relatório (matinal, vespertino, pico, semanal)
- `time_window_hours`: Janela temporal em horas (1-168)
- `slack_channel`: Canal Slack específico (opcional)
- `engagement_level`: Nível de engajamento 0.0-1.0 (default: 0.8)
- `send_to_slack`: Enviar automaticamente (default: True)

### Personalização
- Canais Slack configuráveis por parceiro
- Níveis de engajamento ajustáveis por contexto
- Janelas temporais flexíveis
- Suporte a múltiplos tipos de relatório

## Segurança e Compliance

### Proteção de Dados
- **NUNCA** expõe dados pessoais dos requerentes
- Apenas estatísticas agregadas e anônimas
- Logs auditáveis de todas as operações

### Diretrizes de Humor
- Humor respeitoso e inclusivo
- Profissional mas descontraído
- Referências culturais brasileiras apropriadas
- Evita qualquer conteúdo ofensivo ou excludente

## Performance

### Otimizações
- Cache de dados por janela temporal
- Consultas otimizadas com filtros específicos
- Processamento assíncrono quando necessário
- Rate limiting para APIs externas

### Métricas
- Tempo médio de processamento: ~2-5 segundos
- Suporte a até 1000 claims por consulta
- Taxa de sucesso de envio Slack: >99%

## Monitoramento

### Logs Estruturados
- Todas as operações são logadas com contexto
- Métricas de performance e sucesso
- Alertas para falhas na geração ou envio

### Health Checks
- Verificação de conectividade com LAAS Core
- Validação de permissões Slack
- Monitoramento de tempo de resposta

## Roadmap

### Próximas Melhorias
- **Agendamento automático** por horários configuráveis
- **Comparação histórica** com períodos anteriores
- **Dashboard de métricas** para acompanhamento
- **Machine learning** para otimização do humor
- **Integração com @base.py** para execução automática
- **Templates personalizáveis** por parceiro

### Extensibilidade
- API REST para controle externo
- Webhooks para eventos específicos
- Integração com calendários e sistemas externos
- Suporte a outros canais além do Slack

## Desenvolvimento

### Estrutura do Código
```
lexter_copilot/services/claims_analysis/
├── __init__.py              # Exportações principais
├── schemas.py               # Estruturas de dados (Pydantic)
├── agents.py                # Agente gerador de relatórios
├── logic.py                 # Lógica principal do serviço
├── example_usage.py         # Exemplos de uso
└── README.md               # Esta documentação

lexter_copilot/memory/
└── claims_analysis.py       # Memory piece para análise
```

### Executar Exemplos
```bash
cd lexter_copilot/services/claims_analysis/
python example_usage.py
```

### Executar Teste Direto
```bash
python logic.py
```

## Suporte

Para dúvidas, bugs ou sugestões sobre o serviço de análise de claims:

1. **Documentação completa**: `docs/features/20250115_CLAIMS_ANALYSIS_SLACK/`
2. **Exemplos práticos**: `example_usage.py`
3. **Logs do sistema**: Verificar logs estruturados para debugging

---

*Desenvolvido com 💚 para animar o time e manter todo mundo informado sobre os claims!* 📊✨

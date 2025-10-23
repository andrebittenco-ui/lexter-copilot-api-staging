# Serviço de Análise de Claims

## Objetivo
Criar um serviço automatizado que analisa claims em triagem (stage SCREENING) e gera relatórios informativos e motivacionais para enviar ao Slack, mantendo o time animado e informado sobre o fluxo de trabalho.

## Contexto
A triagem é um momento crucial no processo de análise de claims, onde casos novos são analisados e categorizados. Para manter o time engajado e informado sobre o volume e tipos de casos recebidos, queremos criar um sistema que:

1. **Coleta dados**: Monitora claims em stage SCREENING
2. **Analisa padrões**: Identifica tendências, volumes e características interessantes
3. **Gera relatórios**: Cria mensagens informativas mas envolventes
4. **Distribui insights**: Envia para canais Slack específicos

## Esquema/Estrutura

### Memory Piece - TriagemMemoryPiece
```python
class TriagemMemoryPiece(BaseMemoryPiece):
    """Memory piece para coleção de claims de triagem"""
    key: MemoryKey = MemoryKey.TRIAGEM_CLAIMS
    partner_id: str
    time_window_hours: int = 24  # Janela temporal padrão
    _triagem_claims: Optional[List[Claim]] = None
    _summary_stats: Optional[Dict[str, Any]] = None
    _last_update: Optional[datetime] = None
```

### Estrutura de Dados
```python
# Estatísticas de Triagem
{
    "total_claims": 150,
    "period_start": "2025-01-15T00:00:00Z",
    "period_end": "2025-01-15T23:59:59Z",
    "claim_types": {
        "BPC/LOAS": 85,
        "APOSENTADORIA": 45,
        "AUXILIO_DOENCA": 20
    },
    "top_sources": {
        "WhatsApp": 120,
        "Site": 25,
        "Telefone": 5
    },
    "hourly_distribution": {
        "08": 15, "09": 25, "10": 20, ...
    },
    "interesting_facts": [
        "Pico de claims às 14h (32 casos)",
        "BPC/LOAS representa 57% dos casos",
        "Apenas 3% vieram por telefone"
    ]
}
```

### Estrutura do Serviço
```
lexter_copilot/services/triagem_humor/
├── __init__.py              # Exportações principais
├── schemas.py               # Estruturas de dados
├── logic.py                 # Lógica principal
├── agents.py                # Agente gerador de humor
├── memory_piece.py          # Memory piece para triagem
├── example_usage.py         # Exemplos de uso
└── README.md               # Documentação consolidada
```

## Requisitos Funcionais

### 1. Coleta de Dados de Triagem
- Buscar claims com stage "SCREENING" em janela temporal configurável
- Extrair metadados relevantes (tipo de claim, horário, origem, etc.)
- Calcular estatísticas agregadas (volumes, distribuições, picos)
- Identificar padrões interessantes ou inusitados

### 2. Análise Inteligente
- Detectar tendências no volume de triagem
- Identificar tipos de claim mais comuns
- Calcular distribuição temporal (picos de horário)
- Comparar com períodos anteriores quando possível

### 3. Geração de Humor
- Criar mensagens descontraídas mas informativas
- Usar tom brasileiro e referências culturais apropriadas
- Incluir emojis e formatação visual atrativa
- Adaptar o humor ao contexto (volume alto/baixo, tipos interessantes)

### 4. Distribuição Slack
- Enviar mensagens formatadas para canais específicos
- Usar cores e anexos visuais apropriados
- Incluir estatísticas principais de forma digerível
- Permitir configuração de horários de envio

### 5. Configurabilidade
- Janela temporal ajustável (últimas 24h, 12h, 8h, etc.)
- Canais Slack configuráveis por parceiro
- Horários de envio personalizáveis
- Filtros por tipo de claim ou origem

## Casos de Uso

### Caso 1: Resumo Diário Matinal
```
🌅 BOM DIA, GUERREIROS DA TRIAGEM! ☕

Durante a madrugada (00h-08h):
📋 47 casos novos chegaram
🏆 BPC/LOAS dominando com 28 casos (59%)
⏰ Pico às 02h - alguém não dorme mesmo! 😴

Top 3 da noite:
🥇 BPC/LOAS (28 casos) - aposentados insones?
🥈 Auxílio Doença (12 casos) - gripe de verão?
🥉 Aposentadoria (7 casos) - planejando o futuro!

WhatsApp disparou com 89% dos casos. Site brigou firme com 11%!

Bora começar o dia! 🚀
```

### Caso 2: Alerta de Pico
```
🚨 ALERTA VERMELHO DE TRIAGEM! 🚨

GENTE, O QUE ACONTECEU ÀS 14H?! 😱

📈 32 casos em 1 hora - recorde do dia!
🔥 BPC/LOAS pegou fogo: 18 casos
💬 WhatsApp não para de apitar

Será que foi aquele post viral no Instagram? 🤔
Ou o pessoal resolveu aproveitar a pausa do almoço? 🍽️

Team triagem, preparem os cafés! ☕💪
```

### Caso 3: Resumo Semanal
```
📊 RETROSPECTIVA SEMANAL DA TRIAGEM 📊

Esta semana foi ÉPICA! 🎉

🏁 Total: 1.247 casos atendidos
📈 +23% vs semana passada
🏆 Terça-feira foi o dia campeão (198 casos)

Hall da Fama dos Tipos:
🥇 BPC/LOAS: 712 casos (57%)
🥈 Aposentadoria: 298 casos (24%)
🥉 Auxílio Doença: 237 casos (19%)

Curiosidades da semana:
• Domingo às 23h: 5 casos (insônia coletiva?)
• 4ª-feira sem casos por telefone (extinção?)
• Pico às quintas 15h (padrão confirmado!)

Team, vocês são DEMAIS! 🙌✨
```

## DOs e DON'Ts

### DOs ✅
1. **Tom descontraído**: Use humor brasileiro e referências culturais
2. **Informações úteis**: Sempre inclua dados reais e insights válidos
3. **Visual atrativo**: Use emojis, formatação e cores apropriadas
4. **Timing inteligente**: Envie nos horários mais adequados para cada time
5. **Configurável**: Permita personalização por parceiro e contexto
6. **Respeitoso**: Mantenha o humor profissional e inclusivo
7. **Dados precisos**: Garanta que estatísticas estejam corretas

### DON'Ts ❌
1. **Humor ofensivo**: Evite piadas que possam constranger ou excluir
2. **Spam**: Não envie mensagens excessivas ou muito frequentes
3. **Dados sensíveis**: Nunca exponha informações pessoais dos requerentes
4. **Tone-deaf**: Não ignore contexto (ex: humor em momentos críticos)
5. **Genérico demais**: Evite mensagens sem personalização ou insights
6. **Complexo demais**: Não sobrecarregue com estatísticas excessivas
7. **Inconsistente**: Mantenha qualidade e frequência regulares

## Integração com Sistemas Existentes

### Memory System
- Usar padrão similar ao `LaasMessagesMemoryPiece`
- Integrar com `AgentMemory` para composição
- Cache inteligente para evitar consultas desnecessárias

### LLM Invoke Service
- Usar `invoke_llm` para geração de conteúdo
- Memory pieces automáticas via placeholders
- Consistência com outros agentes do sistema

### Slack Integration
- Usar `send_slack_message` existente
- Aproveitar schemas de `SlackAttachment` e `SlackField`
- Configuração de canais via partner configs

### LAAS Core API
- Consultar claims via `laas_client.get_claims_by_stage`
- Usar filtros temporais apropriados
- Respeitar rate limits da API

## Roadmap/Próximos Passos

### Fase 1 - MVP (Semana 1)
- [x] Documentação de requisitos
- [ ] Implementar `TriagemMemoryPiece`
- [ ] Criar agente básico de geração de humor
- [ ] Integração com Slack
- [ ] Testes com dados reais

### Fase 2 - Melhorias (Semana 2)
- [ ] Configuração por parceiro
- [ ] Múltiplos templates de mensagem
- [ ] Detecção de padrões avançados
- [ ] Dashboard de métricas

### Fase 3 - Inteligência (Semana 3)
- [ ] Comparação histórica
- [ ] Previsão de volume
- [ ] Alertas inteligentes
- [ ] Personalização por time

### Fase 4 - Integração (Semana 4)
- [ ] Agendamento automático
- [ ] Integração com @base.py
- [ ] API REST para consultas
- [ ] Monitoramento e alertas

## Considerações Técnicas

### Performance
- Cache de dados de triagem por janela temporal
- Consultas otimizadas com filtros apropriados
- Rate limiting para evitar sobrecarga na API

### Escalabilidade
- Suporte a múltiplos parceiros
- Configuração flexível de horários e formatos
- Processamento assíncrono quando necessário

### Monitoramento
- Logs estruturados para debug
- Métricas de performance e sucesso
- Alertas para falhas na geração ou envio

### Segurança
- Nunca expor dados pessoais dos requerentes
- Validação de permissões para canais Slack
- Logs auditáveis de todas as operações

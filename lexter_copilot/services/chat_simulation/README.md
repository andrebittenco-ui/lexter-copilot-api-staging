# Chat Simulation Service

Serviço para simulação automatizada de conversas entre usuários virtuais e agentes de IA, permitindo testes controlados e análise de qualidade das interações.

## Visão Geral

O Chat Simulation Service cria usuários simulados com personas específicas que interagem naturalmente com agentes IA, capturando métricas detalhadas para análise de performance e qualidade.

```mermaid
graph TD
    A[Configuração] --> B[Criação do Usuário Simulado]
    B --> C[Inicialização da Conversa]
    C --> D[Loop de Interação]
    D --> E[Usuário Envia Mensagem]
    E --> F[Agente Processa]
    F --> G[Captura de Métricas]
    G --> H{Continuar?}
    H -->|Sim| I[Gerar Próxima Mensagem]
    I --> E
    H -->|Não| J[Geração de Relatório]
    J --> K[Análise HTML/CSV]
```

## Templates Disponíveis

| Template | Descrição | Persona | Objetivo Principal | Turnos |
|----------|-----------|---------|-------------------|--------|
| `bpc_loas_basic` | Simulação BPC/LOAS básica | Idosa, 67 anos, dificuldades financeiras | Entender direitos e documentos BPC | 15 |
| `bpc_loas_ineligible_retiree_journey` | BPC/LOAS inelegível (aposentado) | Idoso aposentado, 68 anos, será rejeitado | Demonstrar rejeição por aposentadoria | 10 |
| `bpc_pcd_complete_journey` | BPC PCD completo elegível | Pessoa com deficiência, 28 anos, baixa renda | Completar todas as etapas até coleta de documentos | 30 |
| `airline_dispute_quick` | Disputa com companhia aérea | Executiva frustrada com cancelamento | Obter indenização rapidamente | 10 |
| `abandonment_test` | Teste de abandono | Usuário impaciente e direto | Resolver rápido ou desistir | 8 |
| `document_guidance` | Orientação documentos | Usuário organizado e meticuloso | Entender documentos necessários | 12 |
| `elderly_assistance` | Assistência idoso | Idosa com dificuldades tecnológicas | Obter ajuda com explicações simples | 20 |

## Uso via CLI

### Simulação com Template
```bash
# Usando claim existente
poetry run python -m lexter_copilot.services.chat_simulation run \
  --claim-id 68815eecccad8334e9757a70 \
  --template bpc_loas_basic

# Criação automática de claim
poetry run python -m lexter_copilot.services.chat_simulation run \
  --partner-id 6880f438d8d97e41514d84c9 \
  --partner-channel-id ofMlUkCH \
  --template airline_dispute_quick
```

### Simulação Customizada
```bash
poetry run python -m lexter_copilot.services.chat_simulation run \
  --partner-id 6880f438d8d97e41514d84c9 \
  --partner-channel-id ofMlUkCH \
  --background "Sou professor, 45 anos, dúvidas sobre aposentadoria" \
  --objective "Entender aposentadoria especial para educação" \
  --max-turns 12
```

### Comandos de Apoio
```bash
# Listar simulações anteriores
poetry run python -m lexter_copilot.services.chat_simulation list

# Ver detalhes de simulação específica
poetry run python -m lexter_copilot.services.chat_simulation view \
  --simulation-id abc123 --conversation

# Mostrar templates disponíveis
poetry run python -m lexter_copilot.services.chat_simulation templates
```

## Uso via Makefile

```bash
# Simulação básica com template
make simulate claim_id="68815eecccad8334e9757a70" template="bpc_loas_basic"

# Simulação customizada com criação automática
make simulate partner_id="6880f438d8d97e41514d84c9" partner_channel_id="ofMlUkCH" \
  background="Sou enfermeira, trabalho em UTI" \
  objective="Saber sobre aposentadoria especial" \
  max_turns=10

# Simulação rápida para abandono
make simulate partner_id="6880f438d8d97e41514d84c9" partner_channel_id="ofMlUkCH" \
  template="abandonment_test" speed=2.0
```

## Estrutura de Dados Principais

### SimulationConfig
```python
claim_id: Optional[str]           # ID do claim (ou None para criação automática)
partner_id: Optional[str]         # ID do partner (obrigatório junto com partner_channel_id se claim_id=None)
partner_channel_id: Optional[str] # ID do partner channel (obrigatório junto com partner_id se claim_id=None)
auto_create_claim: bool = True    # Criar claim automaticamente
user_agent: UserSimulatorAgent    # Configuração do usuário simulado
max_turns: int = 20              # Máximo de turnos na conversa
reset_claim: bool = True         # Resetar claim antes da simulação
save_results: bool = True        # Salvar resultados
```

### ConversationTurn
```python
turn_number: int                 # Número do turno
user_message: str               # Mensagem do usuário simulado
success: bool                   # Sucesso do processamento
duration_seconds: float         # Duração do turno
claim_stage_before/after: ClaimStage  # Rastreamento de mudanças de stage
claim: Claim                    # Snapshot do claim
claim_config: ClaimConfigDB     # Snapshot da configuração
```

## Análise e Relatórios

### Métricas Capturadas
- **Básicas**: Turnos executados, taxa de erro, duração média
- **Mensagens**: Contagem, tipos, comprimento médio
- **Ferramentas**: Tools usadas, knowledge blocks, support docs
- **Qualidade**: Repetição, relevância contextual, engajamento
- **Estado**: Mudanças de stage, agentes utilizados

### Outputs Gerados
- `simulation_result.json`: Resultado completo da simulação
- `turn_XXX.json`: Dados detalhados de cada turno
- `simulation_report.html`: Relatório visual interativo
- `simulation_analysis.csv`: Dados tabulares para análise

### Interpretação das Métricas de Qualidade
| Métrica | Range | Significado |
|---------|--------|-------------|
| **Repetition Score** | 0.0-1.0 | Menor = mais repetitivo, Maior = mais variado |
| **Context Relevance** | 0.0-1.0 | % de turnos com uso apropriado de ferramentas |
| **Message Quality** | 0.0-1.0 | Baseado em comprimento e sucesso das respostas |
| **Engagement** | 0.0-1.0 | % de turnos com interação bidirecional |

## Configurações Avançadas

```bash
# Simulação sem reset (manter estado do claim)
--no-reset

# Simulação sem salvar resultados
--no-save

# Controlar velocidade (delay entre mensagens)
--speed 2.0  # 2x mais rápido

# Temperatura do modelo de usuário simulado
--temperature 0.8  # Mais criativo

# Timeout customizado
--timeout-seconds 600
```

## Casos de Uso

1. **Testes de Regressão**: Validar comportamento de agentes após mudanças
2. **Análise de Performance**: Medir velocidade e qualidade das respostas
3. **Testes de Abandono**: Verificar robustez com usuários impacientes
4. **Validação de Personas**: Testar adaptação a diferentes tipos de usuário
5. **Benchmarking**: Comparar performance entre versões de agentes

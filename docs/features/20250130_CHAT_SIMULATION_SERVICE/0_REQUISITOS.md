# Simulador de Conversas (Chat Simulation Service)

## Objetivo
Criar um serviço para simular conversas automatizadas entre um agente AI (sistema) e um usuário simulado, permitindo testar e validar comportamentos de agentes de comunicação WhatsApp em cenários controlados.

## Contexto
Durante o desenvolvimento e teste de agentes de conversação, é necessário simular interações realistas para:
- Testar comportamentos de agentes em diferentes cenários
- Validar fluxos de conversação completos
- Debugar problemas em lógicas de agentes
- Criar datasets de conversas para análise

Atualmente, testes são feitos manualmente ou com scripts pontuais, tornando o processo lento e inconsistente.

## Esquema/Estrutura

### UserSimulatorAgent
```python
class UserSimulatorAgent(BaseModel):
    background: str  # Contexto/persona do usuário
    objective: str   # Objetivo da conversa
    model: str      # Modelo LLM para geração
    max_tokens: int
    temperature: float
```

### SimulationConfig
```python
class SimulationConfig(BaseModel):
    claim_id: str
    max_turns: int = 20
    user_agent: UserSimulatorAgent
    reset_claim: bool = True
    initial_user_message: Optional[str] = None
    simulation_speed: float = 1.0  # Delay entre mensagens
```

### ConversationTurn
```python
class ConversationTurn(BaseModel):
    turn_number: int
    user_message: str
    agent_response: ProcessSkillOutput
    timestamp: datetime
    success: bool
    error: Optional[str] = None
```

### SimulationResult
```python
class SimulationResult(BaseModel):
    simulation_id: str
    config: SimulationConfig
    turns: List[ConversationTurn]
    total_turns: int
    success: bool
    start_time: datetime
    end_time: datetime
    duration_seconds: float
    summary: str
```

## Requisitos Funcionais

1. **Resetar Claim**: Resetar claim no início da simulação para garantir estado limpo
2. **Simular Usuário**: Criar agente que simula comportamento de usuário real
3. **Loop de Conversação**: Executar ciclo alternado usuário → agente → usuário
4. **Controle de Fluxo**: Parar simulação por máximo de turnos, erro ou conclusão natural
5. **Logging Detalhado**: Registrar cada interação com timestamps e contexto
6. **Exportar Resultados**: Salvar conversas simuladas em formatos estruturados
7. **Configuração Flexível**: Permitir diferentes personas e objetivos de usuário
8. **Integração LAAS**: Usar APIs reais do LAAS Core para máximo realismo

## Casos de Uso

### Caso 1: Teste de Fluxo BPC/LOAS
```python
config = SimulationConfig(
    claim_id="68815eecccad8334e9757a70",
    user_agent=UserSimulatorAgent(
        background="Pessoa de 65 anos, aposentada, precisa de BPC/LOAS",
        objective="Obter informações e iniciar processo de BPC/LOAS",
        model="gpt-4o",
        temperature=0.7
    ),
    max_turns=15,
    initial_user_message="Olá, preciso de ajuda com BPC"
)
```

### Caso 2: Teste de Abandono de Conversa
```python
config = SimulationConfig(
    claim_id="68815eecccad8334e9757a71",
    user_agent=UserSimulatorAgent(
        background="Pessoa impaciente que abandona conversas facilmente",
        objective="Testar como agente lida com abandono",
        model="gpt-4o",
        temperature=0.9
    ),
    max_turns=8
)
```

### Caso 3: Validação de Documentos
```python
config = SimulationConfig(
    claim_id="68815eecccad8334e9757a72",
    user_agent=UserSimulatorAgent(
        background="Cliente que possui documentos mas tem dúvidas sobre quais enviar",
        objective="Entender requisitos de documentação",
        model="gpt-4o",
        temperature=0.6
    ),
    max_turns=20
)
```

## DOs e DON'Ts

### DOs ✅
1. **Use claims resetados**: Sempre resetar claim antes da simulação
2. **Implemente timeouts**: Evitar loops infinitos com timeouts adequados
3. **Log tudo**: Registrar cada interação para análise posterior
4. **Use APIs reais**: Integrar com LAAS Core APIs para realismo
5. **Variação de personas**: Criar diferentes perfis de usuário
6. **Salve resultados**: Exportar conversas em formatos analisáveis
7. **Trate erros**: Capturar e reportar falhas graciosamente

### DON'Ts ❌
1. **Não ignore rate limits**: Respeitar limites de API
2. **Não hardcode valores**: Tornar configurações flexíveis
3. **Não simule em produção**: Usar apenas em ambiente staging
4. **Não negligencie cleanup**: Limpar recursos após simulação
5. **Não ignore contexto**: Manter consistência de persona do usuário
6. **Não force cenários irreais**: Manter simulações plausíveis

## Roadmap/Próximos Passos

### Fase 1: MVP ✅
- [x] Estrutura básica do serviço
- [x] UserSimulatorAgent simples
- [x] Loop de conversação básico
- [x] Integração com LAAS Core APIs
- [x] Logging e exportação

### Fase 2: Melhorias
- [ ] Interface CLI para execução
- [ ] Templates de personas pré-definidas
- [ ] Métricas de qualidade de conversação
- [ ] Suporte a mensagens multimídia

### Fase 3: Avançado
- [ ] Simulações paralelas múltiplas
- [ ] Dashboard web para visualização
- [ ] Integração com pipeline de testes
- [ ] Análise automática de qualidade

Esta implementação permitirá testes sistemáticos e validação de agentes de conversação em cenários controlados e reproduzíveis.

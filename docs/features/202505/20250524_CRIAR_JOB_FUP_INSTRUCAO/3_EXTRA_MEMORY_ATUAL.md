# Extra Memory: Sistema de Enriquecimento Contextual para Agentes

## Objetivo
O Extra Memory é um sistema de enriquecimento contextual que analisa conversas em tempo real para detectar situações específicas e gerar contexto adicional relevante, melhorando a qualidade das respostas dos agentes de atendimento.

## Visão Geral

O sistema monitora padrões na conversa e, quando detecta gatilhos específicos (como questionamentos sobre credibilidade do escritório), gera automaticamente mensagens contextuais que são inseridas no prompt do agente, permitindo respostas mais informadas e adequadas.

### Características Principais
- **Detecção Inteligente**: Identifica situações que requerem contexto adicional
- **Inserção Automática**: Adiciona contexto sem intervenção manual
- **Específico por Agente**: Cada agente pode ter configurações diferentes
- **Não Invasivo**: Funciona transparentemente para o usuário final

## Funcionamento Atual

### 1. Configuração por Agente
```python
class SubAgent(BaseModel):
    # ... outros campos ...
    dynamic_memory_reliability: bool = True  # Habilita o Extra Memory
```

### 2. Detecção de Gatilhos
O sistema analisa as últimas mensagens do usuário em busca de:
- Questionamentos sobre credibilidade do escritório
- Dúvidas sobre legitimidade dos serviços
- Solicitações de comprovação de competência
- Sinais de desconfiança

### 3. Análise e Aprovação
Quando detecta um gatilho:
1. Extrai as mensagens recentes do usuário e assistente
2. Executa o agente `should_add_extra_memory` para verificar se é necessário
3. Se aprovado, executa agente específico para gerar o contexto

### 4. Inserção no Contexto
```python
def _generate_extra_message(self) -> Optional[dict]:
    # Analisa últimas mensagens
    # Verifica necessidade via LLM
    # Gera contexto específico
    # Retorna mensagem com role "developer"
    return {"role": "developer", "content": context_message}
```

### 5. Aplicação
O contexto gerado é inserido no prompt do agente atual, enriquecendo sua resposta com informações relevantes sobre credibilidade e confiabilidade.

## Casos de Uso Atuais

### Credibilidade e Confiança
- **Gatilho**: Cliente questiona se o escritório é real/confiável
- **Contexto Gerado**: Informações sobre registro na OAB, anos de experiência, casos de sucesso
- **Resultado**: Resposta mais convincente e tranquilizadora

### Legitimidade de Serviços
- **Gatilho**: Dúvidas sobre legalidade do processo
- **Contexto Gerado**: Explicações sobre regulamentação, transparência processual
- **Resultado**: Maior confiança no serviço oferecido

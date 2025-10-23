# Serviço de Classificação de Benefício

## Visão Geral
O serviço de classificação de benefício foi implementado para automatizar a identificação do tipo de benefício jurídico mais adequado baseado na mensagem do usuário, conforme especificado nos requisitos do Concierge Universal Agent.

## Arquitetura

### Componentes Principais

1. **`BenefitClassificationResult`** (Schema)
   - Resultado estruturado da classificação
   - Inclui: `benefit_id`, `confidence`, `reasoning`

2. **`submit_benefit_classification`** (Tool)
   - Tool única e obrigatória do agent
   - Submete o resultado da classificação

3. **`benefit_classifier`** (Agent)
   - Agent especialista em direito
   - Analisa mensagens e identifica benefícios
   - Usa tool obrigatória para retornar resultado estruturado

4. **`classify_benefit`** (Função Principal)
   - Interface principal do serviço
   - Carrega benefícios disponíveis
   - Invoca LLM e processa resposta

## Benefícios Disponíveis

O sistema carrega automaticamente **28 tipos de benefícios** das seguintes categorias:

- **Previdenciário**: 12 benefícios (BPC, aposentadorias, auxílios, etc.)
- **Trabalhista**: 5 benefícios (acidentes, rescisões, FGTS, etc.)
- **Bancário**: Fraudes e golpes bancários
- **Consumidor**: Direitos do consumidor
- **Imobiliário**: Usucapião e questões imobiliárias
- **Família**: Questões familiares
- **Trânsito**: Infrações e multas
- **Sucessões**: Inventários e heranças
- **Tributário**: Questões fiscais

## Como Usar

### Importação
```python
from lexter_copilot.services.benefits.service import classify_benefit
```

### Uso Básico
```python
# Classificar uma mensagem simples
result = classify_benefit("Estou com depressão e não consigo trabalhar")

print(f"Benefício: {result.benefit_id}")
print(f"Confiança: {result.confidence}")
print(f"Justificativa: {result.reasoning}")
```

### Com Histórico de Mensagens
```python
# Incluir contexto para melhor classificação
messages = [
    {"role": "user", "content": "Oi, tenho um problema"},
    {"role": "assistant", "content": "Como posso ajudar?"},
    {"role": "user", "content": "Meu chefe está me assediando no trabalho"}
]

result = classify_benefit(
    user_message="Meu chefe está me assediando no trabalho",
    messages=messages
)
```

## Exemplos de Classificação

### Casos Previdenciários
```python
# Auxílio-doença
"Estou com depressão e não consigo trabalhar, preciso me afastar"
# → benefit_id: "auxilio_doenca", confidence: 0.85

# BPC para idoso
"Tenho 66 anos e quero me aposentar mas não tenho contribuições"
# → benefit_id: "bpc_idoso", confidence: 0.80
```

### Casos Trabalhistas
```python
# Assédio moral
"Meu chefe está me assediando no trabalho há meses"
# → benefit_id: "assedio_moral_trabalho", confidence: 0.90

# Acidente de trabalho
"Me machuquei na empresa e eles não querem me ajudar"
# → benefit_id: "acidente_trabalho", confidence: 0.75
```

### Casos Civis
```python
# Vícios ocultos
"Comprei um apartamento mas tem vícios ocultos"
# → benefit_id: "vicios_ocultos_imovel", confidence: 0.80

# Golpe bancário
"Alguém fez um Pix da minha conta sem autorização"
# → benefit_id: "fraude_bancaria", confidence: 0.85
```

## Níveis de Confiança

| Faixa | Descrição | Ação Recomendada |
|-------|-----------|------------------|
| 0.7+ | Alta confiança | Entrar na trilha específica |
| 0.4-0.69 | Confiança moderada | Fazer perguntas de esclarecimento |
| 0.0-0.39 | Baixa confiança | Manter classificação genérica |

## Integração com Concierge Agent

### Detecção de Conflito
```python
def detect_track_conflict(current_benefit, new_classification):
    if new_classification.confidence > 0.70:
        if new_classification.benefit_id != current_benefit:
            return "MAJOR_CONFLICT"
    return "NO_CONFLICT"
```

### Migração de Trilha
```python
def should_migrate_track(current_confidence, new_confidence):
    return new_confidence > current_confidence + 0.15
```

## Implementação Técnica

### Estrutura de Arquivos
```
lexter_copilot/services/benefits/
├── schemas.py              # BenefitClassificationResult
├── service.py              # classify_benefit function
├── crud.py                 # load_all_benefits
└── assets/benefits/        # YAML files com benefícios
    ├── previdenciario.yml
    ├── trabalhista.yml
    ├── bancario.yml
    └── ...
```

### Fluxo de Execução
1. `classify_benefit()` carrega todos os benefícios via `crud.load_all_benefits()`
2. Prepara lista simplificada (id, name, description) em JSON
3. Invoca agent com `invoke_llm()` usando template de prompt
4. Agent analisa mensagem e retorna classificação via tool obrigatória
5. Resultado é validado e retornado como `BenefitClassificationResult`

## Considerações Importantes

### Performance
- Benefícios são carregados a cada chamada (pode ser otimizado com cache)
- LLM processa ~28 benefícios por classificação
- Tempo médio: ~2-3 segundos por classificação

### Precisão
- Agent especialista em direito com temperatura baixa (0.1)
- Prompt inclui contexto sobre áreas do direito
- Justificativa obrigatória para auditoria

### Extensibilidade
- Novos benefícios: adicionar arquivo YAML na pasta `assets/benefits/`
- Novas categorias: atualizar enum `BenefitCategory`
- Personalização: modificar prompt do agent conforme necessário

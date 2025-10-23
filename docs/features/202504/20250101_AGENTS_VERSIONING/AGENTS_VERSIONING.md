# Versionamento de Agentes

## Objetivo

Permitir um fluxo de deploy contínuo, mesmo para agentes que ainda estão em fase de testes, com suporte a feature flags específicas para cada agente.

## Estrutura de Pastas

```
lexter_copilot/
├── agents/
│   └── {$SUBJECT}/
│       └── {$AGENT_NAME}/
│           ├── __init__.py
│           └── v1/
│               └── agent.py
└── agents_v2/
    └── {$SUBJECT}/
        └── {$AGENT_NAME}/
            ├── __init__.py
            └── v1/
                └── agent.py
```

## Como:

- **Versionamento dos Agentes**:
  - Cada agente tem múltiplas versões que podem ser carregadas dinamicamente
  - Os agentes podem estar em dois locais:
    - lexter_copilot/agents/ (formato antigo)
    - lexter_copilot/agents_v2/ (novo formato)
  - O carregamento tenta primeiro agents_v2/ e, se não encontrar, busca em agents/

## Roteamento e Carregamento

- **Roteamento de Ações**:
  - O router.py identifica o subject folder (pieces, advisory, litigation) via SERVER_AGENT_SUBJECT_MAP
  - Para ações do tipo "pieces", o one_piece_router.py:
    - Identifica o tipo de peça (inicial, resposta, recurso)
    - Verifica feature flags específicas para determinar o roteamento
    - Roteia para o agente apropriado baseado nas feature flags ou no tipo/área da peça

- **Carregamento de Agentes**:
  - Função load_agent_by_client_version(subject_folder, agent_name, client_version):
    1. Busca configuração do agente em cfg.agents
    2. Se não encontrar, usa a última versão disponível como stable
    3. Se a versão solicitada não existir, usa a versão stable
    4. Carrega dinamicamente o módulo do agente via importlib

- **Feature Flags e Controle de Versão**:
  - Feature flags são carregadas na inicialização da chamada via PostChatMessageBody
    - Flags são obtidas do LaunchDarkly para o user_id específico
    - São armazenadas em input_.feature_flags como uma lista
  - O roteamento específico de cada feature flag é feito nos routers
  - Exemplos de roteamento:
    - Para peças iniciais (INITIAL_PLEADING):
      - Roteia para agnostic_complaint com a versão especificada pelo cliente
    - Para respostas (RESPONSE):
      - Se REPLY_V7 está em feature_flags:
        - Roteia para agnostic_reply com a versão da flag
        - Envia alerta de uso da feature flag
      - Caso contrário:
        - Roteia para agnostic_reply com versão especificada pelo cliente
    - Para recursos (REVIEW_MOTION):
      - Se decisão terminativa (TERMINATIVE_DECISIONS): roteia para final_agnostic_appeal
      - Se decisão interlocutória (INTERLOCUTORY_DECISIONS): roteia para interlocutory_agnostic_appeal

- **Configuração**:
  - Definida em cfg.agents para cada agente
  - Exemplo:
    ```yaml
    agents:
      agnostic_complaint:
        stable: v12
        agnosticComplaintV13Enabled: v13
    ```

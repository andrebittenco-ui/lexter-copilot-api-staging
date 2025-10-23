# Agente Default para processamento de Mensagens de Comando do time de Legal Ops

## Objetivo:
- Integrar o create_message para iniciar a chamada do step function com o subagent certo
- Adicionar o subagent, primeiro uma versao dummy que apenas responde de um jeito simples.
- Fazer esse subagent criar uma mensagem de resposta.

## Fluxo de Processamento

1. **Recebimento de Mensagem**
   - Quando recebemos uma mensagem do assistente através da API (`lexter_copilot/services/assistant/api.py` > `create_message`), a mensagem é enfileirada em uma nova skill
   - Este processo segue o padrão já implementado em `lexter_copilot/api/chat.py` > `start_process_skill`, utilizando o mesmo mecanismo de enfileiramento

2. **Execução do Step Function**
   - A mensagem enfileirada aciona uma Step Function AWS que coordena a execução do processamento
   - A Step Function inicializa o agente apropriado dentro do módulo `whatsapp_internal`
   - Especificamente, um `SubAgent` dedicado para este fluxo de processamento é instanciado

3. **Processamento pelo SubAgent**
   - O SubAgent tem acesso à thread completa do assistente e suas mensagens
   - Ele pode ler, analisar e processar o conteúdo das mensagens para entender o contexto e a solicitação
   - A classe `SubAgent` é definida em `lexter_copilot/agents/communication/whatsapp_internal/v4/agents.py` com configurações para:
     - Modelo LLM a ser utilizado (por padrão "gpt-4o")
     - Instruções específicas para processamento
     - Ferramentas disponíveis para execução de ações

4. **Ações do SubAgent**
   - Após o processamento, o SubAgent pode executar diversas ações, incluindo:
     - Enviar uma mensagem de resposta através da API do assistente (não confundir com mensagens WhatsApp)
     - Notificar o canal do Slack correspondente sobre o resultado do processamento
     - Acionar outras ferramentas conforme necessário usando as funções definidas em `tools.py`

## Componentes-chave

### Arquivos Relacionados
- **`lexter_copilot/services/assistant/api.py`**: Define os endpoints da API do assistente, incluindo o método `create_message` que inicia o fluxo
- **`lexter_copilot/api/chat.py`**: Contém a lógica para enfileirar skills e iniciar a Step Function através do método `start_process_skill`
- **`lexter_copilot/agents/communication/whatsapp_internal/v4/agents.py`**: Define a classe `SubAgent` e suas configurações específicas para este processamento
- **`lexter_copilot/agents/communication/whatsapp_internal/v4/tools.py`**: Implementa as ferramentas que o SubAgent pode utilizar para executar ações
- **`lexter_copilot/agents/communication/whatsapp_internal/v4/__init__.py`**: Arquivo de inicialização do módulo que expõe os componentes principais

### Diagrama de Fluxo
```mermaid
graph LR
    A[Mensagem API] --> B[Enfileiramento da Skill]
    B --> C[Step Function]
    C --> D[SubAgent]
    D --> E[Processamento]
    E --> F[Ações]
    F -->|Resposta| G[API Assistente]
    F -->|Notificação| H[Slack]
```

# Criação do Agente de Dossie

## Contexto:
- Skill que pode ser utilizada pelo `lexter_copilot/agents/communication/whatsapp_internal/v4/assistant/__init__.py`

## Fluxo:
1. Usuário acessa um Chat (ex.: `https://assistente-staging.lexter.ai/app/internal-whatsapp-assistant/chats?phoneNumber=5511950206297`)
2. Usuário clica em `Assistente`
3. Usuário inicia nova sessão
4. Usuário clica no template de `/template dossie` e Enviar (com phoneNumber no metadata por default)
5. Irá iniciar um POST no `lexter_copilot/services/assistant/api.py`
6. Vai passar pelo router e cair no `lexter_copilot/agents/communication/whatsapp_internal/v4/assistant/__init__.py`
7. Nesse caso inicial, como prova de conceito, ha hardcodado uma logica de que se ha "dossie" na mensagem, ele cairia na tool de "dossie"
    - A tool de dossie deve:
        - Usar a skill de dossie para gerar o dossie (string)
        - Fazer o upload do dossie como um arquivo no documents pipeline
        - Atualizar a mensagem de comando com o resultado
        - Enviar uma notificacao no Slack com a url assinada desse documento
    - Ao abrir no front, e fazer um GET dessa ultima mensagem, esse documento deve ser assinado tambem


## Plano

- Adicionar memoria de Thread Messages
- Fazer com que os `FileReference` dos Message Results sejam documentos no documents pipeline
- Criar um subagent inicial para o `assistent`
    - Com tool de transfer to dossie
    - este subagent sempre possui um ThreadMessage e inicia atualizando o stauts para processando, e depois para finalizado
- Criar um subagent para gerar o dossie
    - Com tool gerar dossie
        - A tool deve retornar as actions:
            - Enviar notificação no Slack com a URL assinada do documento
            - Atualizar a mensagem de comando com o resultado (incluindo o link do documento)
            - Fazer upload do dossie como um arquivo HTML no S3
            - Gerar URL assinada para acesso ao documento
            - Gerar o resultado
    - Atualizar a thread message com o resultado

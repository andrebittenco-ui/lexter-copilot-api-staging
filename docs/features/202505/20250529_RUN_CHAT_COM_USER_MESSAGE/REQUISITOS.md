# Ajustar o run_chat para enviar mensagens no serviço de whatsapp de fato

## Objetivo
Fazer com que o run_chat poste as mensagens dos usuarios. Atualmente esta errado, postando as mensagens de usuario e da assistente na mesma rota.
A rota atual deveria ser usada apenas para gerar mensagens do assistente.
Foi criada uma rota nova para os usuarios em DUMP_DO_PR_FEITO

## Arquivos relacionados

- 'docs/20250529_RUN_CHAT_COM_USER_MESSAGE/DUMP_DO_PR_FEITO.md'

    lexter_copilot/agents/communication/whatsapp_internal/v4/run_chat (AJUSTAR )
    ├── __init__.py
    ├── __main__.py
    ├── api.py (VER E TALVEZ EDITAR ESTE ARQUIVO)
    ├── chat_session.py (VER E TALVEZ EDITAR ESTE ARQUIVO)
    ├── cli.py
    ├── display.py
    ├── styling.py
    └── utils.py

    lexter_copilot/external_services/bsp_server
    ├── __init__.py
    ├── api_client.py (ADICIONAR ROTA NESTE ARQUIVO)
    └── schemas
        ├── __init__.py
        ├── chat.py
        └── message.py (ADICIONAR SCHEMA DA ROTA NESTE ARQUIVO)

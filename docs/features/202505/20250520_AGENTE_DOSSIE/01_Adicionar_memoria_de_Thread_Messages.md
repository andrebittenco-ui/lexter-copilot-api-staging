# Adicionar memoria de Thread Messages

Objetivo:
No contexto do `docs/features/20250520_AGENTE_DOSSIE/00_PLANO.md`, vamos criar a memória de TheradMessage que permite o usuario carregar as mensagens de uma thread

Vide CRUD em

lexter_copilot/services/assistant
├── __init__.py
├── actions
│   ├── __init__.py
│   └── send_slack_notification.py
├── api.py
├── crud.py (LER ESTE ARQUIVO)
├── keys.py
└── schemas.py (LER ESTE ARQUIVO)

lexter_copilot/agents/communication/whatsapp_internal/v4/
├── README.md
├── __init__.py
├── agents.py
├── assistant
│   ├── __init__.py (USAR A MEMORIA AQUI)
│   └── dossie_generator.py
├── docs
│   └── 20250512_FEEDBACKS_AGENTE_DOCUMENTOS.md
├── memory
│   ├── MEMORY.md (LER ESTE ARQUIVO - CRIAR UMA MEMORIA NESSA PASTA)
│   ├── __init__.py
│   ├── applicant_cfg.py
│   ├── applicant_info.py
│   ├── base.py
│   ├── chat.py
│   ├── chat_history.py (LER ESTE ARQUIVO PARA REFERENCIA)
│   ├── current_date.py
│   └── (Step Operations substitui execution_history.py)
├── run_chat.py
├── script_subarea.py
└── tools.py

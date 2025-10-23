# Melhorar Extra Memory

## Objetivo:
Apenas criar ou atualizar o o arquivo `docs/features/20250524_CRIAR_JOB_FUP_INSTRUCAO/4_EXTRA_MEMORY_MELHORIAS.md` para:
1. Melhorar o Extra Memory com `Knowledge Blocks`
2. Possivelmente trazer para ops `Knowledge Blocks` o que atualmente esta em Extra memory, para ter solucao padronizada.

## Arquivos relacionados, para leitura
- `lexter_copilot/agents/communication/whatsapp_internal/v4/agents.py`
- `lexter_copilot/agents/communication/whatsapp_internal/v4/__init__.py`
- `docs/features/20250524_CRIAR_JOB_FUP_INSTRUCAO/3_EXTRA_MEMORY_ATUAL.md`
- `docs/features/20250528_KNOWLEDGE_BLOCKS/REQUISITOS.md`

    lexter_copilot/services/knowledge_blocks
    ├── __init__.py
    ├── assets
    │   ├── engajamento.yml
    │   ├── faq.yml
    │   ├── procedimentos.yml
    │   └── tecnicas.yml
    ├── crud.py
    └── schemas.py

## Instrucoes:
- Deve ser uma solucao padronizada para os demais agentes (`SubAgent`)
- Nao deve ser simples, clara e objetiva
- Nao deve quebrar o funcionamento atual da `extra_memory`

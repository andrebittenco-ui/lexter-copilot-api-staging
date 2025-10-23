# Fazer Job Stack funcionar

Objetivo:
- Fazer Job Stack deployar com os lambdas e abandono e social security

Arquivos relacionados
- Docs completa: `docs/features/20250523_JOBS/0_REQUISITOS.md`
- `Makefile`
- `app.py`
- `tests/infrastructure/test_cdk_nag.py`
- `tests/infrastructure/test_cdk.py`
- `cdk/handlers_cfg.py`
- `cdk/create_stacks_matrix.py`
- `cdk/stacks/abandoned_chats_stack.py`
- `cdk/stacks/jobs_stack.py`
- `cdk/stacks/shared.py`
- `cdk/stacks/social_security_chats_stack.py`

Do not change the structure below

lexter_copilot/jobs/
├── __init__.py
├── abandon_classification
│   ├── Dockerfile
│   ├── __init__.py
│   └── lambda_handler.py
└── social_security_classification
    ├── Dockerfile
    ├── __init__.py
    └── lambda_handler.py

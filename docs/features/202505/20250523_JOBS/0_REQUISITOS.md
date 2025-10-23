# Stack

## Arquitetura de Jobs Automáticos

Os jobs são projetados para executar em um cronograma para realizar tarefas automatizadas sem iniciação direta do usuário.

### Implementação Atual

Atualmente, há dois jobs implementados diretamente como lambdas individuais:

```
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
```

Cada job tem sua própria stack CDK dedicada:
- `abandoned_chats_stack.py` para o job de classificação de abandono
- `social_security_chats_stack.py` para o job de classificação de seguridade social

### Plano de Migração Simplificado

A estratégia de migração adotada será mais simples e focada apenas na centralização do deploy:

1. **Manter a estrutura atual dos jobs individuais** - Cada job continuará com sua implementação atual, mantendo seus próprios arquivos e diretórios como estão.

2. **Centralizar o deploy na jobs_stack.py** - Em vez de ter stacks CDK individuais para cada job, todos os jobs serão deployados a partir de uma única stack centralizada.

```
./cdk/stacks
└── jobs_stack.py  # Stack central para deploy de todos os jobs

./lexter_copilot/jobs/
├── abandon_classification/
│   ├── Dockerfile
│   ├── __init__.py
│   └── lambda_handler.py
└── social_security_classification/
    ├── Dockerfile
    ├── __init__.py
    └── lambda_handler.py
```

### Passos para Migração

1. **Ajustar a jobs_stack.py**:
   - Implementar a criação de lambdas para cada job existente dentro da stack central
   - Manter as mesmas permissões e configurações existentes nas stacks individuais
   - Configurar os mesmos cronogramas e gatilhos para execução automática

2. **Remover as stacks individuais**:
   - Após a jobs_stack.py estar implementada e testada, as stacks individuais serão descontinuadas
   - `abandoned_chats_stack.py` e `social_security_chats_stack.py` serão removidas do projeto

Esta abordagem simplificada permite centralizar o gerenciamento dos jobs sem grandes mudanças na estrutura de código existente.

## Status de Implementação

A implementação da stack centralizada para jobs automáticos está em desenvolvimento inicial. A migração dos jobs existentes para esta stack iniciará na próxima sprint.

## Plano de Implementação

### Fase 1: Implementar Jobs Stack Central
1. **Criar funcionalidade básica da jobs_stack.py**
   - Implementar estrutura para deploy centralizado de jobs
   - Configurar lambdas para cada job existente
   - Manter compatibilidade com configurações atuais
   - Documentar em `docs/features/20250523_JOBS/1_FAZER_JOB_STACK_FUNCIONAR.md`

### Fase 2: Deprecar Stacks Individuais
2. **Migrar jobs existentes para stack central**
   - Testar funcionamento da nova stack
   - Remover `abandoned_chats_stack.py`
   - Remover `social_security_chats_stack.py`
   - Atualizar referências no código
   - Documentar em `docs/features/20250523_JOBS/2_MIGRAR_JOBS_EXISTENTES.md`

# Claim Execution Queue - Controle de Execuções Paralelas

## Escopo
- Controla execuções paralelas de mensagens para um mesmo claim
- Permite enfileiramento e priorização de execuções
- Suporte a consolidação de múltiplas execuções
- Job periódico para avaliação e limpeza de execuções

## Estratégia de IDs
- `claim_id`: ID do claim associado à execução
- `execution_id`: UUID único para cada execução enfileirada

## Esquema

| Entidade | PK | SK | GSI1 PK | GSI1 SK |
|--------|----|----|---------|---------|
| ClaimExecution | "CLAIM#{claim_id}" | "EXECUTION#{execution_id}" | "STATUS#{status}" | "#{timestamp}" |

## Entidades

### ClaimExecutionBase
Registro base para uma execução enfileirada:
- `claim_id`: ID do claim
- `execution_id`: ID único da execução
- `status`: Status atual (ACCEPTED, PROCESSING)
- `timestamp`: Momento da criação/última atualização
- `input`: Input da execução (ProcessSkillInput)
- `error`: Mensagem de erro opcional

## Padrões de Acesso Otimizados

1. **Buscar execuções de um claim:**
   ```
   PK="CLAIM#{claim_id}"
   ```

2. **Buscar execução específica:**
   ```
   PK="CLAIM#{claim_id}" AND SK="EXECUTION#{execution_id}"
   ```

3. **Buscar execuções por status:**
   ```
   GSI1_PK="STATUS#{status}" ORDER BY GSI1_SK
   ```

## Plano de implementacao

- Criar keys, schemas, crud e api

```
    lexter_copilot/services/claim_execution
    ├── __init__.py
    ├── api.py
    ├── crud.py
    ├── keys.py
    └── schemas.py
```

- Atualizar logica ao receber uma execucao
    - Em `lexter_copilot/api/chat.py`, `start_process_skill`
        - Pegar execucoes atuais
        - Criar nova queue com status `ACCEPTED`
        - Se ja existir execucao atual, retornar
        - Caso contrario, processar passando a claim_execution_id no payload

- Atualizar logica no agente
    - No inicio da chamada, marcar como `PROCESSING`
    - No final da chamada, deletar

- Criar o job codigo (COMMITADO VERSAO DUMMY)

```
    lexter_copilot/jobs/claim_execution
    ├── Dockerfile.claim-execution
    ├── __init__.py
    └── lambda_handler.py
```

    - Logica de dar um GET nos claim configs com status ACCEPTED
    - Para cada claim_id que esteja nessa lista, processar
        - Pegar execucoes da claim
        - Verificar se tem alguma em andamento
            - Se sim, nao fazer nada
            - Se nao, dai podemos enfilerar.
                - Se tiver mais de uma execucao como ACCEPTED para um mesmo claim, deleta todas, soh mantem a ultima
                    - Da um process_start_skill para essa ultima


- Adicionar job infra (DONE)
    - Atualizar config:
        - `lexter_copilot/config_files/production.yml`
        - `lexter_copilot/config_files/staging.yml`
        - `lexter_copilot/core/config.py`

# Criar CRUD

## Objetivo
- Criar as operações CRUD para as entidades do ClaimConfig

## Instrucoes
- Leia os arquivos relacionados
- Use a tabela `assistant_table`
- Escreva o arquivo CRUD
    - Mantenha a organizacao do arquivo, na ordem logica
    - Por entidade (macro para micro)
    - Para cada entidade, na ordem GETs > POSTs > PUTs > DELETEs
    - Siga o arquivo de referencia como exemplo
- Ajuste os schemas para paginacao, caso necessario
- Use apenas oneliner docstrings

## Padrões para funções
- Para funções GET MANY:
  - Implementar paginação usando DynamoDBResponse
  - Ordenar em ordem decrescente por padrão (ScanIndexForward=False na query)
  - Permitir filtragem de campos específicos
  - Considerar que Response.Items não pode ser validado como modelo quando filtramos campos

## Arquivos relacionados:
- Contexto em `docs/features/20250529_CLAIMS_CONFIG/0_REQUISITOS.md`
- Criar o arquivo `lexter_copilot/services/claim_configs/crud.py`
- Arquivos ja criados:
    - `lexter_copilot/services/claim_configs/keys.py`
    - `lexter_copilot/services/claim_configs/schemas.py`
- Arquivo de referencia: `lexter_copilot/crud/applicant_config.py`
    - Vide que ao final, depois do if name == main, tem um exemplo para rodar tudo e ver cada operacao funcionando em uma sessao iterativa.
- Arquivos base da tabela:
    - `lexter_copilot/crud/base.py`
    - `lexter_copilot/constants.py`
    - `lexter_copilot/core/database.py`
    - `lexter_copilot/core/config.py`
    - `lexter_copilot/schemas/base.py` (para `DynamoDBResponse` paginacao)

# Criar API

## Objetivo
Criar o arquivo `lexter_copilot/services/claim_configs/api.py` baseado no `lexter_copilot/api/applicant_config.py`, adaptando para o contexto de Claims.

## Implementação

Criar arquivo `lexter_copilot/services/claim_configs/api.py` seguindo exatamente a estrutura do arquivo de referência `lexter_copilot/api/applicant_config.py`.

### Adaptações necessárias

- Trocar `ApplicantConfig` por `ClaimConfig`
- Trocar `company_id` por `partner_id`
- Trocar `phone_number` por `claim_id`
- Usar imports do módulo `claim_configs` ao invés de `applicant_config`
- Manter mesma estrutura de autenticação e validação
- Manter mesma lógica de tratamento de erros
- Usar `get_assistant_table()` ao invés de `get_table()`

## Arquivos relacionados:
- Contexto em `docs/features/20250529_CLAIMS_CONFIG/0_REQUISITOS.md`
- Arquivo de referência: `lexter_copilot/api/applicant_config.py`
- Arquivos já criados:
    - `lexter_copilot/services/claim_configs/keys.py`
    - `lexter_copilot/services/claim_configs/schemas.py`
    - `lexter_copilot/services/claim_configs/crud.py`
    - `lexter_copilot/services/claim_configs/logic.py`

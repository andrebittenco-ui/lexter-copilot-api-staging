# Criar schemas

## Objetivo
Criar os schemas para as entidades do ClaimConfig

## Instrucoes
- O id e data de criacao de cada entidade pode ser sempre opcional com `default_factory`
- Crie apenas os schemas principais. Schemas especificos das rotas, por exemplo, um PostBodyIn ou algo do tipo, nao precisa ser criado agora.
- Baseie-se na estrutura do ApplicantConfig, adaptando para ClaimConfig
- Use `partner_id` ao invés de `company_id`
- Use `claim_id` ao invés de `phone_number`

## Arquivos relacionados:
- Contexto em `docs/features/20250529_CLAIMS_CONFIG/0_REQUISITOS.md`
- Criar o arquivo `lexter_copilot/services/claim_configs/schemas.py`
- Arquivos ja criados:
    - `lexter_copilot/services/claim_configs/keys.py`
- Arquivo de referencia: `lexter_copilot/schemas/applicant_config.py`

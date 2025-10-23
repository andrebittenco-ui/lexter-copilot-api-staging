# Criar Logic

## Objetivo
Criar o arquivo `lexter_copilot/services/claim_configs/logic.py` baseado no `lexter_copilot/logic/applicant_config.py`, adaptando para o contexto de Claims.

## Implementação

Criar arquivo `lexter_copilot/services/claim_configs/logic.py` com as seguintes funções adaptadas:
de voz e áudio baseadas no partner_id

### Adaptações necessárias

- Trocar `ApplicantConfigDB` por `ClaimConfigDB`
- Trocar `company_id` por `partner_id`
- Trocar `phone_number` por `claim_id`
- Usar imports do módulo `claim_configs` ao invés de `applicant_config`
- Manter mesma estrutura de processamento de documentos
- Manter mesma lógica de deep copy e tratamento de erros
- Manter o guideline

Para poder dar conta dos Casos em Instrução
- Listar Casos
- Gerar relatorio
- Verificar Casos críticos
- Taguear Caso
- Criar tarefa no Caso
- Ajustar Status Dinamico do Caso

```mermaid
graph TD
    A[Legal Ops Default Agent] --> |transfer_to_batch_agent| B[Batch Processing Agent]
    A --> |transfer_to_dossier_agent| C[Dossier Generation Agent]

    B --> |list_claims_by_stage| D[List Claims]
    B --> |check_claims_last_message_from_applicant| E[Check Last Messages]

    C --> |generate_dossier| F[Generate Dossier]
    C --> |validate_dossier| G[Validate Dossier]

```

# Adaptação WhatsApp Internal Para Plataforma Nova

## Contexto:
- Estamos para lançar a plataforma nova, e o serviço de processamento de chat deve ser compatível com a plataforma atual e a nova
- O agente faz leitura e escrita com os serviços do `lexter-whatsapp-server-bsp` e o `lexter-copilot-server`
- A plataforma nova será implementada primeiro nos fluxos manuais, e somente depois será automatizada com IA (este projeto)

## Plano de Implementação:
- Criar uma versão nova (v5) faltando 1 semana para a automatização
- Manter a v4 em code freeze durante esse período para reduzir trabalho duplicado
- Mapear mudanças necessárias e antecipar trabalhos preparatórios enquanto os fluxos manuais são implementados

## Mudanças
- Adicionar external_services `laas_core`
- `ApplicantConfig` > `ClaimConfig`
   - Usar `claim_id` como identificador único em vez de `company_id` e `applicant_phone_number`
   - Manter compatibilidade com as funcionalidades atuais
- Tools
    - Geração de contrato (?)
    - Outros?
- Automações:
    - Classificação de chats abandonados > Classificação das `claims` abandonadas
    - Classificação de tipo de processo > Classificação dos tipos de `Claims`
- ETLs
- Sistema de alertas
- Outros serviços dependentes

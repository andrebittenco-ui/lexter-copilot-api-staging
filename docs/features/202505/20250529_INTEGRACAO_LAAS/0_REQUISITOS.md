# Integração da Lia na Plataforma nova

## Objetivo

Integração da Lia na Plataforma nova

## Epicos

- Lia receber e responder mensagens recebidas do usuario
- Lia mandar respostas e alterar status de forma proativa
- Checklist Dinamico aparecer no front
    - Ja existe no front e existe o roteamento via `legal-core`
- Ajustes no `documents-pipeline`
    - source novo produto e partner_id ao invez de company_id
        - Ajustar historico com esse campo extra e rerodar os docs que foram processados no job de migracao
    - claim adicionado tambem, mas nao obrigatorio
    - Nao esquecer do `header_args.product`
- Lexter Events ? Usado principalmente para acompanhamento de custos
    - source novo produto e partner_id ao invez de company_id e headerargs no geral
    - claim adicionado tambem, mas nao obrigatorio
- Data Lake com novas entidades do legal-core e tambem do lexter-copilot-api, caso existam
- Atualizacao da planilha de Acompanhamento e do Briefer
- Verificar comportamento com novo padrao chat_mode (nao tem mais 3 status, apenas 2)
- Criar automacoes `laas` equivalentes:
    - laas_fup_administr...
    - laas_abandon...
    - laas_social...
- Endereçar o agente `Client Advocate` atual: como gerenciar IA Pausada etc.?
    - Talvez otimizar etapa inicial de "contextualizar" o que o agente deve fazer, agora que vamos receber o evento de todas as mensagens recebidas e talvez ate eventos de FUP ou outros.

- Rodar chat no local (secundario)
- Assistente Interno aparecer no front (secundario) - Gerar Dossie

## Contexto
- `Partner` <> `Company`
- `User` <> `User`
- `Claim` agora engloba antigos `Ticket`, `Applicant`, `Case` e `Chat`

## Lia receber e responder mensagens recebidas do usuario
- [✅ DONE] Criar nova versão `lexter_copilot/agents/communication/laas_whatsapp_internal/v1`
    - Com roteador apontar para a v1 caso source plataforma nova, caso contrario, segue o default (v4)
- [✅ DONE] Criar novo serviço com rotas em `src/external_services/laas_core`
    - Seria o equivalente ao `bsp_server_client` e ao `copilot_client`
    - Com autenticacao basic
- [✅ DONE] Criar o serviço de `ClaimConfig` equivalente `ApplicantConfig`
    - Usar `claim_id` ao invez de `applicant_phone_number`
- Atualizar memórias
    - [✅ DONE] Criar `ClaimMemoryPiece` equivalente a `ChatMemoryPiece`
        - Usa o novo external_service de `laas_core`
    - [✅ DONE] Criar `LaasMessagesMemoryPiece` equivalente a `ChatHistoryMemoryPiece`
        - Usa o novo external_service de `laas_core`
    - [✅ DONE] Criar `ClaimCfgMemoryPiece` equivalente a `ApplicantCfgMemoryPiece`
    - [🔍 A REVISAR] Alterar prompts para pegar o applicant info do `ClaimMemoryPiece` e deprecar o `ApplicantInfoMemoryPiece`
    - [🔍 A REVISAR] Verificar se a memory de `COMPANY_INFO` fica certa (vem do header args)
    - [🔍 A REVISAR] Fazer com que o `short_memory` funcione com base nas memorias novas, ou alterar os prompts para usar as memorias novas diretamente
- [✅ DONE] Criar o agent de `claim_dynamic_status` equivalente ao `lexter_copilot/agents/whatsapp_internal/dynamic_status`
- [🔍 A REVISAR] Criar `run_claim` equivalente `run_chat`
- Vamos continuar recebendo o chat_history, depois podemos deprecar
- [🔍 A REVISAR] Atualizar os alertas para apontar para a url `cfg.external_services.LAAS_UI_URL` equivalente a `cfg.external_services.ADDIN_URL`
    - Criado o arquivo de `urls`
- Ajustar `documents_pipeline`
    - [✅ DONE] Criar `laas_documents_pipeline`, que usa `partner_id` e nao `company-id`.
    - [✅ DONE] Falta alterar no documents_pipeline


- Obs.: Mudanca: Nova versao nao enviar todas as mensagens, e Lia envia mensagem diretamente e nao via callbackUrl
    - Ficar do lado do lexter-copilot-api aguardar documentos / audios / imagens processados
        - Em check files, dar um get claim documents, com os document_ids, usar eles no wait files
    - Fica do lado do `lexter-copilot-api` fazer acoes, e o callbackurl, se existir, nao vai existir

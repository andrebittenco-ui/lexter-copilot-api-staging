0. A qualquer momento, devemos revisar para ver se a lista de required documents está atualizada (ex.: Nao eh "Documento pessoal do aplicante", mas pode ser documento do aplicante, mais da mae, do pai etc,.)

1. Criar required documents
- Quando termina a coleta de assinatura:
    - Muda o `Claim.stage` para `Em instrução do caso administrativo`
    - Transfere para o agente `Ask Docs to Client`
    - [A adicionar] Criar Required Documents atrelados a etapa de `Em instrução do caso administrativo`
        - Executar o passo 0

2. Toda vez que recebemos uma mensagem, se tiverem required documents E se a mensagem do usuario tiver um anexo, passar por um classificador e validador

Passo a passo:
1. ✅ Adicionar endpoints de required document no api_client
    - Atualize `lexter_copilot/external_services/laas_core/api_client.py`
    - Criar o arquivo de schemas em required_documents.py em `lexter_copilot/external_services/laas_core/schemas`
    - Ver o `lexter_copilot/external_services/laas_core/schemas/tasks.py` como exemplo
    Diga a documentacao abaixo:
    """
    COPY PASTE DA DOCUMENTACAO
    """

1. ✅ Adicionar memory de required documents
    Vide `lexter_copilot/memory/base.py`
    Vide como referencia o `lexter_copilot/memory/pieces/tasks.py`
        - Veja os imports e leia os arquivos importados antes de proceder
    - Vide `lexter_copilot/external_services/laas_core/schemas/required_documents.py`
    - Vide `lexter_copilot/external_services/laas_core/api_client.py`

    **Concluído**: Implementada `RequiredDocumentsMemoryPiece` com todas as funcionalidades necessárias

1. Criar um benefit stage para bpc loas em etapa de instrucao do caso administrativo
    - Ver `lexter_copilot/assets/laas_guidelines/bpc_loas_em_instrucao_do_caso_administrativo.yml` como solucao anterior
    - Arquivos:
        - Pasta onde o arquivo deve ser criado: lexter_copilot/services/benefits/assets/benefit_stages/previdenciarios/bpc_loas (rodar um tree nela)
        - Schema em: lexter_copilot/services/benefits/schemas.py
    - Ela deve ter as instrucoes de criacao de task e de criacao de required documents
        - Hoje esta como Lista, mas na verdade deve ser apenas uma string com instrucoes para criar, pois pode variar de acordo com o caso

1. Criar funcao de `generate_tasks_and_required_documents` que cria tasks e required documents com base nas instrucoes do benefit stage e no historico do caso
    - Ver `lexter_copilot/services/claim_configs/functions/generate_dynamic_status.py` como estrutura similar
    - Essa funcao, deve receber todos os dados da claim, conversa (muitas mensagens, tipo 200) e gerar uma lista de tasks to create e required documents to create
    - Rode um tree e veja um exemplo em `lexter_copilot/services/task_management` para ver praticas de como criar tasks e required documents (agents.py e tools.py)

1. Integrar a funcao `generate_tasks_and_required_documents` com a crew `bpc_loas`.
    - Criar um atributo de `SubAgent.should_refresh_required_documents` que define se a funcao deve ser executada dado o initial agent
        - Ver em `lexter_copilot/schemas/whatsapp.py`
    - Implementar em `lexter_copilot/agents/communication/laas_whatsapp_internal/base.py`

    1.1 Criar e integrar feature flag
        - Ver `lexter_copilot/external_services/feature_flags.py`
        - Ver `lexter_copilot/external_services/launchdarkly.py`
        - Exemplo de uso binario em `lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py`

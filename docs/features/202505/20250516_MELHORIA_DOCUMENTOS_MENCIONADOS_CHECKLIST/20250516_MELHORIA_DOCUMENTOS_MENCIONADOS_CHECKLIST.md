# Melhoria nos documentos mencionados no checklist

## Situação atual

- Documentos mencionados com `DOC-uuid_do_documento`

Exemplo atual:

```
## Documentação Necessária

| Documento | Status | Observação | ID |
|-----------|:------:|------------|-------|
| **Recebidos com Pendências** 🔄 |
| Documento de identificação | 🔄 | Imagem enviada, mas não foi possível obter a descrição ou validar o conteúdo | DOC-3806633679444891809edd58ce0db106 |

## Pontos de Atenção 🚨

- 📋 **Documento de identificação**: Imagem enviada, mas não foi possível validar o conteúdo. Solicitar reenvio ou descrição para análise.
  > 💬 *"-Imagem DOC-3806633679444891809edd58ce0db106: Erro ao obter a descrição da imagem"* - Cliente [16/05/2025 16:09]
```


## Melhoria proposta

- String segue armazenado a string com a referencia do documetno da mesma forma, mas ao retornar via API, adicionar uma url para cada situacao mencionada.
- Assim, o front conseguiria disponibilizar esse botao de download para o usuario

- Ex.: Documento mencionado com `[DOC-uuid_do_documento](url_para_download_do_documento)`

## Arquivos relacionados
- Ver lexter_copilot/crud/applicant_config.py
- Ver lexter_copilot/logic/applicant_config.py
- Ver lexter_copilot/schemas/applicant_config.py
- Ver lexter_copilot/external_services/clients.py
- Ver lexter_copilot/external_services/documents_pipeline/api_client.py

## Passo a passo:
- Adicionar uma funcao em lexter_copilot/logic/applicant_config.py que recebe uma string e identifica os padroes "DOC-32-chat-do-uuid" usando regex. input string, output List[str] com os document_ids
- Adicionar uma funcao que:
    - recebe o applicant_cfg.dynamic_status_by_lead_stage. Itera em todos os contents dos lead stages e pega todos os document_ids usando a funcao acima
    - usa o documents_pipeline para pegar a url assinada para download
    - substitui todos os padroes pelo novo padrao
- Usa essa funcao na api que usa o crud de get
- Adicinoe e faca commits com boas menasgens e push para abrir o PR (voce ja esta na branch certa para essa nova melhoria)

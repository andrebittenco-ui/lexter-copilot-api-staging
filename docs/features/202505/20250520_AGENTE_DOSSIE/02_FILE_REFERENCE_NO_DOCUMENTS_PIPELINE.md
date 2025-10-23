# Integrar FileReference com Documents Pipeline

Objetivo:
No contexto do `docs/features/20250520_AGENTE_DOSSIE/00_PLANO.md`, vamos modificar o sistema para que os `FileReference` dos Message Results sejam documentos armazenados no documents pipeline, em vez de apenas URLs.

Arquivos a serem modificados:

lexter_copilot/services/assistant/
├── schemas.py (Modificar FileReference para integrar com documents pipeline)
├── crud.py (Adicionar métodos para gerenciar documentos)
├── api.py (Deve ser atualizada para que o FileReference seja alimentado com a url usando o documents pipeline)

lexter_copilot/external_services/
├── base.py (Verificar integração com documents pipeline)
├── documents_pipeline/api_client.py (Verificar integração com documents pipeline)
├── documents_pipeline/schemas.py (para ver o DocumentOut)

lexter_copilot/agents/communication/whatsapp_internal/v4/assistant/
├── __init__.py (Atualizar uso de FileReference)
├── dossie_generator.py (Modificar para usar documents pipeline ao gerar dossiê)

A implementação deve permitir que os arquivos gerados (como dossiês) sejam armazenados no documents pipeline e referenciados nos resultados das mensagens através de FileReference.

Observacoes:
- O FileReference deve ter document_id obrigatorio. Com isso a url nao deve ser salva, entao ser opcional e calculada somente para retornar para o cliente nos GETs da API
- A url deve ser gerada usando o documents_pipeline_client.get_documents_by_ids ou get_document usando add_location_get_url, que retornam o DocumentOut (ou lista dele) que possui o doc.location_get_url

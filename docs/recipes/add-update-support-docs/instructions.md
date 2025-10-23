# Recipe: Como Adicionar/Atualizar Support Docs

Este recipe explica como fazer upload de documentos (vídeos, PDFs, imagens) para o sistema de support docs.

## Pré-requisitos

### 1. Arquivo de Credenciais
Certifique-se de que existe `data/laas_documents_pipeline_credentials.json`:

```json
[
  {
    "environment": "production",
    "url": "https://documents-pipeline-api.lexter.ai/",
    "token": "production_token_here"
  },
  {
    "environment": "staging",
    "url": "https://documents-pipeline-staging-api.lexter.ai/",
    "token": "staging_token_here"
  }
]
```

### 2. Partner IDs
Consulte o arquivo `lexter_copilot/services/partner_configs/partner_configs.yml` para obter os partner_ids corretos:

```bash
# Ver todos os partner_ids
grep -A 10 "stage_company_partner_ids_map:" lexter_copilot/services/partner_configs/partner_configs.yml

# Buscar partner específico
grep -A 15 "NOME_DO_PARTNER" lexter_copilot/services/partner_configs/partner_configs.yml
```

## Passos

### 1. Escolher local de configuração

**Support doc específico de uma crew:**
- `lexter_copilot/agents/communication/laas_whatsapp_internal/crew/{CREW_NAME}/v{VERSION}/support_docs.yml`

**Support doc compartilhado:**
- `lexter_copilot/services/support_docs/assets/shared_support_docs.yml`

### 2. Colocar arquivo na pasta data
```bash
cp meu_arquivo.ext data/
```

### 3. Upload para cada ambiente

**IMPORTANTE:** Vídeos sempre devem usar `SKIP_PROCESSING=true`

```bash
# STAGING
make upload-document DOCUMENT_PATH=data/arquivo.ext PARTNER_ID=[STAGING_PARTNER_ID]

# PRODUCTION
make upload-document DOCUMENT_PATH=data/arquivo.ext PARTNER_ID=[PRODUCTION_PARTNER_ID] DEPLOYMENT_STAGE=production

# Para VÍDEOS (obrigatório)
make upload-document DOCUMENT_PATH=data/video.mp4 PARTNER_ID=[PARTNER_ID] SKIP_PROCESSING=true

# Para arquivos grandes (recomendado)
make upload-document DOCUMENT_PATH=data/arquivo.ext PARTNER_ID=[PARTNER_ID] SKIP_PROCESSING=true
```

### 4. Coletar Document IDs
Anote os IDs retornados de cada upload:
```
Document ID: a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6
```

### 5. Atualizar configuração

**Support doc novo:**
```yaml
meu_support_doc:
  name: Nome do Documento
  description: Descrição
  stage_document_ids_map:
    staging:
      - [ID_STAGING]
    production:
      - [ID_PRODUCTION]
```

**Support doc existente:**
Substitua os IDs nos campos `staging` e `production`.

### 6. Configurar no agente (se necessário)

Adicione no arquivo `agents.py` da crew:

```python
# Para mensagens customizadas
first_message_customizations=[
    MessageCustomization(
        message="Mensagem que acompanha o documento",
        support_docs_codes=["meu_support_doc"],
        position="before",  # ou "after"
    ),
]

# Para documentos disponíveis
support_docs_codes=[
    "meu_support_doc",
]
```

## Checklist

- [ ] Arquivo na pasta `data/`
- [ ] Credenciais configuradas
- [ ] Partner IDs consultados no `partner_configs.yml`
- [ ] Upload staging com partner_id correto
- [ ] Upload production com partner_id correto
- [ ] **Para vídeos: usado `SKIP_PROCESSING=true`**
- [ ] IDs copiados corretamente
- [ ] Configuração atualizada
- [ ] Agente configurado (se necessário)
- [ ] Testado

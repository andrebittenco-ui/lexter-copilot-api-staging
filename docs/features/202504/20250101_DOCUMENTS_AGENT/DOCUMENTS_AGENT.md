# Agente de Documentos

## Contexto
Hoje temos
`Chat` > `Documents` (do documents-pipeline)
`Chat` > `Messages` > `Documents`

## Opcao 1: Repositorio centralizado de documentos + Agente de documentos que consome esse repositorio
    Ter um repositorio onde conseguimos ver dados mais detalhados do documento para facilitar a vida do agente

```python
class ChatDocuments(BaseModel): ## Talvez (provavelmente) ja exista
    id: str
    chat_id: str
    # company_id: str
    # applicant_phone_number: str
    document_id: str
    tags: List[DocumentTag]
    notes: List[DocumentNote]

class DocumentTag(BaseModel):
    id: str
    chat_document_id: str
    document_id: str
    tag_definition_id: str

class DocumentTagDefinition(BaseModel):
    id: str
    name: str
    description: str

class DocumentNote(BaseModel):
    id: str
    chat_document_id: str
    document_id: str
    note_type: str
    note_content: str
```

## Exemplo
```
{
    "notes": [
        {
            "description_for_case"; "LAudo medico assinado pelo CRM 12312, que mostra que o paciente possui uma doenca crônica nas vertebras e incapacita para trabalhos bracais"
        },
        {
            "main_info_extracted": "As informacoes essenciais do documento sao: CRM 12312; 12/05/2023; 15/05/2023; 16/05/2023; 18/05/2023"
        }
    ]
}
```

### Agente de documentos le do repositorio
    Se tipo de caso "BPC Loas" > "# Docs necessarios BPC Loas"
    Dependo do tipo de Doc, poderia ter "memory" especifico para "como obter tipo de doc XPTO"

Exemplo de processo
- Usuario mandou mensagem com documento
- Documento eh parseado via `documents-pipeline`
- `documents-pipeline` recebe e ve que nao tem tags ou notas
- `documents-pipeline` processa e adiciona tags e notas
...

# Placeholder

Este documento descreve o fluxo de detecção e sugestão de templates para documentos, incluindo:

- Fluxo de comunicação entre Frontend (lexter-copilot-addin), Backend Engenharia (lexter-copilot-server) e Backend Data (lexter-copilot-api)
- Processo de upload e processamento de documentos
- Detecção e sugestão de templates via skill "placeholder_detect"
- Interação do usuário para revisão e confirmação do template
- Estruturas de dados e endpoints envolvidos no processo

## Fluxogramas

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant BE as Backend Engenharia
    participant BD as Backend Data
    participant DB as Banco de Dados BE
    participant S3
    participant DP as Documents Pipeline
    User->>Frontend: Clica em "Detectar Placeholders"
    Frontend->>BE: Solicita detecção de placeholders
    BE->>DP: Envia documento
    DP->>BE: Retorna document_id
    BE->>DB: CREATE template com status=PENDING
    BE->>BD: POST /start_process_skill
    Note over BD: Processa documento com LLM
    BD->>BE: Retorna via callbackUrl
    BE->>DB: UPDATE status=PROCESSING
    BE->>Frontend: Notifica via websocket
    Frontend->>User: Exibe template e paragraphs
    User->>Frontend: Edita template (opcional)
    User->>Frontend: Clica em "Salvar Template"
    Frontend->>BE: Salva template
    BE->>DB: UPDATE template e status=COMPLETED

    Note over User,BE: Fluxo de Geração

    User->>Frontend: Visualiza templates
    Frontend->>BE: /api/v1/templates/list
    BE->>DB: READ templates ativos
    DB->>BE: Retorna templates ativos
    BE->>Frontend: Lista de templates
    User->>Frontend: Seleciona template
    Frontend->>User: Exibe placeholders
    User->>Frontend: Preenche valores
    User->>Frontend: Clica em "Gerar Documento"
    Frontend->>BE: Solicita geração
    BE->>DB: CREATE geração com status=PENDING
    BE->>BD: POST /start_process_skill
    Note over BD: Processa documento com LLM
    BD->>S3: Upload documento gerado
    BD->>BE: Retorna via callbackUrl
    BE->>DB: UPDATE status=COMPLETED e url_documento
    BE->>Frontend: Notifica via websocket
    Frontend->>User: Exibe opção download
    User->>Frontend: Clica em "Baixar Documento"
    Frontend->>S3: Download via URL assinada
    S3->>User: Documento gerado
```

O fluxo detalhado pode ser visto no diagrama abaixo:
- Frontend: `lexter-copilot-addin`
- Backend Engenharia: `lexter-copilot-server`
- Backend Data: `lexter-copilot-api`


### Fluxo de Sugestão de Template
- `User` faz upload do arquivo no `Frontend`
    - `Backend Engenharia` envia arquivo para o pipeline `DocumentsPipeline` com `skip_processing=True`. Não aguarda o processamento, mas obtém o `document_id`
- `Backend Engenharia` faz requisição para `Backend Data` via endpoint `POST /start_process_skill`:
    - Autenticação:
        - Basic Auth
    - Input:
        - `skill_id`: "placeholder_detect"
        - `payload`: Objeto contendo document_id
        - `callbackUrl`: URL para retorno do resultado
    - Processamento do `Backend Data`:
        - Obtém URL assinada do documento raw via `GET /document/<document_id>`
        - Baixa e processa o arquivo `.docx`
        - Gera sugestão de `Template` e lista de `Paragraphs`
        - Retorna resultado via `callbackUrl` informado
- O `Backend Engenharia` recebe a resposta do `callbackUrl` e salva o `Template` no banco de dados com `status=PENDING`.
    - O `Backend Engenharia`, via websocket, envia uma mensagem para o `Frontend` informando que o template foi iniciado com sucesso
- `Frontend` exibe os `Paragraphs` e o `Template` sugerido para o `User`
- `User` pode editar o `Template` conforme necessidade
- `User` confirma clicando em "Salvar Template"
    - `Frontend` manda a info para o `Backend Engenharia`, que salva apenas o `Template` no banco de dados

Schemas:

```python
class StartProcessSkillInput(BaseModel):
    skill_id: str  # "placeholder_detect"
    payload: dict = {  # Example payload structure
        "document_id": "doc_123",  # ID of document to process
    }
    callbackUrl: Optional[str] = None  # URL para callback

class StartProcessSkillOutput(BaseModel):
    execution_id: str
    status: str = "ACCEPTED"
    executionArn: Optional[str] = None
    error: Optional[str] = None

class ProcessSkillOutput(BaseModel):
    execution_id: str
    success: bool
    billable: bool
    payload: dict = {
        "output_signed_url": str  # URL assinada para JSON contendo PlaceholderDetectOutput
    }
    error: Optional[str] = None

class Template(BaseModel):
    document_id: str  # ID of the document in the documents pipeline
    name: Optional[str] = None
    placeholders: Dict[str, str]  # map de paragrapho e placeholder

class Paragraph(BaseModel):
    text: str
    # ... (maybe other fields to improve UI)

class PlaceholderDetectOutput(BaseModel):
    template: Template
    paragraphs: List[Paragraph]
```

### Fluxo de Geração de Documento
- `User` visualiza templates disponíveis durante a criação do documento
    - `Backend Engenharia` consome o endpoint `/api/v1/templates/list`
- `User` seleciona o template desejado
- `Frontend` exibe os `placeholders` do template selecionado
- `User` preenche os valores para substituir os `placeholders`
- `User` confirma clicando em "Gerar Documento"
    - `Backend Engenharia` faz requisição para `Backend Data` via endpoint `POST /start_process_skill`:
        - Autenticação:
            - Basic Auth
        - Input:
            - `skill_id`: "placeholder_generate"
            - `payload`: Objeto contendo:
                - `document_id`: ID do documento base
                - `template`: Template a ser usado
                - `placeholder_values`: Valores para substituir os placeholders
                - `output_signed_url`: URL assinada para upload do documento final (gerada pelo Backend Engenharia)
            - `callbackUrl`: URL para retorno do resultado
- Processamento do `Backend Data`:
    - Recupera o template e os dados fornecidos
    - Baixa o documento base
    - Usa LLM para substituir os `placeholders` pelos valores informados
    - Gera o documento final
    - Faz upload para o S3 usando a URL assinada fornecida
- O `Backend Engenharia`, via websocket, envia uma mensagem para o `Frontend` informando que o documento foi gerado, e passa a URL assinada para download
- `User` clica em "Baixar Documento"
    - `Frontend` utiliza a URL assinada para iniciar o download do documento gerado

Schemas:

```python
class StartProcessSkillInput(BaseModel):
    skill_id: str  # "placeholder_generate"
    payload: dict = {  # Example payload structure
        "document_id": str,  # ID of document to process
        "template": Template,  # Template to use
        "placeholder_values": Dict[str, str],  # Values to replace placeholders
        "output_signed_url": Optional[str] = None  # URL assinada para documento gerado
    }
    callbackUrl: Optional[str] = None  # URL para callback

class StartProcessSkillOutput(BaseModel):
    execution_id: str
    status: str = "ACCEPTED"
    executionArn: Optional[str] = None
    error: Optional[str] = None

class ProcessSkillOutput(BaseModel):
    execution_id: str
    success: bool
    billable: bool
    payload: dict = {}
    error: Optional[str] = None
```

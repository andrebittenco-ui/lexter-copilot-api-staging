# Sistema de Processamento de Documentos Jurídicos

## Visão Geral

Este sistema é responsável por processar documentos jurídicos através de agentes inteligentes. Ele gerencia casos jurídicos, seus documentos associados e executa tarefas específicas de análise e processamento.

## Arquitetura

### 1. Estrutura de Dados Principal

```
Caso
├── Documentos
│   ├── Documento 1 (evidência)
│   ├── Documento 2 (referência)
│   └── ...
└── Execuções de Tarefas
    ├── Tarefa 1 (análise)
    ├── Tarefa 2 (processamento)
    └── ...
```

### 2. Componentes do Sistema

#### Agente Base
- Classe central que coordena todo o processamento
- Gerencia o ciclo de vida dos casos e documentos
- Executa tarefas de forma assíncrona

#### Armazenamento
- **DynamoDB**: Metadados e índices
- **S3**: Documentos, imagens e resultados completos

#### Pipeline de Processamento
1. Recebimento do caso
   - Carrega execuções anteriores de tarefas se existirem
2. Processamento de documentos (OCR, análise)
3. Execução de tarefas específicas
   - Cria/atualiza TaskExecution para cada tarefa
   - Registra status (pending -> running -> completed/failed)
   - Armazena resultados na estrutura do caso
4. Armazenamento dos resultados finais

## Modelos de Dados

### Case
```python
Case {
    id: str                     # Identificador único
    documents: List[Document]   # Documentos associados
    task_executions: Dict       # Resultados das tarefas
    metadata: Dict             # Informações adicionais
}
```

### Document
```python
Document {
    document_id: str    # Formato: DDD_xxx
    name: str          # Nome do arquivo
    document_type: str # Tipo (evidência/referência)
    summary: str       # Resumo do conteúdo
    images: List       # Imagens das páginas (runtime)
}
```

### TaskExecution
```python
TaskExecution {
    execution_id: str  # ID da execução
    task_name: str     # Nome da tarefa
    status: str        # running/completed/failed
    result: Any        # Resultado da execução
}
```

## Funcionalidades Principais

### 1. Gestão de Documentos
- Extração de texto via OCR
- Conversão PDF → Imagens
- Sumarização automática

### 2. Execução de Tarefas
- Processamento assíncrono
- Pipeline configurável
- Tratamento de erros

### 3. Persistência
- Indexação eficiente no DynamoDB
- Armazenamento otimizado no S3
- Cache de processamento

## Estrutura de Código

```
lexter_copilot/
├── agents_v2/
│   ├── base.py           # Agente base
│   ├── cases_crud.py     # Operações de banco
│   └── pieces/           # Agentes específicos
├── crud/                 # Operações de baixo nível
└── schemas/              # Modelos de dados
```

## Exemplos de Uso

### 1. Criação de Caso
```python
case = Case(
    id="CASE_001",
    documents=[...],
    metadata={...}
)
```

### 2. Processamento de Documento
```python
doc = Document(
    document_id="DOC_001",
    name="contrato.pdf",
    document_type="evidence"
)
processed_doc = await agent.process_document(doc)
```

### 3. Execução de Tarefa
```python
result = await agent.execute_task(
    task_name="analyze_document",
    input_data={...}
)
```

## Considerações de Performance

- Carregamento lazy de documentos grandes
- Cache de imagens processadas
- Operações em lote quando possível
- Execução paralela de tarefas independentes

---

Para mais detalhes sobre implementações específicas, consulte a documentação em `/agents_v2/pieces/`.

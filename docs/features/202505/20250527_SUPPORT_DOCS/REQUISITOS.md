# Feature: Support Documents (Documentos de Suporte)

## Arquitetura

### Estrutura de Dados

- > `Sessao` tem `Mensagens / Requests`
- > `Request` (request_id) tem `Loops`
- > `Loop` tem:
    - **Preprocessamento** (materiais de referencia, audio, reliability)
    - **Processamento** (prompt principal)
    - **Pos Processamento** (tool audit > tool call, conversao do texto para audio)

### Configuração de Documentos

- Arquivo YAML com todos os materiais e seus document_ids: `lexter_copilot/assets/support_docs.yml`
- Estrutura do documento:
  ```yaml
  code_do_documento:
    name: Nome Legível do Documento
    description: Descrição do que o documento contém
    stage_document_ids_map:
      staging:
        - id_documento_staging_1
        - id_documento_staging_2
      production:
        - id_documento_production_1
        - id_documento_production_2
  ```

## Cenários de Uso

### Cenário 1: Primeira Mensagem com Documento de Suporte

**Trigger:** Assinou o contrato e iniciou "Em Instrução de Caso"

**Fluxo:**
1. `is_first_agent_message` = True
2. Sistema verifica se o agente atual tem `first_message_customization` configurado
3. Se tiver documentos de suporte configurados, envia mensagem customizada + documentos
4. LLM invoke processa normalmente

**Implementação:**
- Verificação em `prepare_final_output()` após processamento do LLM
- Método `send_custom_message()` envia documentos via BSP Server
- Suporte a múltiplos documentos por mensagem (múltiplos document_ids por stage)

### Cenário 2: Seleção Dinâmica de Documentos

**Trigger:** Durante qualquer loop de processamento

**Fluxo:**
1. `select_relevant_support_docs()` analisa documentos disponíveis do agente
2. Filtra por `support_docs_codes` configurados no agente
3. TODO: Implementar LLM para decidir quais documentos usar baseado no contexto
4. Documentos selecionados são passados para o `invoke()`

## Implementação Técnica

### Classes e Modelos

#### `SupportDoc`
```python
class SupportDoc(BaseModel):
    code: str              # Identificador único
    name: str             # Nome legível
    description: str      # Descrição do conteúdo
    stage_document_ids_map: Dict[str, List[str]]  # Lista de IDs por ambiente
    document_ids: Optional[List[str]] = None      # IDs ativos para o ambiente atual
```

#### `MessageCustomization`
```python
class MessageCustomization(BaseModel):
    message: str                    # Texto da mensagem customizada
    support_docs: List[SupportDoc] # Documentos a serem enviados
```

#### `SubAgent` (novos campos)
```python
class SubAgent(BaseModel):
    # ... campos existentes ...
    first_message_customization: Optional[MessageCustomization] = None
    support_docs_codes: List[str] = []  # Códigos dos docs disponíveis
```

### Métodos Principais

#### `select_relevant_support_docs() -> List[SupportDoc]`
- Filtra documentos elegíveis baseado em `support_docs_codes`
- **TODO:** Implementar análise via LLM para seleção contextual
- Considera múltiplos document_ids por documento

#### `is_first_agent_message() -> bool`
- Verifica se é a primeira mensagem do agente atual
- Compara com último agente que enviou mensagem

#### `send_custom_message(MessageCustomization) -> None`
- Envia documentos via BSP Server
- Suporte a múltiplos document_ids por documento
- Logging detalhado para auditoria

### Fluxo de Integração

1. **Preprocessamento:**
   - `select_relevant_support_docs()` executa dentro do loop principal
   - Documentos são passados para `invoke()`
   - Sistema carrega todos os document_ids configurados para o ambiente atual

2. **Processamento:**
   - LLM recebe contexto com informações dos documentos disponíveis
   - **TODO:** Implementar prompting para uso dos documentos

3. **Pós-processamento:**
   - `prepare_final_output()` verifica condições para primeira mensagem
   - `send_custom_message()` executa se necessário
   - Todos os document_ids configurados são enviados

## Opções de Implementação Consideradas

### Opção 1: Composição Pós-LLM ✅ (Implementada)
- LLM gera resposta normal
- Sistema compõe mensagem final com documentos hardcodados
- **Prós:** Simples, controle total sobre quando enviar documentos
- **Contras:** LLM não tem consciência dos documentos

### Opção 2: Tool de Primeira Mensagem
- Agente teria tool específica para primeira mensagem
- **Prós:** LLM pode decidir quando usar
- **Contras:** Complexidade adicional, pode ser usado incorretamente

### Opção 3: Preprocessamento Condicional
- `invoke()` recebe flag especial para primeira mensagem
- **Prós:** LLM tem contexto completo
- **Contras:** Lógica condicional complexa

## Configuração de Ambiente

- Documentos são filtrados por ambiente automaticamente
- Apenas documentos com `document_ids` para o ambiente atual são carregados
- Configuração via `cfg.STAGE`
- Suporte a múltiplos document_ids por documento em cada ambiente

## Logging e Monitoramento

- Log detalhado de envio de documentos
- Tracking por `request_id`
- Fallback gracioso em caso de erro (continua sem documento)
- Auditoria de quais documentos foram enviados para cada cliente
- Tracking de múltiplos document_ids por documento

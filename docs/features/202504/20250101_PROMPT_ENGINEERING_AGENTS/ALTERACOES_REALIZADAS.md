# Documentação das Alterações - Prompt Engineering para Comprovante de Residência BPC Loas

## Objetivo
Implementar instrução específica para orientar clientes a obter comprovante de residência de menor valor possível quando viável, para não prejudicar a tese do benefício BPC Loas, que é destinado para pessoas em situação de vulnerabilidade.

## Problema Identificado
Clientes enviavam comprovantes de residência com valores muito altos, o que poderia deixar a tese de benefício do BPC Loas, dado que é um benefício assistencial social para pessoas em situação de maior vulnerabilidade e necessidade de assistência financeira.

## Arquivos Modificados

### 1. `lexter_copilot/assets/laas_guidelines/bpc_loas_em_instrucao_do_caso_administrativo.yml`

**Localização da alteração:** Seção "DOCUMENTOS NECESSÁRIOS" - linha 20

**Alteração realizada:**
```yaml
# ANTES:
- Comprovante de Residência atualizado

# DEPOIS:
- Comprovante de Residência atualizado (orientar o cliente a enviar o comprovante de menor valor disponível, como conta de luz, telefone ou água de valor baixo, quando possível)
```

**Localização da alteração:** Seção "CRITÉRIOS DE VALIDAÇÃO" - linha 53

**Alteração realizada:**
```yaml
# ANTES:
- Comprovante de Residência: documento com endereço (aceito no nome do cônjuge com certidão de casamento)

# DEPOIS:
- Comprovante de Residência: documento com endereço (aceito no nome do cônjuge com certidão de casamento). IMPORTANTE: Orientar o cliente a priorizar comprovantes de menor valor, como contas básicas de serviços públicos (luz, água, telefone) com valores baixos, para não prejudicar a análise socioeconômica do benefício BPC-Loas
```

### 2. `lexter_copilot/agents/litigation/required_documents_internal/bpc_loas_v1/create_json_prompt.py`

**Localização da alteração:** Linha 47 - Lista de documentos no prompt do agente

**Alteração realizada:**
```python
# ANTES:
- Comprovante de residência atualizado (ex. conta de luz, água, telefone, etc com emissão de até 90 dias);

# DEPOIS:
- Comprovante de residência atualizado (ex. conta de luz, água, telefone, etc com emissão de até 90 dias). IMPORTANTE: Orientar o cliente a enviar preferencialmente comprovantes de menor valor disponível para não prejudicar a análise socioeconômica do BPC-Loas;
```

### 3. `lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py`

**Localização da alteração:** Agente de auditoria - linha 1215

**Alteração realizada:**
```python
# ANTES:
- Solicitar esclarecimento sobre divergência OU solicitaratualização do cadúnico OU solicitar comprovante de residência atualizado

# DEPOIS:
- Solicitar esclarecimento sobre divergência OU solicitaratualização do cadúnico OU solicitar comprovante de residência atualizado (orientar o cliente a priorizar comprovantes de menor valor disponível para não prejudicar a análise socioeconômica do BPC-Loas)
```

## Comportamento Esperado Após as Alterações

1. **Na coleta de documentos:** Os agentes irão orientar o cliente a priorizar comprovantes de residência com valores mais baixos
2. **Na auditoria:** Se houver divergência de endereço, a orientação específica será aplicada
3. **Na geração de lista de documentos:** O prompt incluirá automaticamente a orientação sobre menor valor

## Impactos nos Agentes

As alterações afetam especificamente:
- **ask_docs_to_client_agent**: Responsável pela coleta de documentos na fase de instrução administrativa
- **audit_administrative_instruction_stage**: Agente de auditoria que verifica documentos
- **Prompts de geração de documentos**: Sistema que cria listas de documentos necessários

## Justificativa das Alterações

- **Alterações cirúrgicas**: Modificações focadas apenas nas seções relevantes de comprovante de residência
- **Manutenção do comportamento existente**: Não alterou outras funcionalidades dos agentes
- **Linguagem consistente**: Manteve o tom e vocabulário dos prompts originais
- **Implementação específica**: Focou no problema identificado sem criar mudanças desnecessárias

## Validação

- ✅ Não introduziu erros de lint
- ✅ Manteve estrutura existente dos prompts
- ✅ Implementou a orientação de forma clara e específica
- ✅ Preservou funcionalidades existentes dos agentes

## Data da Implementação
1 de Janeiro de 2025

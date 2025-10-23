# Agente de Auditoria para ASK_DOCS_TO_CLIENT_AGENT

## Status da Implementação

### ✅ V4.2 - AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE COM TASK CREATION (IMPLEMENTADA)

**Versão Atual:** 4.2
**Última Atualização:** 18/07/2024
**Status:** Implementada e pronta para produção

## Visão Geral

O Agente de Auditoria para ASK_DOCS_TO_CLIENT_AGENT é uma solução especializada para garantir a consistência e integridade das informações e documentos fornecidos pelos requerentes em processos BPC/LOAS. O agente cruza dados das conversas com documentos oficiais como CadÚnico e Carteira de Trabalho (CTPS), identificando inconsistências e criando tasks automáticas para acompanhamento.

## Características Principais da V4.2

### 🔍 Análise Especializada
- **Critérios específicos do BPC/LOAS**: Auditoria baseada nos requisitos exatos do benefício
- **Múltiplos documentos**: CadÚnico, CTPS, documentos de identificação, comprovantes
- **Análise de consistência**: Comparação entre dados declarados e documentos oficiais

### 🤖 Automação Completa
- **Criação automática de tasks**: Quando `approved=false`, task é criada automaticamente
- **Alertas automáticos**: Notificações via Slack para a equipe
- **Integração transparente**: Sistema de tasks via `laas_client.create_task`

### 📊 Formato Estruturado
- **Resposta JSON**: Formato padronizado para integração com o sistema
- **Campos específicos**: `approved`, `issues`, `task_content`
- **Contexto completo**: Tasks com detalhes específicos do processo

### 🎯 Critérios de Auditoria

#### CadÚnico
- **Endereço**: Conferência com comprovante de residência
- **Atualização**: Verificação de validade (renovação a cada 2 anos)
- **Composição familiar**: Comparação com dados da conversa
- **Renda**: Consistência com declarações do cliente
- **Estado civil**: Coerência com situação relatada

#### Carteira de Trabalho (CTPS)
- **Registros ativos**: Verificação de compatibilidade com BPC
- **Origem da renda**: Questionamento quando renda declarada sem registro

#### Documentos de Identificação
- **Entrega obrigatória**: Verificação de documentos para cada integrante da família

## Implementação Técnica

### Feature Flags
```python
AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_ENABLED = "AuditAdministrativeInstructionStageEnabled"
AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_TASK_CREATION_ENABLED = "AuditAdministrativeInstructionStageTaskCreationEnabled"
```

### Schema Atualizado
```python
class ToolAuditResult(BaseModel):
    approved: bool = Field(description="Whether the tool call is approved and should proceed")
    issues: Optional[str] = Field(default=None, description="If not approved, a description of the issues that need to be addressed")
    task_content: Optional[str] = Field(default=None, description="Content for the task to be created when approved=false (V4.2)")
```

### Lógica de Criação de Tasks
```python
if (audit_result.task_content and
    audit_agent_name == "Audit Administrative Instruction Stage" and
    get_feature_flag_bool(feature_flags.AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_TASK_CREATION_ENABLED)):

    # Create task for audit issues
    task = laas_client.create_task(
        claim_id=self.claim_id,
        partner_id=partner_id,
        title=task_title,
        description=task_description,
        stage="A fazer",
        priority=task_schemas.TaskPriority.MEDIUM,
        tags=[{"name": "Auditoria"}, {"name": "AI Created"}]
    )
```

## Exemplos de Uso

### Exemplo 1: CadÚnico Desatualizado
```json
{
    "approved": false,
    "issues": "CadÚnico desatualizado. Última atualização em 15/03/2022, há mais de 2 anos.",
    "task_content": "CadÚnico da cliente Maria Silva está desatualizado (última atualização: 15/03/2022). Documento tem mais de 2 anos e precisa ser renovado. Ação necessária: solicitar ao cliente que atualize o CadÚnico no CRAS ou Cras Único e envie novo comprovante. Prazo sugerido: 7 dias úteis."
}
```

### Exemplo 2: Aprovação sem Inconsistências
```json
{
    "approved": true,
    "issues": null,
    "task_content": null
}
```

## Benefícios Esperados

### Redução de Riscos
- **Inconsistências**: Identificação precoce de divergências
- **Exigências**: Redução de solicitações posteriores do INSS
- **Indeferimentos**: Maior precisão nos dados enviados

### Eficiência Operacional
- **Automação**: Redução do trabalho manual de auditoria
- **Velocidade**: Identificação rápida de problemas
- **Padronização**: Processo consistente de verificação

### Qualidade do Atendimento
- **Precisão**: Dados mais confiáveis para o processo
- **Transparência**: Cliente informado sobre inconsistências
- **Orientação**: Direcionamento claro para resolução

## Arquivos de Documentação

- **[0_REQUISITOS.md](0_REQUISITOS.md)**: Requisitos detalhados e arquitetura da solução
- **[1_ESPECIFICACOES_TECNICAS.md](1_ESPECIFICACOES_TECNICAS.md)**: Especificações técnicas e implementação
- **[2_EXEMPLOS_PRATICOS.md](2_EXEMPLOS_PRATICOS.md)**: Exemplos práticos de uso e casos de teste

## Próximos Passos

1. 🔄 **Ativar feature flags** no LaunchDarkly
2. 🔄 **Testes em ambiente de produção**
3. 🔄 **Validação de eficácia da análise**
4. 🔄 **Coletar feedback da equipe**
5. 🔄 **Ajustes baseados em resultados**
6. 🔄 **Monitoramento de métricas de tasks criadas**

## Configuração

### Ambiente de Produção
```yaml
audit:
  enabled: true
  version: "v4.2"
  task_creation: true
  json_response: true
  administrative_instruction_stage: true
  task_creation_enabled: true
```

### Feature Flags Necessárias
- `AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_ENABLED`: Ativa o agente de auditoria
- `AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_TASK_CREATION_ENABLED`: Ativa a criação automática de tasks

## Contato

Para dúvidas ou suporte sobre a implementação, entre em contato com a equipe de desenvolvimento.

---

**Status**: ✅ V4.2 IMPLEMENTADA
**Versão**: 4.2
**Última Atualização**: 18/07/2024

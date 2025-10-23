# Agente de Auditoria de Ferramentas

## Visão Geral

O Agente de Auditoria de Ferramentas é um mecanismo de controle de qualidade que valida as chamadas de ferramentas críticas antes de sua execução. Este agente intercepta determinadas chamadas de ferramentas e avalia se a ação proposta é apropriada.

## Funcionamento

```mermaid
graph TD
    A[Usuário] --> B[Agente Primário]
    B -->|tool_call| C{Ferramenta requer auditoria?}
    C -->|Sim| D[Agente de Auditoria]
    C -->|Não| E[Executar Ferramenta]
    D -->|Aprovado| E
    D -->|Rejeitado| F[Feedback para Agente Primário]
    F --> B
    E --> G[Resultado Final]
```

## Implementação

A auditoria de ferramentas é implementada através:

1. **Mapeamento de auditoria**: Cada agente define quais ferramentas precisam de auditoria via `audit_tools_map`
2. **Processo de auditoria**: O método `process_tool_audit` gerencia o fluxo de verificação
3. **Ciclo de feedback**: Quando rejeitada, os problemas identificados são fornecidos ao agente original para correção

### Estrutura do Resultado de Auditoria

```python
class ToolAuditResult(BaseModel):
    """Resultado da auditoria de uma chamada de ferramenta."""

    approved: bool = Field(
        description="Se a chamada de ferramenta foi aprovada e deve prosseguir"
    )
    issues: Optional[str] = Field(
        default=None,
        description="Se não aprovado, descrição dos problemas que precisam ser resolvidos"
    )
```

## Configuração

```python
social_security_triage_agent = SubAgent(
    name="Social Security Triage",
    # ...outras configurações...
    audit_tools_map={
        "transfer_to_case_summary_lawyer": "Check Completude Triagem",
        "disqualify_and_escalate": "Check Disqualification",
    }
)
```

## Fluxo de Execução

1. O usuário interage com um agente primário
2. O agente decide usar uma ferramenta específica
3. O sistema verifica se esta ferramenta requer auditoria
4. Se necessário, o agente de auditoria correspondente é chamado
5. A auditoria analisa o contexto completo e aprova ou rejeita a ação
6. Se aprovada, a ferramenta original é executada
7. Se rejeitada, o feedback é enviado ao agente original para ajustes

## Requisitos para Agentes de Auditoria

Os agentes de auditoria devem:
1. Revisar o histórico da conversa minuciosamente
2. Comparar com critérios estabelecidos (ex: roteiros de triagem)
3. Retornar um objeto `ToolAuditResult` devidamente formatado
4. Fornecer feedback específico e acionável quando rejeitar uma decisão


Caminhos genericos:

- Caminho feliz atual
    - Usuario mandou mensagem no agente `Social Security Triage`
    - Agente identificou tool call `transfer_to_case_summary_lawyer`
    - Agente de `Case Summary Lawyer` é acionado. Gera o sumário e gera output final de `InvokeLawyerAction`


- Caminho feliz novo
    - Usuario mandou mensagem no agente `Social Security Triage`
    - Agente identificou tool call `transfer_to_case_summary_lawyer` (para não alterar os prompts de tool)
    - Agente de `Reanálise de Triagem em Caso Feliz` roda em cima do caso e
    - Agente de `Case Summary Lawyer` é acionado. Gera o sumário e gera output final de `InvokeLawyerAction`

Caminhos possíveis:

## Opção 1:
A triagem irá usar a ferramenta transfer_to_reanalysis_agent no lugar de disqualify_and_escalate, transfer_to_case_summary_lawyer.

O agente de reanálise irá rodar e identificar se mantém a ferramenta original ou se volta para a etapa de triagem, gerando um output para o agente de triagem.

    social_security_triage_agent > tool.transfer_to_reanalysis_agent > reanalysis_triage_agent
    > (tool.transfer_to_social_security_triage (??? transfer+info)+ additional_info,
        tool.transfer_to_case_summary_lawyer,
        tool.disqualify_and_escalate,
    )

## Opção 2:
Na process tool, identificar qual ferramenta seria processada e a partir disso redirecionar sempre para o agente de reanálise

    tools (transfer_to_social_security_triage,
        documents*
        transfer_to_case_summary_lawyer,
        disqualify_and_escalate,
    )
    > tool.transfer_to_reanalysis_agent
    > reanalysis_triage_agent
    > (tool.transfer_to_social_security_triage + tool.transfer_to_agent_additional_info* > Agente de social security triage(input) ????
        tool.transfer_to_case_summary_lawyer,
        tool.disqualify_and_escalate,
    )

    tools.create_agent_additional_info_memory > agent_additional_info_memory

## Opção 3:

    social_security_triage_agent > tool.transfer_to_reanalysis_agent > reanalysis_triage_agent >
    > (tools.create_agent_additional_info_memory + additional_info (transfer + simple_response) > agente que volta para tool.transfer_to_social_security_triage > tool.transfer_to_social_security_triage

        tool.transfer_to_case_summary_lawyer,
        tool.disqualify_and_escalate,
    )

## Opção 4:

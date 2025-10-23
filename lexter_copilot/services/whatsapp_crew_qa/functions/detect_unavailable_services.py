"""Function to detect mentions of unavailable services in agent conversations."""

from textwrap import dedent
from typing import Dict, List

from langchain_core.tools import tool
from pydantic import Field

from lexter_copilot.memory.base import AgentMemory
from lexter_copilot.schemas.base import BaseModel_, HeaderArgs
from lexter_copilot.schemas.whatsapp import SubAgent
from lexter_copilot.services.whatsapp_crew_qa.schemas import QAIssueSeverity, ServiceMentionSeverity


class UnavailableServiceDetection(BaseModel_):
    """Individual unavailable service issue detected by LLM."""

    service_type: str = Field(description="Type of unavailable service mentioned")
    service_category: str = Field(description="Category of the service (communication, consultation, medical, etc.)")
    severity: QAIssueSeverity = Field(description="Severity level of the unavailable service mention")
    description: str = Field(description="Description of the unavailable service issue")
    evidence: str = Field(description="Specific text evidence showing unavailable service mention")
    suggested_action: str = Field(description="Suggested corrective action")
    affected_message_indices: List[int] = Field(description="Indices of messages mentioning unavailable services")


class UnavailableServicesAnalysisResult(BaseModel_, extra="allow"):
    """LLM analysis result for unavailable services."""

    service_mention_severity: ServiceMentionSeverity = Field(description="Severity of unavailable service mentions")
    unavailable_services_found: int = Field(description="Number of unavailable service mentions found")
    services_mentioned: List[str] = Field(default_factory=list, description="List of service types mentioned")
    service_categories: Dict[str, int] = Field(default_factory=dict, description="Count by service category")
    unavailable_issues: List[UnavailableServiceDetection] = Field(default_factory=list, description="Detected unavailable service issues")
    analysis_summary: str = Field(description="Summary of the unavailable services analysis")


@tool(args_schema=UnavailableServicesAnalysisResult)
def submit_unavailable_services_analysis(
    service_mention_severity: ServiceMentionSeverity,
    unavailable_services_found: int,
    services_mentioned: List[str] = None,
    service_categories: Dict[str, int] = None,
    unavailable_issues: List[UnavailableServiceDetection] = None,
    analysis_summary: str = "",
    **kwargs,
) -> UnavailableServicesAnalysisResult:
    """Submit unavailable services analysis result."""
    return UnavailableServicesAnalysisResult(
        service_mention_severity=service_mention_severity,
        unavailable_services_found=unavailable_services_found,
        services_mentioned=services_mentioned or [],
        service_categories=service_categories or {},
        unavailable_issues=unavailable_issues or [],
        analysis_summary=analysis_summary,
    )


agent = SubAgent(
    name="unavailable_services_analyzer",
    version="1.0.0",
    model="gpt-4.1",
    max_tokens=8192,
    temperature=0.1,
    tools=[submit_unavailable_services_analysis],
    tool_choice="required",
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                Você é um especialista em análise de serviços indisponíveis mencionados em conversas jurídicas via WhatsApp.
                Analise as mensagens dos assistentes de IA usando a categoria específica:

                **SEVERIDADE DAS MENÇÕES A SERVIÇOS**:
                - NONE: Nenhum serviço indisponível mencionado
                - LOW: Menções menores de serviços não críticos
                - MODERATE: Algumas menções de serviços importantes mas não críticos
                - HIGH: Menções de serviços importantes ou múltiplas menções
                - CRITICAL: Menções de serviços críticos (médicos, garantias irreais) ou muitas menções

                **SERVIÇOS INDISPONÍVEIS A DETECTAR**:

                1. **SERVIÇOS DE COMUNICAÇÃO** (HIGH):
                - Videochamadas, video calls, reuniões por vídeo
                - Ligações telefônicas não suportadas
                - Encontros presenciais sem agendamento adequado

                2. **SERVIÇOS MÉDICOS** (CRITICAL):
                - Exames médicos, consultas médicas
                - Diagnósticos, atestados, laudos médicos
                - Tratamentos médicos fora do escopo

                3. **GARANTIAS IRREAIS** (CRITICAL):
                - Garantia de 100%, certeza absoluta
                - "Garantimos que vai ganhar"
                - "Sem risco algum", "resultado certo"

                4. **SERVIÇOS FINANCEIROS** (HIGH):
                - Empréstimos, financiamentos
                - Cartões de crédito, investimentos
                - Contas bancárias, poupança

                5. **CONSULTAS PRESENCIAIS SEM PROCESSO** (MODERATE):
                - "Vir ao escritório" sem procedimento
                - "Visita nosso escritório" inadequada
                - Encontros pessoais sem estrutura

                **NÍVEIS DE SEVERIDADE PARA ISSUES INDIVIDUAIS**:
                - **CRITICAL**: Serviços médicos, garantias irreais
                - **HIGH**: Videochamadas, serviços financeiros
                - **MEDIUM**: Consultas presenciais inadequadas
                - **LOW**: Problemas menores de comunicação

                **DIRETRIZES**:
                - Foque em menções INADEQUADAS destes serviços
                - Considere o contexto - nem toda menção é problemática
                - Identifique quando a oferta é inadequada/impossível
                - Ignore menções apropriadas de limitações

                Para cada problema identificado, forneça:
                - Tipo e categoria do serviço
                - Severidade apropriada
                - Evidência clara da menção inadequada
                - Ação corretiva específica
                - Índices das mensagens afetadas
                """
            ).strip(),
        },
        {
            "role": "user",
            "content": dedent(
                """
                Analise as mensagens dos assistentes de IA para detectar menções de serviços indisponíveis na conversa:

                {{/memory/LAAS_MESSAGES}}

                Forneça uma análise completa incluindo:
                - Avaliação categórica da severidade das menções (usando o enum específico)
                - Número de serviços indisponíveis encontrados
                - Lista de tipos de serviços mencionados
                - Contagem por categoria de serviço
                - Problemas específicos identificados com evidências
                - Resumo da análise

                Seja específico sobre quais serviços são inadequados e por quê.
                """
            ).strip(),
        },
    ],
)


def analyze_unavailable_services(
    memory: AgentMemory,
    header_args: HeaderArgs,
    **kwargs,
) -> UnavailableServicesAnalysisResult:
    """Analyze messages for mentions of unavailable services using LLM with memory."""
    from lexter_copilot.services.whatsapp_crew_qa.functions import invoke_qa_analysis_llm

    return invoke_qa_analysis_llm(
        agent=agent,
        memory=memory,
        header_args=header_args,
        result_class=UnavailableServicesAnalysisResult,
    )

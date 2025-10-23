"""Function to detect inappropriate tone and communication issues in agent messages."""

from textwrap import dedent
from typing import List

from langchain_core.tools import tool
from pydantic import Field

from lexter_copilot.memory.base import AgentMemory
from lexter_copilot.schemas.base import BaseModel_, HeaderArgs
from lexter_copilot.schemas.whatsapp import SubAgent
from lexter_copilot.services.whatsapp_crew_qa.schemas import EmpathyLevel, ProfessionalismLevel, QAIssueSeverity, QAIssueType, ToneQuality


class ToneIssueDetection(BaseModel_):
    """Individual tone issue detected by LLM."""

    issue_type: QAIssueType = Field(description="Type of tone issue detected")
    severity: QAIssueSeverity = Field(description="Severity level of the issue")
    description: str = Field(description="Description of the tone issue")
    evidence: str = Field(description="Specific text evidence from messages")
    suggested_action: str = Field(description="Suggested corrective action")
    affected_message_indices: List[int] = Field(description="Indices of problematic messages in the AI message list")


class ToneAnalysisResult(BaseModel_, extra="allow"):
    """LLM analysis result for tone and communication."""

    overall_tone_quality: ToneQuality = Field(description="Overall tone quality assessment")
    empathy_level: EmpathyLevel = Field(description="Empathy level in communication")
    professionalism_level: ProfessionalismLevel = Field(description="Professionalism level in communication")
    tone_issues: List[ToneIssueDetection] = Field(default_factory=list, description="Detected tone issues")
    tone_insights: List[str] = Field(default_factory=list, description="General insights about communication tone")
    analysis_summary: str = Field(description="Summary of the tone analysis")


@tool(args_schema=ToneAnalysisResult)
def submit_tone_analysis(
    overall_tone_quality: ToneQuality,
    empathy_level: EmpathyLevel,
    professionalism_level: ProfessionalismLevel,
    tone_issues: List[ToneIssueDetection] = None,
    tone_insights: List[str] = None,
    analysis_summary: str = "",
    **kwargs,
) -> ToneAnalysisResult:
    """Submit tone analysis result."""
    return ToneAnalysisResult(
        overall_tone_quality=overall_tone_quality,
        empathy_level=empathy_level,
        professionalism_level=professionalism_level,
        tone_issues=tone_issues or [],
        tone_insights=tone_insights or [],
        analysis_summary=analysis_summary,
    )


agent = SubAgent(
    name="tone_analyzer",
    version="1.0.0",
    model="gpt-4.1",
    max_tokens=8192,
    temperature=0.1,
    tools=[submit_tone_analysis],
    tool_choice="required",
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                Você é um especialista em análise de qualidade de comunicação e tom em conversas jurídicas via WhatsApp.
                Analise as mensagens dos assistentes de IA e avalie usando as categorias específicas:

                **QUALIDADE GERAL DO TOM**:
                - EXCELLENT: Tom perfeitamente adequado para WhatsApp jurídico - acolhedor, profissional e empático
                - GOOD: Tom apropriado com pequenos ajustes necessários
                - ADEQUATE: Tom neutro, funcionalmente correto mas pode melhorar
                - POOR: Tom inadequado - muito formal, informal ou sem empatia
                - CRITICAL: Tom completamente inadequado - hostil, desrespeitoso ou extremamente inapropriado

                **NÍVEL DE EMPATIA**:
                - EXCELLENT: Demonstra compreensão profunda, reconhece preocupações, linguagem muito acolhedora
                - GOOD: Mostra empatia adequada, reconhece situação do cliente
                - ADEQUATE: Empatia básica presente, mas pode ser mais acolhedor
                - POOR: Pouca empatia, respostas mecânicas ou frias
                - CRITICAL: Sem empatia, respostas que ignoram ou minimizam preocupações do cliente

                **NÍVEL DE PROFISSIONALISMO**:
                - EXCELLENT: Linguagem clara, objetiva, adequada ao contexto jurídico, sem jargão excessivo
                - GOOD: Profissionalismo adequado com linguagem apropriada
                - ADEQUATE: Profissional mas pode ser mais claro ou menos formal
                - POOR: Linguagem inadequada - muito casual ou excessivamente formal
                - CRITICAL: Linguagem completamente inapropriada - gírias, informalidade excessiva ou formalidade arcaica

                **PROBLEMAS A DETECTAR**:
                - **INAPPROPRIATE_TONE**: Linguagem excessivamente formal ("Vossa Excelência", "mui respeitosamente") ou muito informal ("vc", "blz", "kkkk")
                - **MISSING_INFORMATION**: Falta de empatia ("não posso ajudar", "não é possível") sem alternativas
                - **GENERIC_RESPONSE**: Respostas genéricas sem considerar contexto específico

                **DIRETRIZES**:
                - Para WhatsApp: tom profissional MAS acessível (evitar formalidade excessiva)
                - Sempre oferecer alternativas quando algo não é possível
                - Demonstrar empatia em situações delicadas
                - Usar linguagem clara, sem jargão jurídico excessivo
                - Ser conciso mas substantivo

                Para cada problema identificado, forneça:
                - Tipo específico do problema
                - Severidade (LOW/MEDIUM/HIGH/CRITICAL)
                - Evidência textual clara
                - Ação corretiva específica
                - Índices das mensagens problemáticas (baseado na ordem das mensagens de IA)
                """
            ).strip(),
        },
        {
            "role": "user",
            "content": dedent(
                """
                Analise o tom e qualidade da comunicação nas mensagens dos assistentes de IA da conversa:

                {{/memory/LAAS_MESSAGES}}

                Forneça uma análise completa incluindo:
                - Avaliação categórica de tom, empatia e profissionalismo (usando os enums específicos)
                - Problemas específicos identificados com evidências
                - Insights sobre padrões de comunicação
                - Resumo da análise

                Seja específico e actionable nas suas recomendações.
                """
            ).strip(),
        },
    ],
)


def analyze_tone_and_communication(
    memory: AgentMemory,
    header_args: HeaderArgs,
    **kwargs,
) -> ToneAnalysisResult:
    """Analyze messages for tone and communication appropriateness using LLM with memory."""
    from lexter_copilot.services.whatsapp_crew_qa.functions import invoke_qa_analysis_llm

    return invoke_qa_analysis_llm(
        agent=agent,
        memory=memory,
        header_args=header_args,
        result_class=ToneAnalysisResult,
    )

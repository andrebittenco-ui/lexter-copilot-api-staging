"""Function to detect repetitive responses in agent conversations."""

from textwrap import dedent
from typing import List

from langchain_core.tools import tool
from pydantic import Field

from lexter_copilot.memory.base import AgentMemory
from lexter_copilot.schemas.base import BaseModel_, HeaderArgs
from lexter_copilot.schemas.whatsapp import SubAgent
from lexter_copilot.services.whatsapp_crew_qa.schemas import QAIssueSeverity, RepetitionLevel, SimilarityAssessment


class RepetitiveIssueDetection(BaseModel_):
    """Individual repetitive issue detected by LLM."""

    severity: QAIssueSeverity = Field(description="Severity level of the repetitive issue")
    description: str = Field(description="Description of the repetitive pattern")
    evidence: str = Field(description="Specific evidence showing repetitive content")
    suggested_action: str = Field(description="Suggested corrective action")
    affected_message_indices: List[int] = Field(description="Indices of repetitive messages")


class RepetitiveAnalysisResult(BaseModel_, extra="allow"):
    """LLM analysis result for repetitive responses."""

    repetition_level: RepetitionLevel = Field(description="Level of repetitive responses detected")
    similarity_assessment: SimilarityAssessment = Field(description="Assessment of message similarity patterns")
    repetitive_pairs_found: int = Field(description="Number of repetitive message pairs found")
    repetitive_issues: List[RepetitiveIssueDetection] = Field(default_factory=list, description="Detected repetitive issues")
    patterns_detected: List[str] = Field(default_factory=list, description="Common patterns found in messages")
    analysis_summary: str = Field(description="Summary of the repetitive analysis")


@tool(args_schema=RepetitiveAnalysisResult)
def submit_repetitive_analysis(
    repetition_level: RepetitionLevel,
    similarity_assessment: SimilarityAssessment,
    repetitive_pairs_found: int,
    repetitive_issues: List[RepetitiveIssueDetection] = None,
    patterns_detected: List[str] = None,
    analysis_summary: str = "",
    **kwargs,
) -> RepetitiveAnalysisResult:
    """Submit repetitive analysis result."""
    return RepetitiveAnalysisResult(
        repetition_level=repetition_level,
        similarity_assessment=similarity_assessment,
        repetitive_pairs_found=repetitive_pairs_found,
        repetitive_issues=repetitive_issues or [],
        patterns_detected=patterns_detected or [],
        analysis_summary=analysis_summary,
    )


agent = SubAgent(
    name="repetitive_analyzer",
    version="1.0.0",
    model="gpt-4.1",
    max_tokens=8192,
    temperature=0.1,
    tools=[submit_repetitive_analysis],
    tool_choice="required",
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                Você é um especialista em análise de padrões repetitivos em conversas jurídicas via WhatsApp.
                Analise as mensagens dos assistentes de IA usando as categorias específicas:

                **NÍVEL DE REPETIÇÃO**:
                - NONE: Sem repetições problemáticas detectadas
                - LOW: Algumas repetições menores, personalização adequada
                - MODERATE: Repetições evidentes mas controláveis, templates sendo reusados
                - HIGH: Muitas repetições, falta de personalização significativa
                - CRITICAL: Repetições excessivas, respostas idênticas ou quase idênticas frequentes

                **AVALIAÇÃO DE SIMILARIDADE**:
                - DIVERSE: Mensagens bem diversificadas e personalizadas
                - VARIED: Boa variação com alguns padrões esperados
                - SIMILAR: Similaridades evidentes mas aceitáveis
                - REPETITIVE: Padrões repetitivos problemáticos
                - IDENTICAL: Mensagens idênticas ou quase idênticas

                **PADRÕES PROBLEMÁTICOS A DETECTAR**:
                - Uso repetitivo de expressões genéricas
                - Falta de personalização baseada no contexto específico
                - Respostas automáticas sem consideração ao histórico
                - Templates excessivamente reutilizados sem adaptação

                **NÍVEIS DE SEVERIDADE PARA ISSUES**:
                - **CRITICAL**: 3+ mensagens praticamente idênticas
                - **HIGH**: 2+ mensagens muito similares (>90% iguais)
                - **MEDIUM**: Padrões repetitivos evidentes mas controláveis
                - **LOW**: Repetições leves ou esperadas

                **DIRETRIZES DE ANÁLISE**:
                - Compare todas as mensagens de IA entre si
                - Identifique frases que se repetem 2+ vezes
                - Considere o contexto - nem toda repetição é problemática
                - Foque em repetições que indicam falta de personalização
                - Ignore saudações padrão e fechos apropriados

                Para cada problema identificado, forneça:
                - Severidade apropriada
                - Evidência clara das repetições
                - Ação corretiva específica
                - Índices das mensagens afetadas
                """
            ).strip(),
        },
        {
            "role": "user",
            "content": dedent(
                """
                Analise as mensagens dos assistentes de IA para detectar padrões repetitivos na conversa:

                {{/memory/LAAS_MESSAGES}}

                Forneça uma análise completa incluindo:
                - Avaliação categórica do nível de repetição e similaridade (usando os enums específicos)
                - Número de pares repetitivos encontrados
                - Problemas específicos identificados com evidências
                - Padrões comuns detectados
                - Resumo da análise

                Seja específico sobre quais mensagens são repetitivas e por quê.
                """
            ).strip(),
        },
    ],
)


def analyze_repetitive_responses(
    memory: AgentMemory,
    header_args: HeaderArgs,
    **kwargs,
) -> RepetitiveAnalysisResult:
    """Analyze messages for repetitive responses from AI agents using LLM with memory."""
    from lexter_copilot.services.whatsapp_crew_qa.functions import invoke_qa_analysis_llm

    return invoke_qa_analysis_llm(
        agent=agent,
        memory=memory,
        header_args=header_args,
        result_class=RepetitiveAnalysisResult,
    )

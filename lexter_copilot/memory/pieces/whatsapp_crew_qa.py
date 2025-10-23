from typing import List, Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.memory.base import AgentMemory, BaseMemoryPiece, MemoryKey
from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.services.whatsapp_crew_qa import crud as qa_crud
from lexter_copilot.services.whatsapp_crew_qa.functions.detect_inappropriate_tone import ToneAnalysisResult, analyze_tone_and_communication
from lexter_copilot.services.whatsapp_crew_qa.functions.detect_repetitive_responses import RepetitiveAnalysisResult, analyze_repetitive_responses
from lexter_copilot.services.whatsapp_crew_qa.functions.detect_unavailable_services import (
    UnavailableServicesAnalysisResult,
    analyze_unavailable_services,
)

table = get_assistant_table()


class WhatsappCrewQAMemoryPiece(BaseMemoryPiece):
    """
    Memory component that stores WhatsApp Crew QA analysis data.

    This component provides access to individual QA analysis results (tone, repetitive, unavailable services)
    that are stored separately in the database. It uses LAAS_MESSAGES for conversation data.

    It also provides update methods to run new analyses and save the results, similar to ClaimCfgMemoryPiece.
    """

    key: MemoryKey = MemoryKey.WHATSAPP_CREW_QA
    partner_id: str
    claim_id: str
    laas_messages_mem: LaasMessagesMemoryPiece
    _tone_analysis: Optional[dict] = None
    _repetitive_analysis: Optional[dict] = None
    _unavailable_services_analysis: Optional[dict] = None

    @property
    def tone_analysis(self) -> Optional[dict]:
        """Get latest tone analysis, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        return self._tone_analysis

    @property
    def repetitive_analysis(self) -> Optional[dict]:
        """Get latest repetitive analysis, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        return self._repetitive_analysis

    @property
    def unavailable_services_analysis(self) -> Optional[dict]:
        """Get latest unavailable services analysis, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        return self._unavailable_services_analysis

    def load(
        self,
        reload: bool = False,
    ) -> None:
        """Load latest QA analyses for the claim."""
        if self._is_loaded and not reload:
            self._log.debug("Already loaded, skipping WhatsApp Crew QA load")
            return

        self._log.info(f"Loading WhatsApp Crew QA analyses for {self.claim_id} (partner_id: {self.partner_id})")

        try:
            # Load individual analysis results
            self._tone_analysis = qa_crud.get_latest_tone_analysis(table, self.partner_id, self.claim_id)
            self._repetitive_analysis = qa_crud.get_latest_repetitive_analysis(table, self.partner_id, self.claim_id)
            self._unavailable_services_analysis = qa_crud.get_latest_unavailable_services_analysis(table, self.partner_id, self.claim_id)

            if any([self._tone_analysis, self._repetitive_analysis, self._unavailable_services_analysis]):
                self._log.debug("Found QA analyses for the claim")
            else:
                self._log.debug("No previous QA analyses found")
        except Exception as e:
            self._log.warning(f"Error loading QA analyses: {e}")
            self._tone_analysis = None
            self._repetitive_analysis = None
            self._unavailable_services_analysis = None

        self._is_loaded = True
        self._log.debug("WhatsApp Crew QA memory piece loaded successfully")

    def update_tone_analysis(self) -> Optional[ToneAnalysisResult]:
        """Run tone analysis on the claim's conversation and save the result."""
        if not self._is_loaded:
            self._log.debug("WhatsApp Crew QA not loaded, loading now")
            self.load()

        try:
            logger.info(f"Starting tone analysis for claim {self.claim_id}")

            memory = AgentMemory(
                pieces={
                    MemoryKey.LAAS_MESSAGES: self.laas_messages_mem,
                    MemoryKey.WHATSAPP_CREW_QA: self,
                }
            )

            result = analyze_tone_and_communication(memory=memory, header_args=self.header_args)
            qa_crud.update_tone_analysis(table, self.partner_id, self.claim_id, result)

            logger.info(f"Completed tone analysis for claim {self.claim_id}")
            self.load(reload=True)  # Reload to get the updated data
            return result

        except Exception as e:
            logger.error(f"Error during tone analysis for claim {self.claim_id}: {str(e)}")
            return None

    def update_repetitive_analysis(self) -> Optional[RepetitiveAnalysisResult]:
        """Run repetitive responses analysis on the claim's conversation and save the result."""
        if not self._is_loaded:
            self._log.debug("WhatsApp Crew QA not loaded, loading now")
            self.load()

        try:
            logger.info(f"Starting repetitive analysis for claim {self.claim_id}")

            memory = AgentMemory(
                pieces={
                    MemoryKey.LAAS_MESSAGES: self.laas_messages_mem,
                    MemoryKey.WHATSAPP_CREW_QA: self,
                }
            )

            result = analyze_repetitive_responses(memory=memory, header_args=self.header_args)
            qa_crud.update_repetitive_analysis(table, self.partner_id, self.claim_id, result)

            logger.info(f"Completed repetitive analysis for claim {self.claim_id}")
            self.load(reload=True)  # Reload to get the updated data
            return result

        except Exception as e:
            logger.error(f"Error during repetitive analysis for claim {self.claim_id}: {str(e)}")
            return None

    def update_unavailable_services_analysis(self) -> Optional[UnavailableServicesAnalysisResult]:
        """Run unavailable services analysis on the claim's conversation and save the result."""
        if not self._is_loaded:
            self._log.debug("WhatsApp Crew QA not loaded, loading now")
            self.load()

        try:
            logger.info(f"Starting unavailable services analysis for claim {self.claim_id}")

            memory = AgentMemory(
                pieces={
                    MemoryKey.LAAS_MESSAGES: self.laas_messages_mem,
                    MemoryKey.WHATSAPP_CREW_QA: self,
                }
            )

            result = analyze_unavailable_services(memory=memory, header_args=self.header_args)
            qa_crud.update_unavailable_services_analysis(table, self.partner_id, self.claim_id, result)

            logger.info(f"Completed unavailable services analysis for claim {self.claim_id}")
            self.load(reload=True)  # Reload to get the updated data
            return result

        except Exception as e:
            logger.error(f"Error during unavailable services analysis for claim {self.claim_id}: {str(e)}")
            return None

    def update_all_analyses(self) -> dict:
        """Run all QA analyses on the claim's conversation."""
        logger.info(f"Starting all QA analyses for claim {self.claim_id}")

        results = {
            "tone_analysis": self.update_tone_analysis() is not None,
            "repetitive_analysis": self.update_repetitive_analysis() is not None,
            "unavailable_services_analysis": self.update_unavailable_services_analysis() is not None,
        }

        successful_count = sum(results.values())
        logger.info(f"Completed {successful_count}/3 analyses for claim {self.claim_id}")

        return results

    def get_info(self) -> str:
        """Get formatted QA analysis information."""
        if not self._is_loaded:
            self._log.debug("QA analyses not loaded, loading now")
            self.load()

        sections = []

        # Build sections using helper methods
        tone_section = self._build_tone_analysis_section()
        if tone_section:
            sections.append(tone_section)

        repetitive_section = self._build_repetitive_analysis_section()
        if repetitive_section:
            sections.append(repetitive_section)

        unavailable_services_section = self._build_unavailable_services_section()
        if unavailable_services_section:
            sections.append(unavailable_services_section)

        if not sections:
            return "📊 ANÁLISE DE QUALIDADE\n```\nNenhuma análise disponível ainda.\n```"

        return "\n\n".join(sections)

    def get_subfield_info(self, subfield: str) -> str:
        """Get a string representation of a specific subfield of the QA analysis.

        Args:
            subfield: The name of the subfield to retrieve

        Returns:
            Formatted string for the subfield, or empty string if not found
        """
        if not self._is_loaded:
            self._log.debug("QA analyses not loaded, loading now")
            self.load()

        # Map subfield names to their respective builder methods
        subfield_map = {
            "tone_analysis": self._build_tone_analysis_section,
            "repetitive_analysis": self._build_repetitive_analysis_section,
            "unavailable_services": self._build_unavailable_services_section,
        }

        # Get the builder method for this subfield
        builder_method = subfield_map.get(subfield.lower())
        if builder_method:
            return builder_method()

        self._log.warning(f"Unknown subfield '{subfield}' requested for WhatsappCrewQAMemoryPiece")
        return ""

    def get_available_subfields(self) -> List[str]:
        """Get list of available subfields for this memory piece.

        Returns:
            List of subfield names that can be accessed via get_subfield_info
        """
        return ["tone_analysis", "repetitive_analysis", "unavailable_services"]

    def _build_tone_analysis_section(self) -> str:
        """Build the tone analysis section."""
        if not self.tone_analysis:
            return ""

        analysis = self.tone_analysis
        header = "💬 ANÁLISE DE TOM E COMUNICAÇÃO"

        # Helper function to format enum values nicely
        def format_enum_value(value):
            if not value:
                return "N/A"
            # Convert enum value to a more readable format
            enum_map = {"excellent": "EXCELENTE", "good": "BOM", "adequate": "ADEQUADO", "poor": "RUIM", "critical": "CRÍTICO"}
            return enum_map.get(value.lower(), value.upper())

        content_lines = [
            f"- Qualidade do Tom: {format_enum_value(analysis.get('overall_tone_quality'))}",
            f"- Nível de Empatia: {format_enum_value(analysis.get('empathy_level'))}",
            f"- Nível de Profissionalismo: {format_enum_value(analysis.get('professionalism_level'))}",
        ]

        tone_insights = analysis.get("tone_insights", [])
        if tone_insights:
            content_lines.append("- Insights:")
            for insight in tone_insights[:3]:  # Show first 3 insights
                content_lines.append(f"  • {insight}")

        if analysis.get("analysis_summary"):
            content_lines.append(f"- Resumo: {analysis['analysis_summary']}")

        timestamp = analysis.get("timestamp")
        if timestamp:
            if isinstance(timestamp, str):
                content_lines.append(f"- Data da Análise: {timestamp}")
            else:
                content_lines.append(f"- Data da Análise: {timestamp.strftime('%d/%m/%Y %H:%M')}")

        content = "\n".join(content_lines)
        return f"{header}\n```\n{content}\n```"

    def _build_repetitive_analysis_section(self) -> str:
        """Build the repetitive responses analysis section."""
        if not self.repetitive_analysis:
            return ""

        analysis = self.repetitive_analysis
        header = "🔄 ANÁLISE DE RESPOSTAS REPETITIVAS"

        # Helper function to format enum values nicely
        def format_repetition_enum(value):
            if not value:
                return "N/A"
            enum_map = {"none": "NENHUMA", "low": "BAIXA", "moderate": "MODERADA", "high": "ALTA", "critical": "CRÍTICA"}
            return enum_map.get(value.lower(), value.upper())

        def format_similarity_enum(value):
            if not value:
                return "N/A"
            enum_map = {"diverse": "DIVERSIFICADA", "varied": "VARIADA", "similar": "SIMILAR", "repetitive": "REPETITIVA", "identical": "IDÊNTICA"}
            return enum_map.get(value.lower(), value.upper())

        content_lines = [
            f"- Nível de Repetição: {format_repetition_enum(analysis.get('repetition_level'))}",
            f"- Avaliação de Similaridade: {format_similarity_enum(analysis.get('similarity_assessment'))}",
            f"- Pares Repetitivos Encontrados: {analysis.get('repetitive_pairs_found', 0)}",
        ]

        patterns_detected = analysis.get("patterns_detected", [])
        if patterns_detected:
            content_lines.append(f"- Padrões Detectados: {len(patterns_detected)}")
            for pattern in patterns_detected[:3]:  # Show first 3 patterns
                content_lines.append(f"  • {pattern}")

        if analysis.get("analysis_summary"):
            content_lines.append(f"- Resumo: {analysis['analysis_summary']}")

        timestamp = analysis.get("timestamp")
        if timestamp:
            if isinstance(timestamp, str):
                content_lines.append(f"- Data da Análise: {timestamp}")
            else:
                content_lines.append(f"- Data da Análise: {timestamp.strftime('%d/%m/%Y %H:%M')}")

        content = "\n".join(content_lines)
        return f"{header}\n```\n{content}\n```"

    def _build_unavailable_services_section(self) -> str:
        """Build the unavailable services analysis section."""
        if not self.unavailable_services_analysis:
            return ""

        analysis = self.unavailable_services_analysis
        header = "🚫 ANÁLISE DE SERVIÇOS INDISPONÍVEIS"

        # Helper function to format enum values nicely
        def format_severity_enum(value):
            if not value:
                return "N/A"
            enum_map = {"none": "NENHUMA", "low": "BAIXA", "moderate": "MODERADA", "high": "ALTA", "critical": "CRÍTICA"}
            return enum_map.get(value.lower(), value.upper())

        content_lines = [
            f"- Severidade das Menções: {format_severity_enum(analysis.get('service_mention_severity'))}",
            f"- Serviços Indisponíveis Encontrados: {analysis.get('unavailable_services_found', 0)}",
        ]

        services_mentioned = analysis.get("services_mentioned", [])
        if services_mentioned:
            content_lines.append(f"- Serviços Mencionados: {len(services_mentioned)}")
            content_lines.append(f"- Tipos: {', '.join(services_mentioned)}")

        service_categories = analysis.get("service_categories", {})
        if service_categories:
            content_lines.append("- Categorias:")
            for category, count in service_categories.items():
                content_lines.append(f"  • {category}: {count}")

        if analysis.get("analysis_summary"):
            content_lines.append(f"- Resumo: {analysis['analysis_summary']}")

        timestamp = analysis.get("timestamp")
        if timestamp:
            if isinstance(timestamp, str):
                content_lines.append(f"- Data da Análise: {timestamp}")
            else:
                content_lines.append(f"- Data da Análise: {timestamp.strftime('%d/%m/%Y %H:%M')}")

        content = "\n".join(content_lines)
        return f"{header}\n```\n{content}\n```"


if __name__ == "__main__":
    from lexter_copilot.external_services.clients import laas_client
    from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece

    claim_id = "684307550dfad8c3d22f4414"
    claim = laas_client.get_claim(claim_id)
    partner_id = claim.partner_id

    # Create header args for testing
    header_args = HeaderArgs(
        partner_id=partner_id,
        claim_id=claim_id,
    )

    # Initialize memory pieces
    laas_messages_mem = LaasMessagesMemoryPiece(partner_id=partner_id, claim_id=claim_id, header_args=header_args)

    # Initialize WhatsappCrewQAMemoryPiece
    qa_mem = WhatsappCrewQAMemoryPiece(
        partner_id=partner_id,
        claim_id=claim_id,
        header_args=header_args,
        laas_messages_mem=laas_messages_mem,
    )

    # Load and test
    qa_mem.load()
    print(f"Tone analysis loaded: {qa_mem.tone_analysis is not None}")
    print(f"Repetitive analysis loaded: {qa_mem.repetitive_analysis is not None}")
    print(f"Unavailable services analysis loaded: {qa_mem.unavailable_services_analysis is not None}")
    print(qa_mem.get_info())

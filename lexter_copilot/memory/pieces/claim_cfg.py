from typing import List, Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.external_services.google_auth import analyze_audio_preference
from lexter_copilot.external_services.laas_core.schemas.claims import BenefitType, ClaimStage, ClaimType
from lexter_copilot.memory.base import AgentMemory, BaseMemoryPiece, MemoryKey
from lexter_copilot.memory.pieces.claim import ClaimMemoryPiece
from lexter_copilot.memory.pieces.current_date import CurrentDateMemoryPiece
from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece
from lexter_copilot.services.benefits.crud import get_benefit_by_id, get_benefit_stage_by_benefit_and_stage
from lexter_copilot.services.benefits.enums import ConfidenceLevel
from lexter_copilot.services.benefits.schemas import BenefitClassificationItem, MultiBenefitClassificationResult
from lexter_copilot.services.claim_configs import crud as claim_config_crud
from lexter_copilot.services.claim_configs.crud import load_assistant_persona
from lexter_copilot.services.claim_configs.functions.analyze_conversation import ConversationAnalysisResult, analyze_conversation
from lexter_copilot.services.claim_configs.functions.classify_applicant_persona import ApplicantPersonaResult, classify_applicant_persona
from lexter_copilot.services.claim_configs.functions.classify_legal_context import LegalContextResult, classify_legal_context
from lexter_copilot.services.claim_configs.functions.classify_multiple_benefits import classify_multiple_benefits
from lexter_copilot.services.claim_configs.functions.generate_dynamic_status import DynamicStatusResult, generate_dynamic_status
from lexter_copilot.services.claim_configs.schemas import AssistantPersona, ClaimConfigDB, StageStatus
from lexter_copilot.services.partner_configs.schemas import PartnerConfig

table = get_assistant_table()

# =============================================================================
# BENEFIT MAPPING SYSTEM
# =============================================================================
# This module provides mapping between legacy BenefitType/ClaimType enums from
# claims.py and the new benefit IDs from the benefits service YAML files.
#
# Key Features:
# - Smart BPC_LOAS mapping: Uses ClaimType.ELDERLY → bpc_idoso, ClaimType.PCD → bpc_pcd
# - Validation: Ensures all mapped benefit IDs exist in the benefits service
# - Fallback: Backward compatibility for unmapped types
# =============================================================================

# Mapping from legacy BenefitType enum to new benefit IDs
BENEFIT_TYPE_TO_ID_MAP = {
    # BPC_LOAS is handled separately with claim type logic
    BenefitType.AIRLINE_DISPUTE: ["disputa_aerea"],
    BenefitType.RETIREMENT_BY_CONTRIBUTION: ["aposentadoria_tempo"],
    BenefitType.RETIREMENT_BY_AGE: ["aposentadoria_idade"],
    BenefitType.SPECIAL_RETIREMENT: ["aposentadoria_especial"],
    BenefitType.MATERNITY_SALARY: ["auxilio_maternidade"],
    BenefitType.DEATH_PENSION: ["pensao_obito"],
    BenefitType.RECLUSION_AID: [],  # No direct mapping found
    BenefitType.DISABILITY_AID: ["auxilio_doenca"],
    BenefitType.ACCIDENT_AID: ["auxilio_acidente"],
    BenefitType.DISABILITY_RETIREMENT: ["aposentadoria_invalidez"],
    BenefitType.OTHER: [],  # Generic fallback
}

# Special mapping for BPC_LOAS based on claim type
BPC_CLAIM_TYPE_TO_BENEFIT_ID_MAP = {
    ClaimType.ELDERLY: "bpc_idoso",
    ClaimType.PCD: "bpc_pcd",
}


def get_benefit_ids_from_legacy_type(benefit_type: BenefitType, claim_type: Optional[ClaimType] = None) -> List[str]:
    """
    Convert legacy BenefitType enum to new benefit IDs, considering claim type for BPC benefits.

    Args:
        benefit_type: The legacy BenefitType enum value
        claim_type: The ClaimType enum value (used for BPC_LOAS mapping)

    Returns:
        List of benefit IDs that correspond to the legacy type.
        For BPC_LOAS, returns specific benefit based on claim type or general bpc_loas if no claim type.
        For other types, returns the mapped benefit IDs or empty list if no mapping exists.
    """
    # Special handling for BPC_LOAS based on claim type
    if benefit_type == BenefitType.BPC_LOAS:
        if claim_type and claim_type in BPC_CLAIM_TYPE_TO_BENEFIT_ID_MAP:
            return [BPC_CLAIM_TYPE_TO_BENEFIT_ID_MAP[claim_type]]
        else:
            # Fallback: return general bpc_loas if claim type is not specified or unknown
            return ["bpc_loas"]

    # For all other benefit types, use the standard mapping
    return BENEFIT_TYPE_TO_ID_MAP.get(benefit_type, [])


class ClaimCfgMemoryPiece(BaseMemoryPiece):
    """
    Memory component that stores claim configuration.

    This component handles claim configuration data including benefit classifications,
    conversation analysis, legal context, applicant persona, and dynamic status.

    Benefit Mapping:
    ---------------
    This component automatically maps legacy BenefitType enum values from claims
    to the new benefit IDs from the benefits service YAML files:

    - BPC_LOAS + ClaimType.ELDERLY → bpc_idoso
    - BPC_LOAS + ClaimType.PCD → bpc_pcd
    - BPC_LOAS (no claim type) → bpc_loas
    - AIRLINE_DISPUTE → disputa_aerea
    - RETIREMENT_BY_CONTRIBUTION → aposentadoria_tempo
    - RETIREMENT_BY_AGE → aposentadoria_idade
    - SPECIAL_RETIREMENT → aposentadoria_especial
    - MATERNITY_SALARY → auxilio_maternidade
    - DEATH_PENSION → pensao_obito
    - DISABILITY_AID → auxilio_doenca
    - ACCIDENT_AID → auxilio_acidente
    - DISABILITY_RETIREMENT → aposentadoria_invalidez

    Note: BPC_LOAS mapping uses ClaimType for precise benefit identification.
    Other mappings may be empty if no direct equivalent exists.
    """

    key: MemoryKey = MemoryKey.CLAIM_CFG
    partner_id: str
    claim_id: str
    claim_mem: ClaimMemoryPiece
    laas_messages_mem: LaasMessagesMemoryPiece
    partner_config: PartnerConfig
    _claim_config: Optional[ClaimConfigDB] = None

    @property
    def claim_config(self) -> ClaimConfigDB:
        """Get claim config, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        if not self._claim_config:
            raise ValueError("Claim config not loaded")
        return self._claim_config

    @property
    def stage_status(self) -> Optional[StageStatus]:
        """Get stage status from claim config, prioritizing current claim stage"""
        if not self._is_loaded:
            self.load()

        if not self.claim_config.dynamic_status_by_stage:
            return None

        # First, try to get stage status matching current claim stage
        claim_stage = self.claim_mem.claim.stage
        if claim_stage in self.claim_config.dynamic_status_by_stage:
            return self.claim_config.dynamic_status_by_stage[claim_stage]

        # If not found, use the last one by order (highest order value)
        if self.claim_config.dynamic_status_by_stage:
            return max(self.claim_config.dynamic_status_by_stage.values(), key=lambda x: x.order)

        return None

    @property
    def prefers_audio(self) -> bool:
        """Get audio preference from claim config"""
        if not self._is_loaded:
            self.load()
        return self.claim_config.prefers_audio

    @property
    def assistant_persona_data(self) -> Optional[AssistantPersona]:
        """Get assistant persona data from claim config"""
        if not self._is_loaded:
            self.load()

        return load_assistant_persona(self.claim_config.assistant_persona)

    @property
    def should_show_alt_whatsapp_msg(self) -> bool:
        """Determine if alternative WhatsApp message should be shown when:
        - partner_config.alternative_number_msg is not None
        - stage is EM_INSTRUCAO_CASO_ADMINISTRATIVO
        - and no Ask Docs to Client messages exist yet"""
        claim = self.claim_mem.claim
        laas_messages = self.laas_messages_mem.laas_messages

        if not claim or not laas_messages:
            return False
        # Check three required conditions
        is_adm_case_instruction = claim.stage == ClaimStage.ADMINISTRATIVE_CASE_INSTRUCTION.value
        no_docs_requested_yet = len([m for m in laas_messages if m.agent_name == "Ask Docs to Client"]) == 0

        # Return True only if all conditions are met
        return self.partner_config.alternative_number_msg is not None and is_adm_case_instruction and no_docs_requested_yet

    def load(
        self,
        reload: bool = False,
    ) -> None:
        """Load claim config with optional updates for dynamic status and audio preferences."""
        if self._is_loaded and not reload:
            self._log.debug("Already loaded, skipping claim config load")
            return

        self._log.info(f"Loading claim config for {self.claim_id} (partner_id: {self.partner_id})")
        self._claim_config = claim_config_crud.get_or_create_claim_config(table, self.partner_id, self.claim_id)

        self._is_loaded = True
        self._log.debug("Claim config memory piece loaded successfully")

    def update_audio_preference(self) -> Optional[bool]:
        """Analyze laas messages history and update audio preference settings."""
        if not self._is_loaded:
            self._log.debug("Claim config not loaded, loading now")
            self.load()

        # Check if there's sufficient user content for analysis
        if not self._has_sufficient_user_content():
            self._log.info("Insufficient user content for audio preference analysis")
            return None

        prefers_audio = self._check_audio_preference_from_laas_messages()
        if prefers_audio is None:
            return None

        claim_config_crud.update_claim_config(table, self.partner_id, self.claim_id, {"prefers_audio": prefers_audio})
        self.load(reload=True)
        return prefers_audio

    def update_benefit_classification(self) -> Optional[MultiBenefitClassificationResult]:
        """Analyze conversation history and update benefit classifications."""
        if not self._is_loaded:
            self._log.debug("Claim config not loaded, loading now")
            self.load()

        # Check if there's sufficient user content for analysis
        if not self._has_sufficient_user_content():
            self._log.info("Insufficient user content for benefit classification analysis")
            return None

        memory = AgentMemory(pieces={MemoryKey.LAAS_MESSAGES: self.laas_messages_mem, MemoryKey.CLAIM_CFG: self})

        classification_result = classify_multiple_benefits(
            memory=memory,
            header_args=self.header_args,
        )

        claim_config_crud.update_claim_config_benefits(
            table=table,
            partner_id=self.partner_id,
            claim_id=self.claim_id,
            benefit_classifications=classification_result.classifications,
        )

        self._log.info(f"Updated claim config with {len(classification_result.classifications)} benefits")
        self.load(reload=True)
        return classification_result

    def update_conversation_analysis(self) -> Optional[ConversationAnalysisResult]:
        """Analyze conversation history and update conversation analysis."""
        if not self._is_loaded:
            self._log.debug("Claim config not loaded, loading now")
            self.load()

        # Check if there's sufficient user content for analysis
        if not self._has_sufficient_user_content():
            self._log.info("Insufficient user content for conversation analysis")
            return None

        memory = AgentMemory(pieces={MemoryKey.LAAS_MESSAGES: self.laas_messages_mem, MemoryKey.CLAIM_CFG: self})

        analysis_result = analyze_conversation(
            memory=memory,
            header_args=self.header_args,
        )

        claim_config_crud.update_claim_config_conversation_analysis(
            table=table,
            partner_id=self.partner_id,
            claim_id=self.claim_id,
            conversation_analysis=analysis_result,
        )

        self._log.info(f"Updated claim config with conversation analysis: {analysis_result}")
        self.load(reload=True)
        return analysis_result

    def update_legal_context_classification(self) -> Optional[LegalContextResult]:
        """Analyze conversation history and update legal context classification."""
        if not self._is_loaded:
            self._log.debug("Claim config not loaded, loading now")
            self.load()

        # Check if there's sufficient user content for analysis
        if not self._has_sufficient_user_content():
            self._log.info("Insufficient user content for legal context classification")
            return None

        memory = AgentMemory(pieces={MemoryKey.LAAS_MESSAGES: self.laas_messages_mem, MemoryKey.CLAIM_CFG: self})

        legal_context_result = classify_legal_context(
            memory=memory,
            header_args=self.header_args,
        )

        claim_config_crud.update_claim_config_legal_context(
            table=table,
            partner_id=self.partner_id,
            claim_id=self.claim_id,
            legal_context=legal_context_result,
        )

        self._log.info(f"Updated claim config with legal context classification: {legal_context_result}")
        self.load(reload=True)
        return legal_context_result

    def update_applicant_persona_classification(self) -> Optional[ApplicantPersonaResult]:
        """Analyze conversation history and update applicant persona classification."""
        if not self._is_loaded:
            self._log.debug("Claim config not loaded, loading now")
            self.load()

        # Check if there's sufficient user content for analysis
        if not self._has_sufficient_user_content():
            self._log.info("Insufficient user content for applicant persona classification")
            return None

        memory = AgentMemory(pieces={MemoryKey.LAAS_MESSAGES: self.laas_messages_mem, MemoryKey.CLAIM_CFG: self})

        persona_result = classify_applicant_persona(
            memory=memory,
            header_args=self.header_args,
        )

        claim_config_crud.update_claim_config_applicant_persona(
            table=table,
            partner_id=self.partner_id,
            claim_id=self.claim_id,
            applicant_persona=persona_result,
        )

        self._log.info(f"Updated claim config with applicant persona classification: {persona_result}")
        self.load(reload=True)
        return persona_result

    def update_dynamic_status(self) -> Optional[DynamicStatusResult]:
        """Analyze conversation history and update dynamic status for a specific stage."""
        if not self._is_loaded:
            self._log.debug("Claim config not loaded, loading now")
            self.load()

        # Check if there's sufficient user content for analysis
        if not self._has_sufficient_user_content():
            self._log.info("Insufficient user content for dynamic status analysis")
            return None

        self._ensure_benefit_classifications_populated()
        if not self._get_high_confidence_classifications():
            self._log.warning("No high confidence benefit classifications found, skipping dynamic status update")
            return None

        # Create current date memory piece
        current_date_mem = CurrentDateMemoryPiece(
            partner_id=self.partner_id,
            claim_id=self.claim_id,
            header_args=self.header_args,
        )

        memory = AgentMemory(
            pieces={
                MemoryKey.LAAS_MESSAGES: self.laas_messages_mem,
                MemoryKey.CLAIM_CFG: self,
                MemoryKey.CURRENT_DATE: current_date_mem,
            }
        )

        dynamic_status_result = generate_dynamic_status(
            memory=memory,
            header_args=self.header_args,
        )

        if dynamic_status_result:
            # Update the stage status using the existing function
            stage_status = StageStatus(
                stage=self.claim_mem.claim.stage,
                content=dynamic_status_result.content,
            )

            claim_config_crud.update_claim_config_dynamic_status(
                table=table,
                partner_id=self.partner_id,
                claim_id=self.claim_id,
                stage_status=stage_status,
            )

            self._log.info(f"Updated dynamic status for stage {self.claim_mem.claim.stage}: {stage_status.content[:100]}...")
            self.load(reload=True)

        return dynamic_status_result

    def update_assistant_persona(self, persona_id: str) -> bool:
        """
        Update the assistant persona for this claim.

        Args:
            persona_id: The ID of the persona to assign

        Returns:
            True if update was successful, False otherwise
        """
        if not self._is_loaded:
            self.load()

        # Update in database using CRUD function
        try:
            claim_config_crud.update_claim_config_assistant_persona(table, self.partner_id, self.claim_id, persona_id)
            self.load(reload=True)
            logger.info(f"Updated assistant persona to {persona_id} for claim {self.claim_id}")
            return True
        except Exception as e:
            logger.error(f"Error updating assistant persona: {e}")
            return False

    def _has_sufficient_user_content(self, min_messages: int = 2, min_total_chars: int = 100) -> bool:
        """
        Check if there's sufficient user content for analysis.

        This method validates that there's enough user interaction data to perform
        meaningful analysis operations like benefit classification, conversation analysis,
        legal context classification, and applicant persona classification.

        Args:
            min_messages: Minimum number of user messages required (default: 2)
            min_total_chars: Minimum total characters from user messages content (default: 100)
                           Content includes both body and transcription combined

        Returns:
            True if there's sufficient content for analysis, False otherwise
        """
        if cfg.STAGE == "staging":
            return True

        if not self.laas_messages_mem._is_loaded:
            self.laas_messages_mem.load()

        user_messages = [msg for msg in self.laas_messages_mem.laas_messages if msg.role == "user"]

        if len(user_messages) < min_messages:
            self._log.debug(f"Insufficient user messages for analysis: {len(user_messages)} < {min_messages}")
            return False

        total_content_length = sum(len(msg.content) for msg in user_messages)

        if total_content_length < min_total_chars:
            self._log.debug(f"Insufficient user content for analysis: {total_content_length} chars < {min_total_chars}")
            return False

        self._log.debug(f"Sufficient content for analysis: {len(user_messages)} messages, {total_content_length} chars")
        return True

    def get_info(self, update_audio_preference: bool = True) -> str:
        """Get formatted claim configuration information including benefits with confidence levels and reasoning."""
        if not self._is_loaded:
            self._log.debug("Claim config not loaded, loading now")
            self.load()

        sections = []

        # Build sections using helper methods
        benefit_section = self._build_benefit_section()
        if benefit_section:
            sections.append(benefit_section)

        benefit_stage_sections = self._build_benefit_stage_sections()
        if benefit_stage_sections:
            sections.append(benefit_stage_sections)

        conversation_section = self._build_conversation_analysis_section()
        if conversation_section:
            sections.append(conversation_section)

        legal_context_section = self._build_legal_context_section()
        if legal_context_section:
            sections.append(legal_context_section)

        persona_section = self._build_applicant_persona_section()
        if persona_section:
            sections.append(persona_section)

        active_assistant_persona_section = self._build_active_assistant_persona_section()
        if active_assistant_persona_section:
            sections.append(active_assistant_persona_section)

        status_section = self._build_status_section()
        if status_section:
            sections.append(status_section)

        audio_section = self._build_audio_section(update_audio_preference)
        if audio_section:
            sections.append(audio_section)

        whatsapp_section = self._build_whatsapp_section()
        if whatsapp_section:
            sections.append(whatsapp_section)

        return "\n\n".join(sections)

    def get_subfield_info(self, subfield: str) -> str:
        """Get a string representation of a specific subfield of the claim config.

        Args:
            subfield: The name of the subfield to retrieve

        Returns:
            Formatted string for the subfield, or empty string if not found
        """
        if not self._is_loaded:
            self._log.debug("Claim config not loaded, loading now")
            self.load()

        # Map subfield names to their respective builder methods
        subfield_map = {
            "benefit_classifications": self._build_benefit_section,
            "benefit_stages": self._build_benefit_stage_sections,
            "conversation_analysis": self._build_conversation_analysis_section,
            "legal_context_classification": self._build_legal_context_section,
            "applicant_persona_classification": self._build_applicant_persona_section,
            "assistant_persona": self._build_active_assistant_persona_section,
            "status": self._build_status_section,
            "audio_instructions": self._build_audio_section,
            "whatsapp_alternative": self._build_whatsapp_section,
        }

        # Get the builder method for this subfield
        builder_method = subfield_map.get(subfield.lower())
        if builder_method:
            if subfield.lower() in ["audio_instructions", "audio"]:
                # Audio section requires the update_audio_preference parameter
                return builder_method(True)
            else:
                return builder_method()

        self._log.warning(f"Unknown subfield '{subfield}' requested for ClaimCfgMemoryPiece")
        return ""

    def get_available_subfields(self) -> List[str]:
        """Get list of available subfields for this memory piece.

        Returns:
            List of subfield names that can be accessed via get_subfield_info
        """
        return [
            "benefit_classifications",
            "benefit_stages",
            "conversation_analysis",
            "legal_context_classification",
            "applicant_persona_classification",
            "assistant_persona",
            "status",
            "audio_instructions",
            "whatsapp_alternative",
        ]

    def _build_benefit_section(self) -> str:
        """Build the benefits identification section with enhanced formatting."""
        self._ensure_benefit_classifications_populated()
        if not self.claim_config.benefit_classifications:
            return ""

        # Header with count
        num_benefits = len(self.claim_config.benefit_classifications)
        header = f"🎯 BENEFÍCIOS IDENTIFICADOS ({num_benefits} encontrado{'s' if num_benefits > 1 else ''})"

        content_lines = []
        for i, classification in enumerate(self.claim_config.benefit_classifications, 1):
            benefit = get_benefit_by_id(classification.benefit_id)
            if benefit:
                confidence_display = classification.confidence.value.upper()

                # Build benefit entry
                benefit_lines = [
                    f"- Nome: {benefit.name}",
                    f"- Categoria: {benefit.category.value.title()}",
                    f"- Descrição: {benefit.description}",
                    f"- Nível de Confiança: {confidence_display}",
                    f"- Justificativa: {classification.reasoning}",
                    "",  # Empty line between benefits
                ]
                content_lines.extend(benefit_lines)

        # Remove last empty line
        if content_lines and content_lines[-1] == "":
            content_lines.pop()

        content = "\n".join(content_lines)
        return f"{header}\n```\n{content}\n```"

    def _build_benefit_stage_sections(self) -> str:
        """Build the benefit stage sections with enhanced formatting, for all high confidence classifications."""
        self._ensure_benefit_classifications_populated()
        if not self.claim_config.benefit_classifications:
            return ""

        high_confidence_classifications = self._get_high_confidence_classifications()
        if not high_confidence_classifications:
            return ""

        claim_stage = self.claim_mem.claim.stage
        sections = []

        for i, classification in enumerate(high_confidence_classifications, 1):
            section = self._build_single_benefit_stage_section(classification, claim_stage, i, len(high_confidence_classifications))
            if section:
                sections.append(section)

        return "\n\n".join(sections)

    def _get_high_confidence_classifications(self):
        """Get all benefit classifications with HIGH confidence level."""
        return [c for c in self.claim_config.benefit_classifications if c.confidence == ConfidenceLevel.HIGH]

    def _ensure_benefit_classifications_populated(self):
        """Ensure benefit_classifications is populated, creating from legacy data if needed."""
        if not self.claim_config.benefit_classifications:
            if self.claim_mem.claim.benefit:
                # Convert legacy BenefitType to new benefit IDs, considering claim type for BPC benefits
                benefit_ids = get_benefit_ids_from_legacy_type(self.claim_mem.claim.benefit, self.claim_mem.claim.type)
                self.claim_config.benefit_classifications = []

                # Create classifications for each mapped benefit ID
                for benefit_id in benefit_ids:
                    # Verify the benefit exists in the system
                    if get_benefit_by_id(benefit_id):
                        # Create more specific reasoning based on whether claim type was used
                        if self.claim_mem.claim.benefit == BenefitType.BPC_LOAS and self.claim_mem.claim.type:
                            reasoning = f"Mapped from BPC_LOAS with claim type {self.claim_mem.claim.type.value} to {benefit_id}"
                        else:
                            reasoning = f"Automatically mapped from legacy benefit type: {self.claim_mem.claim.benefit.value}"

                        self.claim_config.benefit_classifications.append(
                            BenefitClassificationItem(
                                benefit_id=benefit_id,
                                confidence=ConfidenceLevel.HIGH,
                                reasoning=reasoning,
                            )
                        )

                # If no valid benefit IDs were found, still create a classification with the original benefit type
                # This ensures backward compatibility
                if not self.claim_config.benefit_classifications:
                    self.claim_config.benefit_classifications = [
                        BenefitClassificationItem(
                            benefit_id=self.claim_mem.claim.benefit.value,
                            confidence=ConfidenceLevel.HIGH,
                            reasoning=f"Legacy benefit type with no mapping: {self.claim_mem.claim.benefit.value}",
                        )
                    ]

    def _build_single_benefit_stage_section(self, classification, claim_stage, index, total_count) -> str:
        """Build a single benefit stage section for one classification."""
        benefit_stage = get_benefit_stage_by_benefit_and_stage(classification.benefit_id, claim_stage)
        if not benefit_stage:
            return ""

        benefit = get_benefit_by_id(classification.benefit_id)
        benefit_name = benefit.name if benefit else classification.benefit_id

        # Build header
        if total_count > 1:
            header = f"📋 ROTEIRO ATUAL {index} - {benefit_name.upper()}"
        else:
            header = f"📋 ROTEIRO ATUAL - {benefit_name.upper()}"

        # Build content
        content_lines = self._build_benefit_stage_content(benefit_stage, benefit_name)

        content = "\n".join(content_lines)
        return f"{header}\n```\n{content}\n```"

    def _build_benefit_stage_content(self, benefit_stage, benefit_name: str) -> List[str]:
        """Build the content lines for a benefit stage section."""
        content_lines = [
            f"- Benefício: {benefit_name}",
            f"- Estágio: {benefit_stage.stage}",
            f"- ID da Etapa: {benefit_stage.id}",
        ]

        if benefit_stage.next_benefit_stage_id:
            content_lines.append(f"- Próxima Etapa: {benefit_stage.next_benefit_stage_id}")

        if benefit_stage.guideline:
            content_lines.append(f"\n📖 DIRETRIZES:\n{benefit_stage.guideline}")

        # Add initial required tasks
        if benefit_stage.initial_required_tasks:
            content_lines.append(f"\n✅ TAREFAS INICIAIS REQUERIDAS ({len(benefit_stage.initial_required_tasks)}):")
            for j, task in enumerate(benefit_stage.initial_required_tasks, 1):
                task_lines = [
                    f"\n{j}. {task.title}",
                    f"   - Descrição: {task.description}",
                    f"   - Prioridade: {task.priority}",
                ]
                if task.due_date_config:
                    due_config = task.due_date_config
                    task_lines.append(
                        f"   - Vencimento: {due_config.business_days_from_now} dias úteis às "
                        f"{due_config.time_of_day[0]:02d}:{due_config.time_of_day[1]:02d} "
                        f"({due_config.time_zone})"
                    )
                content_lines.extend(task_lines)

        return content_lines

    def _build_conversation_analysis_section(self) -> str:
        """Build the conversation analysis section with enhanced formatting."""
        if not self.claim_config.conversation_analysis:
            return ""

        conversation = self.claim_config.conversation_analysis
        header = "💬 ANÁLISE DA CONVERSA"

        content_lines = [
            f"- Qualidade da Conversa: {conversation.conversation_quality.value.upper()}",
            f"- Nível de Engajamento: {conversation.engagement_level.value.upper()}",
        ]

        if conversation.context_analysis:
            content_lines.append(f"- Análise de Contexto: {conversation.context_analysis}")
        if conversation.engagement_indicators:
            content_lines.append(f"- Indicadores de Engajamento: {', '.join(conversation.engagement_indicators)}")
        if conversation.conversation_insights:
            content_lines.append(f"- Insights da Conversa: {', '.join(conversation.conversation_insights)}")

        content = "\n".join(content_lines)
        return f"{header}\n```\n{content}\n```"

    def _build_legal_context_section(self) -> str:
        """Build the legal context classification section with enhanced formatting."""
        if not self.claim_config.legal_context_classification:
            return ""

        legal_context = self.claim_config.legal_context_classification
        header = "⚖️ CONTEXTO JURÍDICO DO REQUERENTE"

        content_lines = [
            f"- Experiência Jurídica: {legal_context.legal_experience.value.upper()}",
            f"- Nível de Urgência: {legal_context.urgency_level.value.upper()}",
            f"- Nível de Confiança: {legal_context.confidence_level.value.upper()}",
            f"- Prontidão para Processo: {legal_context.process_readiness.value.upper()}",
            f"- Nível de Expectativas: {legal_context.expectation_level.value.upper()}",
        ]

        if legal_context.reasoning:
            content_lines.append(f"- Justificativa: {legal_context.reasoning}")

        content = "\n".join(content_lines)
        return f"{header}\n```\n{content}\n```"

    def _build_applicant_persona_section(self) -> str:
        """Build the applicant persona section with enhanced formatting."""
        if not self.claim_config.applicant_persona_classification:
            return ""

        persona = self.claim_config.applicant_persona_classification
        header = "👤 PERFIL DO REQUERENTE"

        content_lines = [
            f"- Faixa Etária: {persona.age_profile.value.upper()}",
            f"- Nível de Educação: {persona.education_level.value.upper()}",
            f"- Conforto com Tecnologia: {persona.technology_comfort.value.upper()}",
            f"- Status de Representação: {persona.representative_status.value.upper()}",
            f"- Contexto Socioeconômico: {persona.socioeconomic_context.value.upper()}",
        ]

        if persona.reasoning:
            content_lines.append(f"- Justificativa: {persona.reasoning}")

        content = "\n".join(content_lines)
        return f"{header}\n```\n{content}\n```"

    def _build_active_assistant_persona_section(self) -> str:
        """Build the active assistant persona section with enhanced formatting."""
        persona = self.assistant_persona_data
        if not persona:
            return ""

        header = "🤖 PERSONA DO ASSISTENTE"
        persona_header = f"🎭 VOCÊ É: {persona.name.upper()}"
        desc = f"📝 {persona.description}"
        behavior = ""
        if persona.behavior_instructions:
            behavior = f"\n📋 INSTRUÇÕES DE COMPORTAMENTO:\n{persona.behavior_instructions}"

        formatted_content = f"{persona_header}\n{desc}{behavior}"
        return f"{header}\n```\n{formatted_content}\n```"

    def _build_status_section(self) -> str:
        """Build the status section with enhanced formatting."""
        if not self.stage_status:
            return ""

        header = "📍 STATUS ATUAL"
        content_lines = [f"- Estágio: {self.stage_status.stage}", f"- Conteúdo: {self.stage_status.content}"]

        content = "\n".join(content_lines)
        return f"{header}\n```\n{content}\n```"

    def _build_audio_section(self, update_audio_preference: bool) -> str:
        """Build the audio instructions section with enhanced formatting."""
        if not (self.claim_config.prefers_audio and update_audio_preference):
            return ""

        header = "🔊 INSTRUÇÕES DE ÁUDIO"
        content_lines = [
            "- Use linguagem natural e conversacional, como se estivesse falando diretamente com o cliente",
            "- Inclua pausas naturais (vírgulas, pontos) para melhor compreensão",
            "- Evite termos técnicos complexos sem explicação",
            "- Use palavras de transição como 'bem', 'então', 'certo' para soar mais natural",
            "- Mantenha frases curtas e diretas para facilitar a compreensão",
        ]

        content = "\n".join(content_lines)
        return f"{header}\n```\n{content}\n```"

    def _build_whatsapp_section(self) -> str:
        """Build the alternative WhatsApp section with enhanced formatting."""
        if not self.should_show_alt_whatsapp_msg:
            return ""

        header = "📱 MENSAGEM ALTERNATIVA WHATSAPP"
        content = f"- {self.partner_config.alternative_number_msg}"

        return f"{header}\n```\n{content}\n```"

    def _check_audio_preference_from_laas_messages(self) -> Optional[bool]:
        """Determine if user prefers audio based on last 10 user messages in laas messages history."""
        # laas_messages property will automatically load if needed
        if not self.laas_messages_mem.last_user_messages:
            self._log.warning("No user messages found in laas messages history for audio preference analysis")
            return None

        recent_laas_messages_str = self.laas_messages_mem.get_info(last_n_messages=10)
        logger.debug("Analyzing audio preferences based on recent conversation")
        prefers_audio = analyze_audio_preference(recent_laas_messages_str, self.header_args)
        return prefers_audio


if __name__ == "__main__":
    from lexter_copilot.core.database import get_assistant_table
    from lexter_copilot.external_services.clients import laas_client
    from lexter_copilot.memory.pieces.claim import ClaimMemoryPiece
    from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece
    from lexter_copilot.memory.pieces.partner_config import PartnerConfigMemoryPiece
    from lexter_copilot.schemas.base import HeaderArgs

    table = get_assistant_table()

    claim_id = "684307550dfad8c3d22f4414"
    claim = laas_client.get_claim(claim_id)
    partner_id = claim.partner_id

    # Create header args for testing
    header_args = HeaderArgs(
        partner_id=partner_id,
        claim_id=claim_id,
    )

    # Initialize memory pieces
    claim_mem = ClaimMemoryPiece(partner_id=partner_id, claim_id=claim_id, header_args=header_args)

    laas_messages_mem = LaasMessagesMemoryPiece(partner_id=partner_id, claim_id=claim_id, header_args=header_args)

    partner_config_mem = PartnerConfigMemoryPiece(partner_id=partner_id, claim_id=claim_id, header_args=header_args)

    # Initialize ClaimCfgMemoryPiece
    claim_cfg_mem = ClaimCfgMemoryPiece(
        partner_id=partner_id,
        claim_id=claim_id,
        header_args=header_args,
        claim_mem=claim_mem,
        laas_messages_mem=laas_messages_mem,
        partner_config=partner_config_mem.partner_config,
    )

    # Load and test
    claim_cfg_mem.load()
    print(f"Claim config loaded successfully: {claim_cfg_mem.claim_config}")
    print(f"Current agent: {claim_cfg_mem.claim_config.current_agent_name}")

    # Print assistant persona
    print(f"Assistant persona: {claim_cfg_mem.claim_config.assistant_persona}")

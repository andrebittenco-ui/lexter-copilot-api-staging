"""Simulador principal de conversas."""
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

from lexter_copilot.agents.communication.laas_whatsapp_internal import utils
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew import CrewManager
from lexter_copilot.agents.communication.laas_whatsapp_internal.reset_claim import reset_claim
from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import ClaimStage
from lexter_copilot.external_services.laas_core.schemas.conversations import MessageType
from lexter_copilot.memory import pieces as mem_pieces
from lexter_copilot.memory.base import AgentMemory, MemoryKey
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.skills import ProcessSkillInput
from lexter_copilot.schemas.whatsapp import LaasWhatsappInternalAgentInput
from lexter_copilot.services.chat_simulation.schemas import ConversationTurn, SimulationConfig, SimulationResult
from lexter_copilot.services.chat_simulation.user_agent import generate_initial_user_message, generate_user_response
from lexter_copilot.services.claim_report.schemas import ReportConfig
from lexter_copilot.services.claim_report.service import ClaimReportGenerator, save_report_to_file
from lexter_copilot.services.partner_configs.crud import get_partner_config


class ChatSimulator:
    """Simulador de conversas entre agente AI e usuário simulado."""

    def __init__(self):
        """Inicializa o simulador."""
        self.results_dir = Path("data/chat_simulations")
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.simulation_dir: Optional[Path] = None
        self.header_args: Optional[HeaderArgs] = None

    def simulate_conversation(self, config: SimulationConfig) -> SimulationResult:
        """Execute a complete conversation simulation."""
        result = SimulationResult(config=config)

        try:
            logger.info(f"🎯 Iniciando simulação de conversa para claim {config.claim_id}")

            # Setup inicial
            self._setup_simulation(config)
            self._create_simulation_directory(result.simulation_id)
            self.header_args = self._create_header_args(config)

            # Initialize memory and generate initial message
            memory = self._initialize_memory(config)
            current_user_message = config.initial_user_message or generate_initial_user_message(config.user_agent, self.header_args, memory)

            # Main conversation loop
            logger.info(f"🔄 Iniciando loop de conversa - Máximo {config.max_turns} turnos")
            # turn_num = 1
            for turn_num in range(1, config.max_turns + 1):
                logger.info(f"🔄 Turno {turn_num}/{config.max_turns}")

                turn = self._execute_conversation_turn(turn_num, current_user_message, config)
                result.add_turn(turn)

                # Export turn data
                self._export_turn_data(turn, turn_num)

                # Check if conversation should continue
                if not turn.success or self._should_end_conversation(config.claim_id):
                    logger.info(f"🛑 Encerrando conversa no turno {turn_num} - Sucesso: {turn.success}")
                    break

                # Generate next user message and refresh memory
                memory = self._initialize_memory(config)
                current_user_message = generate_user_response(config.user_agent, self.header_args, memory)

                # Delay between messages
                if config.simulation_speed > 0:
                    delay = 2.0 / config.simulation_speed
                    time.sleep(delay)

            result.finalize(success=True)
            logger.info(f"🎉 Simulação concluída: {result.summary}")

        except Exception as e:
            error_msg = f"Erro geral na simulação: {e}"
            logger.error(f"💥 {error_msg}")
            result.finalize(success=False, error=error_msg)

        # Save results if configured
        if config.save_results:
            self._save_simulation_result(result)

        return result

    def _create_header_args(self, config: SimulationConfig) -> HeaderArgs:
        """Create header args for LLM calls."""
        try:
            claim = laas_client.get_claim(config.claim_id)
            partner_config = get_partner_config(claim.partner_id)

            return HeaderArgs(
                partner_id=claim.partner_id,
                claim_id=config.claim_id,
                company_name=partner_config.name,
                lexter_origin="chat_simulation",
                session_id=uuid4().hex,
                request_id=uuid4().hex,
                product="LAAS",
                source="chat_simulation",
            )
        except Exception as e:
            logger.error(f"❌ Erro ao criar header args para claim {config.claim_id}: {e}")
            raise

    def _initialize_memory(self, config: SimulationConfig) -> AgentMemory:
        """Initialize memory system with all necessary pieces."""
        try:
            claim = laas_client.get_claim(config.claim_id)
            partner_config = get_partner_config(claim.partner_id)

            # Common parameters for all memory pieces
            common_params = {
                "partner_id": claim.partner_id,
                "claim_id": config.claim_id,
                "execution_timestamp": datetime.now().timestamp(),
                "header_args": self.header_args,
            }

            # Initialize core memory pieces
            claim_mem = mem_pieces.ClaimMemoryPiece.model_validate(common_params)
            laas_messages_mem = mem_pieces.LaasMessagesMemoryPiece.model_validate(common_params)
            partner_config_mem = mem_pieces.PartnerConfigMemoryPiece(**common_params)

            claim_cfg_mem = mem_pieces.ClaimCfgMemoryPiece(
                **common_params,
                claim_mem=claim_mem,
                laas_messages_mem=laas_messages_mem,
                partner_config=partner_config,
            )

            requester_info_mem = mem_pieces.RequesterInfoMemoryPiece.model_validate(common_params)

            # Extract company info
            company_info = utils.extract_company_info(self.header_args)
            if partner_config:
                company_info.update({"FAQ": partner_config.partner_info})

            company_info_mem = mem_pieces.DictMemoryPiece(
                **common_params,
                key=MemoryKey.COMPANY_INFO,
                info_header="DADOS DO ESCRITORIO_DE_ADVOCACIA",
                data=company_info,
            )

            current_date_mem = mem_pieces.CurrentDateMemoryPiece.model_validate(common_params)
            tasks_mem = mem_pieces.TasksMemoryPiece.model_validate(common_params)
            notes_mem = mem_pieces.NotesMemoryPiece.model_validate(common_params)

            # Create memory object with all pieces
            memory = AgentMemory(
                pieces={
                    mem_piece.key: mem_piece
                    for mem_piece in [
                        claim_mem,
                        laas_messages_mem,
                        requester_info_mem,
                        claim_cfg_mem,
                        partner_config_mem,
                        company_info_mem,
                        current_date_mem,
                        tasks_mem,
                        notes_mem,
                    ]
                }
            )

            logger.debug(f"✅ Memória inicializada com {len(memory.pieces)} pieces")
            return memory

        except Exception as e:
            logger.error(f"❌ Erro ao inicializar memória para claim {config.claim_id}: {e}")
            raise

    def _capture_turn_data(self, memory: AgentMemory) -> Dict[str, Any]:
        """Capture essential data snapshots from agent memory for the current turn.

        We only capture ClaimConfig and Claim as snapshots since:
        - Messages and step operations can be fetched directly using message_id
        - Tasks and notes don't need turn-by-turn snapshots for analysis
        """
        turn_data = {}

        try:
            # Capture claim data snapshot
            claim_piece = memory.get_piece(MemoryKey.CLAIM)
            if claim_piece and hasattr(claim_piece, "_claim") and claim_piece._claim:
                turn_data["claim"] = claim_piece._claim

            # Capture claim config snapshot
            config_piece = memory.get_piece(MemoryKey.CLAIM_CFG)
            if config_piece and hasattr(config_piece, "_claim_config") and config_piece._claim_config:
                turn_data["claim_config"] = config_piece._claim_config

        except Exception as e:
            logger.warning(f"⚠️ Error capturing turn data: {e}")

        return turn_data

    def _execute_conversation_turn(self, turn_num: int, user_message: str, config: SimulationConfig) -> ConversationTurn:
        """Execute a single conversation turn."""
        turn_start = time.time()
        turn_start_time = datetime.now()
        turn = ConversationTurn(turn_number=turn_num, user_message=user_message, timestamp=turn_start_time)

        try:
            # Capture claim stage before the turn
            claim_before = laas_client.get_claim(config.claim_id)
            turn.claim_stage_before = claim_before.stage

            # Send user message
            self._send_user_message(config.claim_id, user_message)

            # Execute agent skill_predict
            skill_input = self._prepare_skill_input()
            agent = CrewManager(skill_input).select_crew()

            logger.info(f"🤖 Executando agente: {agent.__class__.__name__}")
            agent.skill_predict(skill_input)

            # Capture claim stage after the turn
            claim_after = laas_client.get_claim(config.claim_id)
            turn.claim_stage_after = claim_after.stage

            # Capture turn data from memory (simple approach - refresh memory to get latest state)
            turn_data = self._capture_turn_data(agent.memory)

            # Set the captured data directly on the turn (only snapshots we need)
            turn.claim = turn_data.get("claim")
            turn.claim_config = turn_data.get("claim_config")

        except Exception as e:
            turn.success = False
            turn.error = str(e)
            logger.error(f"❌ Erro no turno {turn_num}: {e}")

        turn.duration_seconds = time.time() - turn_start
        return turn

    def _setup_simulation(self, config: SimulationConfig) -> None:
        """Configura o ambiente para a simulação."""
        try:
            # Criar claim automaticamente se necessário
            should_create_claim = config.should_create_claim()
            if should_create_claim:
                logger.info(f"🔨 Criando claim automaticamente para partner {config.partner_id} e channel {config.partner_channel_id}")
                created_claim = self._create_simulation_claim(config)
                config.claim_id = created_claim.id
                logger.info(f"✅ Claim criado: {config.claim_id}")

            # Validar que temos um claim_id
            if not config.claim_id:
                raise ValueError("claim_id é obrigatório. Forneça claim_id ou configure auto_create_claim=True com partner_id e partner_channel_id.")

            # Resetar claim se configurado e se não criamos um claim
            if config.reset_claim and not should_create_claim:
                claim = laas_client.get_claim(config.claim_id)
                logger.info(f"🔄 Resetando claim {config.claim_id}")
                laas_client.reset_claim(config.claim_id)
                reset_success = reset_claim(claim.partner_id, config.claim_id)
                if reset_success:
                    logger.info("✅ Claim resetado com sucesso")
                else:
                    logger.warning("⚠️ Falha no reset local do claim")

        except Exception as e:
            logger.error(f"❌ Erro no setup da simulação: {e}")
            raise

    def _create_simulation_claim(self, config: SimulationConfig):
        """Cria um claim automaticamente para a simulação."""
        requester_name = config.requester_name or "João da Silva"
        logger.info(f"📋 Criando claim para: {requester_name}")

        claim = laas_client.create_claim(
            partner_id=config.partner_id,
            partner_channel_id=config.partner_channel_id,
            requester_external_id=f"sim_{uuid4().hex[:8]}",
            requester_name=requester_name,
            requester_phone=config.requester_phone,
            claim_type=config.claim_type,
            benefit=config.benefit_type,
        )

        logger.info(f"✅ Claim criado: {claim.id} para {requester_name}")
        return claim

    def _send_user_message(self, claim_id: str, message: str) -> None:
        """Envia mensagem do usuário simulado via API do LAAS."""
        logger.info(f"👤 Usuário: {message}")

        try:
            laas_client.simulate_requester_message(
                claim_id=claim_id,
                body=message,
                type=MessageType.TEXT,
            )
            time.sleep(1.0)  # Small delay for message processing

        except Exception as e:
            logger.error(f"❌ Erro ao enviar mensagem para claim {claim_id}: {e}")
            raise

    def _prepare_skill_input(self) -> ProcessSkillInput:
        """Prepara o input para o skill_predict do agente."""
        input_data = LaasWhatsappInternalAgentInput(
            claim_id=self.header_args.claim_id,
            additional_messages=[],
        )

        self.header_args.request_id = uuid4().hex
        return ProcessSkillInput(
            skill_id="laas_whatsapp_chat",
            payload=input_data.model_dump(exclude_none=True),
            header_args=self.header_args,
        )

    def _should_end_conversation(self, claim_id: str) -> bool:
        """Check if conversation should end based on claim status."""
        try:
            claim = laas_client.get_claim(claim_id)

            # End conversation if AI is disabled or claim is abandoned
            if not claim.ai_enabled or claim.stage == ClaimStage.ABANDONED:
                logger.info("🛑 Conversation ending: AI disabled or claim abandoned")
                return True

            return False

        except Exception as e:
            logger.warning(f"⚠️ Error checking claim status, continuing conversation: {e}")
            return False

    def _save_simulation_result(self, result: SimulationResult) -> None:
        """Salva o resultado da simulação em arquivo."""
        try:
            # Save in the simulation directory instead of main results directory
            if not self.simulation_dir:
                logger.warning("⚠️ No simulation directory found, saving in main results directory")
                filepath = self.results_dir / f"simulation_{result.simulation_id}.json"
            else:
                filepath = self.simulation_dir / "simulation_result.json"

            result_json = result.model_dump_json(exclude_none=True)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(result_json)

            logger.info(f"💾 Resultado salvo em: {filepath}")

        except Exception as e:
            logger.error(f"❌ Erro ao salvar resultado: {e}")

        config = ReportConfig(claim_id=result.config.claim_id)
        generator = ClaimReportGenerator(claim_id=result.config.claim_id, config=config)
        report_result = generator.generate_report()
        save_report_to_file(report_result)

    def _create_simulation_directory(self, simulation_id: str) -> None:
        """Create a directory specific to this simulation."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dir_name = f"simulation_{simulation_id}_{timestamp}"
        self.simulation_dir = self.results_dir / dir_name
        self.simulation_dir.mkdir(parents=True, exist_ok=True)

    def _export_turn_data(self, turn: ConversationTurn, turn_num: int) -> None:
        """Export turn data as JSON file."""
        if not self.simulation_dir:
            return

        try:
            filename = f"turn_{turn_num:03d}.json"
            filepath = self.simulation_dir / filename

            turn_data = json.loads(turn.model_dump_json(exclude_none=True))

            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(turn_data, f, ensure_ascii=False, indent=2)

        except Exception as e:
            logger.error(f"❌ Error exporting turn data: {e}")

    # Utility methods for loading and listing simulations
    def load_simulation_result(self, simulation_id: str) -> Optional[SimulationResult]:
        """Carrega resultado de simulação por ID."""
        try:
            # First try to find simulation directories
            simulation_dirs = list(self.results_dir.glob(f"simulation_{simulation_id}_*"))

            for sim_dir in simulation_dirs:
                if sim_dir.is_dir():
                    result_file = sim_dir / "simulation_result.json"
                    if result_file.exists():
                        with open(result_file, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        return SimulationResult.model_validate(data)

            # Fallback: try old format in main directory
            for filepath in self.results_dir.glob(f"simulation_{simulation_id}_*.json"):
                if filepath.is_file():
                    with open(filepath, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    return SimulationResult.model_validate(data)

            return None
        except Exception as e:
            logger.error(f"❌ Erro ao carregar simulação: {e}")
            return None

    def list_simulations(self) -> List[Tuple[str, datetime, str]]:
        """Lista simulações salvas."""
        simulations = []
        try:
            # Look for simulation directories first
            for sim_dir in self.results_dir.glob("simulation_*"):
                if sim_dir.is_dir():
                    result_file = sim_dir / "simulation_result.json"
                    if result_file.exists():
                        try:
                            with open(result_file, "r", encoding="utf-8") as f:
                                data = json.load(f)
                            simulation_id = data.get("simulation_id", "unknown")
                            start_time_str = data.get("start_time", "")
                            start_time = datetime.fromisoformat(start_time_str) if start_time_str else datetime.min
                            claim_id = data.get("config", {}).get("claim_id", "unknown")
                            simulations.append((simulation_id, start_time, claim_id))
                        except Exception:
                            continue

            # Fallback: look for old format files in main directory
            for filepath in self.results_dir.glob("simulation_*.json"):
                if filepath.is_file():
                    try:
                        with open(filepath, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        simulation_id = data.get("simulation_id", "unknown")
                        start_time_str = data.get("start_time", "")
                        start_time = datetime.fromisoformat(start_time_str) if start_time_str else datetime.min
                        claim_id = data.get("config", {}).get("claim_id", "unknown")
                        simulations.append((simulation_id, start_time, claim_id))
                    except Exception:
                        continue

            simulations.sort(key=lambda x: x[1], reverse=True)
        except Exception as e:
            logger.error(f"❌ Erro ao listar simulações: {e}")
        return simulations


if __name__ == "__main__":
    from lexter_copilot.services.chat_simulation.examples import SimulationExamples

    partner_id = "6880f438d8d97e41514d84c9"
    config = SimulationExamples.bpc_loas_ineligible_retiree_journey(partner_id=partner_id)
    config.max_turns = 2
    config.requester_phone

    simulator = ChatSimulator()
    self = simulator
    result = simulator.simulate_conversation(config)
    print(f"Simulation completed: {result.summary}")

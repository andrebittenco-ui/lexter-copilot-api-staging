import json
import random
from collections import defaultdict
from copy import deepcopy
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple

from langchain_core.messages import BaseMessage
from langchain_core.tools import BaseTool

from lexter_copilot.agents.base import DEFAULT_FAIL_MSG, BaseAgent
from lexter_copilot.agents.communication.laas_whatsapp_internal import message_sender, utils
from lexter_copilot.agents.communication.laas_whatsapp_internal.message_sender import send_laas_message_with_audio_support
from lexter_copilot.agents.communication.laas_whatsapp_internal.shared.v1 import agents as shared_agents
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.core.step_functions import BaseLambdaPayload
from lexter_copilot.external_services import feature_flags
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import ClaimStage
from lexter_copilot.external_services.laas_core.schemas.conversations import SenderType
from lexter_copilot.external_services.launchdarkly import get_feature_flag_bool
from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str
from lexter_copilot.external_services.slack.schemas import SlackField
from lexter_copilot.external_services.slack.send_claim_slack_alert import send_claim_slack_alert
from lexter_copilot.logic import image_eval
from lexter_copilot.memory import pieces as mem_pieces
from lexter_copilot.memory.base import AgentMemory, MemoryKey
from lexter_copilot.memory.pieces.partner_config import PartnerConfigMemoryPiece
from lexter_copilot.schemas.skills import FailedProcessSkillOutput, ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.schemas.whatsapp import (
    AgentOutput,
    AgentTransferResult,
    LaasWhatsappInternalAgentInput,
    MessageCustomization,
    NoFurtherActionResult,
    SimpleResponseResult,
    SubAgent,
    ToolAuditResult,
    ToolResult,
    ToolResultType,
)
from lexter_copilot.services import knowledge_blocks as kb
from lexter_copilot.services.claim_configs import crud as config_crud
from lexter_copilot.services.claim_execution.crud import delete_claim_execution, update_claim_execution_status
from lexter_copilot.services.claim_execution.enums import ClaimExecutionStatus
from lexter_copilot.services.laas_assistant import crud as assistant_crud
from lexter_copilot.services.laas_assistant.schemas import LLMStepOperation
from lexter_copilot.services.support_docs import SupportDoc
from lexter_copilot.services.task_management.logic import execute_automated_task_operations
from lexter_copilot.simple_utils import flatten_multiline_text

table = get_assistant_table()


class ConversationStepStatus(str, Enum):
    CONTINUE = "continue"
    BREAK = "break"
    RETURN = "return"


class LaasWhatsappInternalBaseAgent(BaseAgent):
    def __init__(
        self,
        agent_location: str,
        fail_msg: Optional[str] = DEFAULT_FAIL_MSG,
        prompts_fpath: Optional[Path] = None,
        load_prompts: bool = True,
        config_fpath: Optional[Path] = None,
        skip_agent_config_load: bool = False,
        is_laas: bool = False,
    ):
        super().__init__(
            agent_location=agent_location,
            fail_msg=fail_msg,
            prompts_fpath=prompts_fpath,
            load_prompts=load_prompts,
            config_fpath=config_fpath,
            skip_agent_config_load=skip_agent_config_load,
            is_laas=is_laas,
        )

        self.initialize_crew_params()

        self.repeated_message_counter = 0
        self.repeated_tool_audit_counter = 0
        self.support_docs_to_send = []

    def initialize_crew_params(self) -> None:
        """Initialize crew-specific parameters."""
        self.AGENT_MAP: Dict[str, SubAgent] = {}
        self.VALID_AGENTS_BY_STAGE: Dict[ClaimStage, List[SubAgent]] = {}
        self.DEFAULT_INITIAL_AGENT: SubAgent = SubAgent(name="Dummy Agent")
        self.support_docs: Dict[str, SupportDoc] = {}
        self.NO_ARGS_TOOL_NAMES: List[str] = []
        self.TOOLS_MAP: Dict[str, BaseTool] = {}
        self.iteractive_messages: List[dict] = []
        self.appended_messages: List[dict] = []
        raise NotImplementedError("Subclasses must implement initialize_crew_params()")

    def initialize_conversation_context(self, input_: ProcessSkillInput) -> None:
        """Sets up conversation state with IDs, headers and memory pieces for processing the current interaction.
        The memory pieces are initialized here but actual data loading happens lazily when properties are accessed.
        """
        self.input_ = input_
        self.header_args = input_.header_args
        self.feature_flags = input_.feature_flags
        self.execution_id = input_.execution_id
        self.request_id = input_.header_args.request_id or ""

        if not input_.header_args.partner_id or not input_.header_args.claim_id:
            raise ValueError("Partner ID and claim ID are required")

        self.partner_id = input_.header_args.partner_id
        self.claim_id = input_.header_args.claim_id

        input_.payload["partner_id"] = self.partner_id
        input_.payload["claim_id"] = self.claim_id
        self.agent_input = LaasWhatsappInternalAgentInput.model_validate(input_.payload)

        self.appended_messages = [m.model_dump() for m in self.agent_input.additional_messages] if self.agent_input.additional_messages else []

        # Initialize memory pieces - data loading will happen automatically when properties are accessed
        common_params = {
            "partner_id": self.partner_id,
            "claim_id": self.claim_id,
            "execution_timestamp": input_.execution_timestamp,
            "header_args": input_.header_args,
        }
        self.claim_mem = mem_pieces.ClaimMemoryPiece.model_validate(common_params)
        self.laas_messages_mem = mem_pieces.LaasMessagesMemoryPiece.model_validate(common_params)
        self._reset_if_applicable()

        self.partner_config_mem = PartnerConfigMemoryPiece(**common_params)
        self.claim_cfg_mem = mem_pieces.ClaimCfgMemoryPiece(
            **common_params,
            claim_mem=self.claim_mem,
            laas_messages_mem=self.laas_messages_mem,
            partner_config=self.partner_config_mem.partner_config,
        )
        self.requester_info_mem = mem_pieces.RequesterInfoMemoryPiece.model_validate(common_params)
        self.company_info_mem = mem_pieces.DictMemoryPiece(
            **common_params,
            key=MemoryKey.COMPANY_INFO,
            info_header="DADOS DO ESCRITORIO_DE_ADVOCACIA",
            data=self._get_company_info(input_),
        )
        self.current_date_mem = mem_pieces.CurrentDateMemoryPiece.model_validate(common_params)
        self.tasks_mem = mem_pieces.TasksMemoryPiece.model_validate(common_params)
        self.notes_mem = mem_pieces.NotesMemoryPiece.model_validate(common_params)
        self.required_documents_mem = mem_pieces.RequiredDocumentsMemoryPiece.model_validate(common_params)

        self.memory = AgentMemory(
            pieces={
                mem_piece.key: mem_piece
                for mem_piece in [
                    self.claim_mem,
                    self.laas_messages_mem,
                    self.requester_info_mem,
                    self.claim_cfg_mem,
                    self.partner_config_mem,
                    self.company_info_mem,
                    self.current_date_mem,
                    self.tasks_mem,
                    self.notes_mem,
                    self.required_documents_mem,
                ]
            },
        )
        self._initialize_thread_and_message()

    def _initialize_thread_and_message(self) -> None:
        """Initialize the thread and message for the conversation."""
        self.thread_id = self.claim_id
        self.thread_msg_id = self.laas_messages_mem.last_user_message.id if self.laas_messages_mem.last_user_message else get_uuid_str()
        self.user_id = "system"
        self.thread = assistant_crud.create_thread_if_not_exists(
            table=table,
            user_id=self.user_id,
            thread_id=self.thread_id,
            title=f"Claim Thread: Requerente `{self.claim_mem.claim.requester.name}`",
        )
        user_msgs_str = " | ".join([msg.content for msg in self.laas_messages_mem.last_user_messages])
        self.thread_msg = assistant_crud.create_thread_message_if_not_exists(
            table=table,
            thread_id=self.thread_id,
            message_id=self.thread_msg_id,
            user_id=self.user_id,
            content=f"Execução da skill 'laas_whatsapp_chat' para a mensagem `{user_msgs_str}`",
            metadata={
                "claim_id": self.claim_id,
            },
        )
        # Add thread messages to memory
        self.thread_messages_mem = mem_pieces.ThreadMessagesMemoryPiece(
            user_id=self.user_id,
            thread_id=self.thread_id,
        )
        self.memory.pieces[MemoryKey.THREAD_MESSAGES] = self.thread_messages_mem

    def _update_claim_execution_status(self, status: ClaimExecutionStatus) -> None:
        """Update the current execution status."""
        try:
            update_claim_execution_status(
                table=table,
                claim_id=self.claim_id,
                execution_id=self.input_.execution_id,
                status=status,
            )
            logger.info(f"Updated execution status to {status.value} for claim {self.claim_id}")
        except Exception as e:
            error_msg = f"Error updating execution status to {status.value} for claim {self.claim_id}: {str(e)}"
            logger.error(error_msg)
            self.publish_alert("❌ Falha ao atualizar status da execução", error_msg, color_name="red")

    def _delete_claim_execution(self) -> None:
        """Delete the current execution."""
        try:
            delete_claim_execution(table, self.claim_id, self.input_.execution_id)
            logger.info(f"Deleted execution for claim {self.claim_id}")
        except Exception as e:
            error_msg = f"Error deleting execution for claim {self.claim_id}: {str(e)}"
            logger.error(error_msg)
            self.publish_alert("❌ Falha ao deletar execução", error_msg, color_name="red")

    def _finalize_execution_and_cleanup(self) -> None:
        """Update current agent name and cleanup execution before returning."""
        self._update_claim_config_current_agent_name(self.current_agent.name)
        self._delete_claim_execution()

    def _reset_if_applicable(self) -> None:
        """Reset memory pieces if applicable."""
        # Reset memory pieces if in non-production and screening stage with only applicant messages
        has_only_applicant_messages = all(msg.sender == SenderType.APPLICANT for msg in self.laas_messages_mem.laas_messages)
        if has_only_applicant_messages and cfg.STAGE != "production" and self.claim_mem.claim.stage == ClaimStage.SCREENING:
            logger.info("Resetting memory pieces for testing in non-production screening stage")
            from lexter_copilot.agents.communication.laas_whatsapp_internal.reset_claim import reset_claim

            reset_claim(self.partner_id, self.claim_id)

    def determine_initial_agent_and_check_validity(self) -> Optional[ProcessSkillOutput]:
        """
        Determine initial agent, validate its configuration, and prepare for conversation.

        Returns:
            ProcessSkillOutput if processing should stop early, None if should continue
        """
        self.current_agent = self._determine_initial_agent()
        if not self.claim_cfg_mem.claim_config.current_agent_name:
            self._update_claim_config_current_agent_name(self.DEFAULT_INITIAL_AGENT.name)
        self._publish_agent_alert_if_needed(self.current_agent)
        logger.info(f"Current agent: {self.current_agent.name}")

        # Check agent validity and AI status - return early if needed
        early_return = self._check_agent_validity_and_ai_status()
        if early_return:
            return early_return

        return None

    def try_update_tasks(self) -> None:
        """Execute automated task operations for the current claim."""
        try:
            logger.info(f"Starting automated task operations for claim {self.claim_id}")
            task_result = execute_automated_task_operations(
                claim_id=self.claim_id,
                partner_id=self.partner_id,
                header_args=self.header_args,
            )

            if task_result:
                logger.info(f"Automated task operations completed successfully: {task_result.type}")
            else:
                logger.debug("No automated task operations were executed")

            # Reload tasks memory to get updated information
            self.tasks_mem.load(reload=True)

        except Exception as e:
            logger.error(f"Error during automated task operations for claim {self.claim_id}: {str(e)}")
            # Don't raise - we don't want task operations to break the main flow

    def _add_llm_step_operation(
        self,
        current_agent_name: str,
        generation_name: str,
        langfuse_url: Optional[str] = None,
        knowledge_blocks_codes: List[str] = [],
        support_docs_codes: List[str] = [],
    ) -> None:
        """Add LLM step operation for tracking LLM calls."""
        try:
            step_operation = assistant_crud.create_llm_step_operation(
                table=table,
                message_id=self.thread_msg_id,
                current_agent_name=current_agent_name,
                generation_name=generation_name,
                langfuse_url=langfuse_url,
                knowledge_blocks_codes=knowledge_blocks_codes,
                support_docs_codes=support_docs_codes,
            )
            logger.debug(f"Created LLM step operation: {step_operation.step_operation_id}")
        except Exception as e:
            logger.error(f"Error creating LLM step operation: {e}")
            # Don't raise - we don't want step operation tracking to break the main flow

    def _add_tool_step_operation(
        self,
        current_agent_name: str,
        tool_name: str,
        tool_args: Dict,
        tool_result: ToolResult,
    ) -> None:
        """Add tool step operation for tracking tool executions."""
        try:
            step_operation = assistant_crud.create_tool_step_operation(
                table=table,
                message_id=self.thread_msg_id,
                current_agent_name=current_agent_name,
                tool_name=tool_name,
                tool_args=tool_args,
                tool_result=tool_result,
            )
            logger.debug(f"Created tool step operation: {step_operation.step_operation_id}")
        except Exception as e:
            logger.error(f"Error creating tool step operation: {e}")
            # Don't raise - we don't want step operation tracking to break the main flow

    def _alert_blocks_and_docs_usage(
        self,
        selected_blocks: List[kb.KnowledgeBlock],
        support_docs: List[SupportDoc],
    ) -> None:
        """Alert about usage of selected knowledge blocks and support documents."""
        if not self.current_agent.alert_on_usage:
            return

        knowledge_blocks_to_alert = []
        support_docs_to_alert = []

        # Check knowledge blocks
        for block in selected_blocks:
            if block.alert_on_usage:
                knowledge_blocks_to_alert.append(f"{block.name} (`{block.code}`)")

        # Check support docs
        for doc in support_docs:
            if doc.alert_on_usage:
                support_docs_to_alert.append(f"{doc.name} (`{doc.code}`)")

        if knowledge_blocks_to_alert or support_docs_to_alert:
            message_parts = []

            if knowledge_blocks_to_alert:
                message_parts.append("📚 Knowledge Blocks:\n" + "\n".join([f"• {block}" for block in knowledge_blocks_to_alert]))

            if support_docs_to_alert:
                message_parts.append("📄 Support Documents:\n" + "\n".join([f"• {doc}" for doc in support_docs_to_alert]))

            message = "\n\n".join(message_parts)
            title = f"📊 Recursos utilizados pelo agente: {self.current_agent.name}"

            self.publish_alert(title, message)

    def skill_predict(self, input_: ProcessSkillInput) -> ProcessSkillOutput:  # noqa: C901
        """
        Main method to process input and generate appropriate responses.

        Handles the conversation flow by invoking the LLM, executing tool calls,
        and preparing the final output.
        """
        self.initialize_crew_params()
        self.initialize_conversation_context(input_)
        self._update_claim_execution_status(ClaimExecutionStatus.PROCESSING)

        self.try_update_tasks()

        early_return = self.determine_initial_agent_and_check_validity()
        if early_return:
            self._finalize_execution_and_cleanup()
            return early_return

        # iteractive_messages is the history we will use to invoke the LLM during this execution
        self.claim_cfg_mem.update_audio_preference()
        self.claim_cfg_mem.update_dynamic_status()
        self.iteractive_messages = deepcopy(self.laas_messages_mem.get_formatted_chat_history())

        image_eval_output = self._handle_image_evaluation()
        if image_eval_output:
            self._finalize_execution_and_cleanup()
            return image_eval_output

        # Main conversation loop
        max_iterations = 4
        iteration_count = 0
        last_status = None

        while iteration_count < max_iterations:
            iteration_count += 1
            logger.info(f"Starting conversation iteration {iteration_count}/{max_iterations}")

            status, output = self._conversation_step()
            last_status = status

            if status == ConversationStepStatus.CONTINUE:
                continue
            if status == ConversationStepStatus.BREAK:
                break
            if status == ConversationStepStatus.RETURN:
                if not isinstance(output, ProcessSkillOutput):
                    raise ValueError(f"Expected ProcessSkillOutput, got {type(output)}")
                self._finalize_execution_and_cleanup()
                return output

        # If we reach here, we've hit the max iterations limit
        if iteration_count >= max_iterations and last_status != ConversationStepStatus.BREAK:
            logger.warning(f"Reached maximum iterations limit ({max_iterations}) in conversation loop")
            self.publish_alert(
                "⚠️ Limite de iterações atingido", f"Loop de conversa atingiu o limite máximo de {max_iterations} iterações", color_name="yellow"
            )

        output = self.send_messages_and_prepare_output()
        self._finalize_execution_and_cleanup()
        return output

    def _conversation_step(self) -> Tuple[ConversationStepStatus, Optional[ProcessSkillOutput]]:
        """Process a single step in the conversation loop."""
        extra_memory_msg = self._generate_extra_message()
        selected_blocks = self._select_knowledge_blocks()
        support_docs = self.select_relevant_support_docs()

        # Store support docs to send after the message
        self.support_docs_to_send = support_docs
        response = self.invoke(
            agent=self.current_agent,
            messages=self.iteractive_messages,
            change_instructions=self.input_.change_instructions,
            extra_memory_msg=extra_memory_msg,
            selected_blocks=selected_blocks,
            support_docs=support_docs,
            appended_messages=self.appended_messages,
        )

        # Process LLM response directly
        tool_calls = response.additional_kwargs.get("tool_calls")
        message_str = response.content
        self.iteractive_messages.append({"role": "assistant", "content": message_str})
        if message_str:
            self.appended_messages.append({"role": "developer", "content": message_str})

        if not tool_calls:
            return self._handle_no_tool_calls(str(message_str))

        return self._process_tool_calls(tool_calls)

    def _handle_no_tool_calls(self, message_str: str) -> Tuple[ConversationStepStatus, Optional[ProcessSkillOutput]]:
        """Handles the case where the LLM response has no tool calls."""
        logger.debug("No tool call found in response")
        DATA_LEAK_PHRASES = ["partner_id", "user_number", "user_id", "user_name", "user_email"]
        if any(phrase in message_str for phrase in DATA_LEAK_PHRASES):
            logger.info("Potential data leak detected in message, preparing failure output")
            return ConversationStepStatus.RETURN, self.prepare_failure_output(failure_reason="Potencial vazamento de dados")
        logger.debug("Processing complete, no tool calls or transfers needed")
        return ConversationStepStatus.BREAK, None

    def _process_tool_calls(self, tool_calls: List[Dict[str, Any]]) -> Tuple[ConversationStepStatus, Optional[ProcessSkillOutput]]:
        """Audits and executes tool calls."""
        stop_reason = self._handle_tool_audit(tool_calls)
        if stop_reason:
            return stop_reason

        try:
            tool_result = self.execute_tool_call(tool_calls)
            return self._process_tool_result(tool_calls, tool_result)
        except Exception as e:
            logger.error(f"Error executing tool call: {e}.\nTool Call: {tool_calls}")
            status = ConversationStepStatus.RETURN
            output = self.prepare_failure_output(failure_reason=f"Erro ao executar ferramenta: {str(e)}")
            return status, output

    def _handle_tool_audit(self, tool_calls: List[Dict[str, Any]]) -> Optional[Tuple[ConversationStepStatus, Optional[ProcessSkillOutput]]]:
        """Handles auditing a tool call. Returns a status tuple if execution should stop, otherwise None."""
        tool_name = tool_calls[0]["function"]["name"]
        audit_agent_name = self.current_agent.audit_tools_map.get(tool_name)
        if not audit_agent_name:
            return None

        logger.info(f"Running tool audit with agent: {audit_agent_name}")
        audit_result = self.process_tool_audit(audit_agent_name)
        if audit_result.approved:
            logger.info("Tool call approved by audit")
            return None

        # Audit not approved - V4.2: Create task if enabled and requested
        if audit_result.task_to_create and get_feature_flag_bool(feature_flags.AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_TASK_CREATION_ENABLED):
            try:
                # Create tasks for audit issues (handle list of tasks)
                tasks_to_create = audit_result.task_to_create

                for task_data in tasks_to_create:
                    task_title = task_data.title
                    task_description = f"""
                    {task_data.description}

                    Detalhes do Processo:
                    - Claim ID: {self.claim_id}
                    - Cliente: {self.claim_mem.claim.requester.name}
                    - Agente: {audit_agent_name}
                    - Data: {datetime.now().strftime('%d/%m/%Y %H:%M')}
                    """

                    # Get partner_id from claim
                    partner_id = self.claim_mem.claim.partner_id

                    # Create task via API
                    task = laas_client.create_task(
                        claim_id=self.claim_id,
                        partner_id=partner_id,
                        title=task_title,
                        description=task_description,
                        stage="A fazer",
                        priority=task_data.priority,
                        ai_agent_flag=task_data.ai_agent_flag,
                        claim_requester_name=self.claim_mem.claim.requester.name,
                        tags=[{"name": "Auditoria"}, {"name": "AI Created"}],
                    )

                    logger.info(f"Task created for audit issues: {task.id}")

                # Send alert about task creation
                self.publish_alert(
                    title="🔍 Task de Auditoria Criada",
                    message=f"Task criada para verificação e revisão das inconsistências identificadas pelo agente {audit_agent_name}. Task ID: {task.id} , claim_id: {self.claim_id}",
                    color_name="yellow",
                )

            except Exception as e:
                logger.error(f"Error creating task for audit issues: {e}")
                # Continue with normal audit flow even if task creation fails

        # Audit not approved - normal flow
        feedback_message = {
            "role": "developer",
            "content": (
                f"Retome a conversa com o cliente com auxílio do roteiro se necessario.Não execute a ferramenta '{tool_name}'"
                f" até que as pendências sejam resolvidas. {audit_result.issues}."
            ),
        }
        self.iteractive_messages.append(feedback_message)
        self.appended_messages.append(feedback_message)
        logger.info(f"Tool call rejected by audit: {audit_result.issues}")
        if self._handle_repeated_tool_audit():
            return ConversationStepStatus.RETURN, self.prepare_failure_output(failure_reason="Auditoria de tool repetida")

        return ConversationStepStatus.CONTINUE, None

    def _process_tool_result(
        self, tool_calls: List[Dict[str, Any]], tool_result: ToolResult
    ) -> Tuple[ConversationStepStatus, Optional[ProcessSkillOutput]]:
        """Processes the result of a successful tool call."""
        logger.debug(f"Execute tool call: {tool_result}")

        if tool_result.type == ToolResultType.AGENT_TRANSFER:
            # Cast to AgentTransferResult when type is AGENT_TRANSFER
            agent_transfer_content = tool_result.content
            assert isinstance(agent_transfer_content, AgentTransferResult), f"Expected AgentTransferResult, got {type(agent_transfer_content)}"
            self.current_agent = self.AGENT_MAP[agent_transfer_content.agent_name]
            formatted_message = agent_transfer_content.formatted_message or f"Transferred to {self.current_agent.name}. Adopt persona immediately."
            result_message = self._create_result_message(tool_calls, formatted_message)
        elif tool_result.type == ToolResultType.SIMPLE_RESPONSE:
            # Cast to SimpleResponseResult when type is SIMPLE_RESPONSE
            simple_response_content = tool_result.content
            assert isinstance(simple_response_content, SimpleResponseResult), f"Expected SimpleResponseResult, got {type(simple_response_content)}"
            result_message = self._create_result_message(tool_calls, simple_response_content.message)
        elif tool_result.type == ToolResultType.NO_FURTHER_ACTION:
            # Cast to NoFurtherActionResult when type is NO_FURTHER_ACTION
            no_action_content = tool_result.content
            assert isinstance(no_action_content, NoFurtherActionResult), f"Expected NoFurtherActionResult, got {type(no_action_content)}"
            logger.info(f"Tool completed all processing: {no_action_content.message}")
            return ConversationStepStatus.RETURN, self.prepare_success_output()
        else:
            raise ValueError(f"Unexpected tool result type: {tool_result.type}")

        # Add result message to conversation and check for loops
        if len(self.iteractive_messages) > 4 and result_message in self.iteractive_messages[-4:]:
            if self._handle_repeated_message():
                return ConversationStepStatus.RETURN, self.prepare_failure_output(failure_reason="Mensagem repetida")

        self.iteractive_messages.append(result_message)
        self.appended_messages.append(result_message)
        return ConversationStepStatus.CONTINUE, None

    def _create_result_message(self, tool_call: List[Dict[str, Any]], content: Any) -> dict:
        """Create a function result message for the conversation."""
        return {
            "role": "function",
            "name": tool_call[0]["function"]["name"],
            "content": content if content is not None else "",
        }

    def _determine_initial_agent(self) -> SubAgent:
        """
        Determine which agent should handle the conversation based on priority order.

        Priority order:
        1. Abandoned claim reactivation (if claim is ABANDONED)
        2. Current agent name from claim config
        3. Last message's agent_name
        4. Front Desk (fallback)

        Returns:
            SubAgent: The selected agent to handle the conversation
        """
        # Priority 1: Handle abandoned claims
        if self.claim_mem.claim.stage == ClaimStage.ABANDONED:
            return shared_agents.abandoned_claim_reactivation

        # Priority 2: Use current_agent_name from claim config if available
        self.claim_cfg_mem.load()
        if self.claim_cfg_mem.claim_config.current_agent_name:
            p1_agent_name = self.claim_cfg_mem.claim_config.current_agent_name
            if p1_agent_name not in self.AGENT_MAP:
                raise ValueError(f"Current agent '{p1_agent_name}' not found in agent_map")
            return self.AGENT_MAP[p1_agent_name]

        # Priority 3: Determine agent based on last message agent_name
        ordered_agent_names = [m.agent_name for m in self.laas_messages_mem.laas_messages if m.agent_name]
        if ordered_agent_names:
            p2_agent_name = ordered_agent_names[-1]
            if p2_agent_name not in self.AGENT_MAP:
                raise ValueError(f"Last agent '{p2_agent_name}' not found in agent_map")
            return self.AGENT_MAP[p2_agent_name]

        # Last resort: Front Desk
        return self.AGENT_MAP["Front Desk"]

    def invoke(
        self,
        agent: SubAgent,
        messages: List[dict],
        change_instructions: Optional[str] = None,
        extra_memory_msg: Optional[dict] = None,
        selected_blocks: List[kb.KnowledgeBlock] = [],
        support_docs: List[SupportDoc] = [],
        appended_messages: Optional[List[dict]] = None,
        replace_map: Dict[str, str] = {},
        timeout: int = 60,
    ) -> BaseMessage:
        """Invoke the LLM with prepared messages and tools using the LLM Invoke Service."""
        from lexter_copilot.services.llm_invoke import invoke_llm

        return invoke_llm(
            agent=agent,
            messages=messages,
            current_agent_name=agent.name,
            current_agent_version=agent.version,
            feature_flags=self.feature_flags,
            header_args=self.header_args,
            request_id=self.request_id,
            skill_name=self.__name__,
            skill_version=self.__version__,
            memory=self.memory,
            change_instructions=change_instructions,
            extra_memory_msg=extra_memory_msg,
            selected_blocks=selected_blocks,
            support_docs=support_docs,
            appended_messages=appended_messages,
            replace_map=replace_map,
            timeout=timeout,
            add_llm_step_operation_fn=self._add_llm_step_operation,
            alert_blocks_and_docs_usage_fn=self._alert_blocks_and_docs_usage,
            claim=self.claim_mem.claim,
        )

    def execute_tool_call(self, tool_calls: List[Dict[str, Any]]) -> ToolResult:
        """Executes a tool call from LLM response with proper argument handling and returns a ToolResult."""
        tool_call = tool_calls[0]
        function_call = tool_call["function"]
        name = function_call["name"]

        # If the tool has no arguments, set the arguments to an empty JSON object
        args = {
            "thread": self.thread,
            "thread_msg": self.thread_msg,
            "current_agent": self.current_agent,
            "agent": self,
            "memory": self.memory,
            "header_args": self.header_args,
        }

        if self.claim_id:
            args["claim"] = self.claim_mem.claim
            args["claim_mem"] = self.claim_mem
            args["claim_config"] = self.claim_cfg_mem.claim_config
            args["laas_messages_mem"] = self.laas_messages_mem

        llm_generated_args = json.loads(function_call["arguments"])
        args["kwargs"] = args  # TODO: Remove this once all tools are updated
        args.update(llm_generated_args)

        tool = self.TOOLS_MAP.get(name)
        if tool:
            logger.debug(f"Executing tool: {name}")
            try:
                # Call the tool function with the prepared arguments
                tool_result = tool.invoke(args)

                # Ensure the result is a ToolResult
                if not isinstance(tool_result, ToolResult):
                    raise ValueError(f"Tool {name} returned {type(tool_result)}, expected ToolResult")

                result_type = f"ToolResult({tool_result.type.value})"
                logger.debug(f"Tool {name} executed with result type: {result_type}")

                # Add step operation tracking for tool execution
                self._add_tool_step_operation(
                    current_agent_name=self.current_agent.name,
                    tool_name=name,
                    tool_args=llm_generated_args,
                    tool_result=tool_result,
                )

                return tool_result

            except Exception as e:
                logger.error(f"Error executing tool: {e}")

                # Add step operation tracking for failed tool execution
                # Create a failed ToolResult for tracking
                failed_tool_result = ToolResult(
                    type=ToolResultType.SIMPLE_RESPONSE, content=SimpleResponseResult(message=f"Tool execution failed: {str(e)}")
                )

                self._add_tool_step_operation(
                    current_agent_name=self.current_agent.name,
                    tool_name=name,
                    tool_args=llm_generated_args,
                    tool_result=failed_tool_result,
                )

                raise
        else:
            logger.warning(f"Tool '{name}' not found in TOOLS_MAP")

            # Add step operation tracking for tool not found error
            not_found_tool_result = ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE, content=SimpleResponseResult(message=f"Tool '{name}' not found in TOOLS_MAP")
            )

            self._add_tool_step_operation(
                current_agent_name=self.current_agent.name,
                tool_name=name,
                tool_args=llm_generated_args,
                tool_result=not_found_tool_result,
            )

            raise

    def _handle_repeated_tool_audit(self):
        """Handle repeated tool audit and return True if failure threshold is reached."""
        logger.warning("Tool audit is the same as the last tool audit.")
        self.repeated_tool_audit_counter += 1
        if self.repeated_tool_audit_counter > 5:
            logger.error("Repeated tool audit limit reached. Exiting.")
            return True
        return False

    def _handle_repeated_message(self):
        """Handle repeated messages and return True if failure threshold is reached."""
        logger.warning("Result message is the same as the last message.")
        self.repeated_message_counter += 1
        if self.repeated_message_counter > 4:
            logger.error("Repeated message limit reached. Exiting.")
            return True
        return False

    def select_relevant_support_docs(self) -> List[SupportDoc]:
        """Dynamically select relevant support docs from the current agent's available documents."""
        if not self.current_agent.support_docs_codes:
            return []

        # Get available support docs for this agent
        available_docs = [self.support_docs[code] for code in self.current_agent.support_docs_codes]
        logger.debug(f"Support Docs: Found {len(available_docs)} available docs for agent '{self.current_agent.name}'")

        if not available_docs:
            return []

        # Return all docs if auto-selection is disabled (default behavior for now)
        if not self.current_agent.auto_select_support_docs:
            logger.info(f"Support Docs: Auto-selection disabled, returning all {len(available_docs)} docs")
            return available_docs

        # Use LLM for intelligent selection
        try:
            # Create descriptions for available docs
            doc_descriptions_parts = []
            for doc in available_docs:
                doc_descriptions_parts.append(f"- {doc.code}: {doc.name} - {doc.description}")

            # Invoke LLM for selection
            replace_map = {
                "DOCS_DISPONIVEIS": "\n".join(doc_descriptions_parts),
                "ULTIMAS_MSGS": self.laas_messages_mem.get_info(last_n_messages=5),
                "CURRENT_AGENT_NAME": self.current_agent.name,
                "CURRENT_AGENT_GOAL": self.current_agent.goal or "Não especificado",
            }

            logger.debug("Support Docs: Invoking support_doc_selector for intelligent selection")
            response = self.invoke(agent=shared_agents.support_doc_selector, messages=self.iteractive_messages, replace_map=replace_map)

            # Parse response and return selected docs
            content = str(response.content).replace("```json", "").replace("```", "").strip()
            selected_codes = json.loads(content)["codes"]
            selected_docs = [doc for doc in available_docs if doc.code in selected_codes]

            logger.info(f"Support Docs: Intelligent selection chose {len(selected_docs)} docs: {selected_codes}")
            return selected_docs

        except Exception as e:
            logger.warning(f"Error in intelligent doc selection: {e}, falling back to empty list")
            return []

    def _generate_extra_message(self) -> Optional[dict]:
        """Try to generate and append a reliability message if conditions are met."""
        if not self.current_agent.dynamic_memory_reliability:
            return None

        # Extract the most recent user messages until we hit an assistant or lawyer message
        last_user_msgs = []
        last_system_msgs = []
        if self.laas_messages_mem.laas_messages:
            if self.laas_messages_mem.laas_messages[-1].role in ["assistant", "lawyer"]:
                return None
            flag_stop_loop = False
            for msg in reversed(self.laas_messages_mem.laas_messages):
                if (msg.role == "user") and (flag_stop_loop == True):
                    break
                if msg.role == "user":
                    last_user_msgs.append(msg.content)
                elif msg.role in ["assistant", "lawyer"]:
                    last_system_msgs.append(msg.content)
                    flag_stop_loop = True

        if not last_user_msgs:
            return None

        last_system_msgs_str = "Mensagem do atendente: " + "\n".join(reversed(last_system_msgs))
        last_user_msgs_str = "Mensagem do client: " + "\n".join(reversed(last_user_msgs))

        last_msgs_str = last_system_msgs_str + "\n\n" + last_user_msgs_str
        extra_message_str = self.check_and_create_extra_message_str(last_msgs_str)
        if not extra_message_str:
            return None

        extra_message = {"role": "developer", "content": extra_message_str}
        return extra_message

    def _select_knowledge_blocks(self) -> List[kb.KnowledgeBlock]:
        """Select relevant knowledge blocks from both codes and configs."""
        selected_blocks = []

        # Get blocks from knowledge_blocks_codes
        if self.current_agent.knowledge_blocks_codes:
            blocks_from_codes = self._select_knowledge_blocks_from_codes()
            selected_blocks.extend(blocks_from_codes)
            logger.debug(f"Extra Memory: Selected {len(blocks_from_codes)} blocks from codes")

        # Get blocks from knowledge_blocks_configs
        if self.current_agent.knowledge_blocks_configs:
            blocks_from_configs = self._select_knowledge_blocks_from_configs()
            selected_blocks.extend(blocks_from_configs)
            logger.debug(f"Extra Memory: Selected {len(blocks_from_configs)} blocks from configs")

        # Remove duplicates while preserving order
        seen_codes = set()
        unique_blocks = []
        for block in selected_blocks:
            if block.code not in seen_codes:
                seen_codes.add(block.code)
                unique_blocks.append(block)

        logger.info(f"Extra Memory: Total selected blocks: {len(unique_blocks)}")
        return unique_blocks

    def _select_knowledge_blocks_from_codes(self) -> List[kb.KnowledgeBlock]:
        """Select knowledge blocks from the agent's knowledge_blocks_codes."""
        available_blocks = kb.get_many(self.current_agent.knowledge_blocks_codes)
        logger.debug(f"Extra Memory: Found {len(available_blocks)} available blocks from codes for agent '{self.current_agent.name}'")

        if not available_blocks:
            return []

        # Return all blocks if auto-selection is disabled
        if not self.current_agent.auto_select_knowledge:
            logger.info(f"Extra Memory: Auto-selection disabled, returning all {len(available_blocks)} blocks from codes")
            return available_blocks

        # Use LLM for intelligent selection
        try:
            # Group blocks by file source and create descriptions
            blocks_by_file_source = defaultdict(list)
            for block in available_blocks:
                blocks_by_file_source[block.file_source].append(block)

            block_descriptions_parts = []
            for file_source, blocks in blocks_by_file_source.items():
                block_descriptions_parts.append(f"\n{file_source.upper().replace('.YML', '').replace('_', ' ')}:")
                for block in blocks:
                    block_descriptions_parts.append(f"- {block.code}: {block.name} - {block.description}")

            # Invoke LLM for selection
            replace_map = {
                "BLOCOS_DISPONIVEIS": "\n".join(block_descriptions_parts),
                "ULTIMAS_MSGS": self.laas_messages_mem.get_info(last_n_messages=5),
                "CURRENT_AGENT_NAME": self.current_agent.name,
                "CURRENT_AGENT_GOAL": self.current_agent.goal or "Não especificado",
            }

            logger.debug("Extra Memory: Invoking knowledge_block_selector for intelligent selection")
            response = self.invoke(agent=shared_agents.knowledge_block_selector, messages=self.iteractive_messages, replace_map=replace_map)

            # Parse response and return selected blocks
            content = str(response.content).replace("```json", "").replace("```", "").strip()
            selected_codes = json.loads(content)["codes"]
            selected_blocks = [block for block in available_blocks if block.code in selected_codes]

            logger.info(f"Extra Memory: Intelligent selection chose {len(selected_blocks)} blocks from codes: {selected_codes}")
            return selected_blocks

        except Exception as e:
            logger.warning(f"Error in intelligent block selection from codes: {e}, falling back to empty list")
            return []

    def _select_knowledge_blocks_from_configs(self) -> List[kb.KnowledgeBlock]:
        """Select knowledge blocks from the agent's knowledge_blocks_configs."""
        selected_blocks = []

        # config = self.current_agent.knowledge_blocks_configs[0]
        for config in self.current_agent.knowledge_blocks_configs:
            if isinstance(config, kb.IntervalMessagesKnowledgeBlockConfig):
                config_blocks = self._select_from_interval_messages_config(config)
                selected_blocks.extend(config_blocks)
                logger.debug(f"Extra Memory: Selected {len(config_blocks)} blocks from interval_messages config")
            elif isinstance(config, kb.RandomKnowledgeBlockConfig):
                config_blocks = self._select_from_random_config(config)
                selected_blocks.extend(config_blocks)
                logger.debug(f"Extra Memory: Selected {len(config_blocks)} blocks from random config")
            else:
                logger.debug(f"Extra Memory: Skipping unsupported config type: {type(config)}")

        return selected_blocks

    def _select_from_interval_messages_config(self, config: kb.IntervalMessagesKnowledgeBlockConfig) -> List[kb.KnowledgeBlock]:
        """Select knowledge blocks based on message interval conditions."""
        # Count messages from current agent
        current_agent_messages_count = self._count_current_agent_messages()
        if current_agent_messages_count < config.min_agent_messages:
            logger.debug("Extra Memory: Not enough agent messages to select blocks from interval_messages config")
            return []

        # Find how many messages ago these knowledge blocks were last used
        messages_since_last_use = self._find_messages_since_last_kb_use(config.codes)

        # Determine if we should activate based on interval rules
        should_activate = self._should_activate_knowledge_blocks(messages_since_last_use, config)

        if should_activate:
            return [block for block in kb.get_many(config.codes) if block is not None]

        return []

    def _select_from_random_config(self, config: kb.RandomKnowledgeBlockConfig) -> List[kb.KnowledgeBlock]:
        """Select knowledge blocks based on random conditions."""
        # Apply probability check for each code
        selected_codes = [code for code in config.codes if random.random() <= config.probability]

        # Only fetch blocks if any codes were selected
        if selected_codes:
            return [block for block in kb.get_many(selected_codes) if block is not None]
        return []

    def _count_current_agent_messages(self) -> int:
        """Count messages from the current agent."""
        count = 0
        for thread_msg in self.thread_messages_mem.messages:
            for step_operation in thread_msg.step_operations:
                if isinstance(step_operation, LLMStepOperation):
                    if step_operation.current_agent_name == self.current_agent.name:
                        count += 1
                        break
        return count

    def _find_messages_since_last_kb_use(self, kb_codes: List[str]) -> Optional[int]:
        """Find how many messages ago the knowledge blocks were last used."""
        for idx, thread_msg in enumerate(reversed(self.thread_messages_mem.messages)):
            for step_operation in thread_msg.step_operations:
                if isinstance(step_operation, LLMStepOperation):
                    if any(code in step_operation.knowledge_blocks_codes for code in kb_codes):
                        return idx
        return None

    def _should_activate_knowledge_blocks(self, messages_since_last_use: Optional[int], config: kb.IntervalMessagesKnowledgeBlockConfig) -> bool:
        """Determine if knowledge blocks should be activated based on interval rules."""
        if messages_since_last_use is None:
            # Never used before - activate
            return True

        if messages_since_last_use < config.min_interval:
            # Not enough messages since last use - don't activate
            return False

        if messages_since_last_use <= config.max_interval:
            # Within valid interval - activate
            return True

        # Too many messages since last use - don't activate
        return False

    def check_and_create_extra_message_str(self, last_user_msgs_str: str) -> Optional[str]:
        """Check if user message should trigger reliability memory creation."""
        response_check = self.invoke(
            agent=deepcopy(shared_agents.should_add_extra_memory),
            messages=[{"role": "user", "content": last_user_msgs_str}],
        )

        tool_calls = response_check.additional_kwargs.get("tool_calls")
        if not tool_calls:
            logger.info("Check Add Memory response: No tool calls")
            return None

        tool_result = self.execute_tool_call(tool_calls)

        if tool_result.type == ToolResultType.AGENT_TRANSFER:
            # Cast to AgentTransferResult when type is AGENT_TRANSFER
            agent_transfer_content = tool_result.content
            assert isinstance(agent_transfer_content, AgentTransferResult), f"Expected AgentTransferResult, got {type(agent_transfer_content)}"
            agent = deepcopy(self.AGENT_MAP[agent_transfer_content.agent_name])
            response = self.invoke(
                agent=agent,
                messages=[{"role": "user", "content": last_user_msgs_str}],
            )
            # Handle response.content which can be str or list
            message_content = response.content
            if isinstance(message_content, list):
                # If it's a list, join the elements or take the first string element
                message = str(message_content[0]) if message_content else ""
            else:
                message = str(message_content)
            logger.info(f"Add Memory Message created: {message}")
            return message
        else:
            logger.info("Check Add Memory response: No")
            return None

    def prepare_failure_output(self, failure_reason: Optional[str] = None) -> ProcessSkillOutput:
        """Prepara output para falhas no processamento da mensagem."""
        # Log da falha
        failure_reason_text = failure_reason or "Erro não especificado"
        logger.error(f"Falha no processamento da mensagem - Claim {self.claim_id}, Agent: {self.current_agent.name}, Motivo: {failure_reason_text}")

        # Send error alert using simplified alert system
        fields = [
            SlackField(title="Motivo", value=f"```{failure_reason_text}```", short=False),
        ]

        send_claim_slack_alert(
            title="❌ Falha no processamento da mensagem",
            fields=fields,
            claim=self.claim_mem.claim,
            request_id=self.request_id,
            agent_name=self.current_agent.name,
            channel=cfg.external_services.LIA_NEED_TECH_ACTION_SLACK_CHANNEL_NAME,
            color_name="red",
            execution_id=self.execution_id,
        )
        logger.info("Alerta de erro enviado via send_slack_alert")

        return FailedProcessSkillOutput(
            execution_id=self.input_.execution_id,
            error=failure_reason_text,
        )

    def prepare_success_output(self) -> ProcessSkillOutput:
        agent_output = AgentOutput()
        if cfg.DEBUG_MODE:
            agent_output.memory = self.memory
        return SuccessProcessSkillOutput(
            execution_id=self.input_.execution_id,
            payload=agent_output.model_dump(exclude_none=True),
        )

    def send_messages_and_prepare_output(self) -> ProcessSkillOutput:
        """Create final output with messages and customizations."""
        output_message = self.iteractive_messages[-1]

        self._send_customizations_if_any(position="before")
        self.send_laas_message(output_message)
        self._send_support_docs_if_any()
        self._send_customizations_if_any(position="after")

        agent_output = self._prepare_agent_output()
        return SuccessProcessSkillOutput(
            execution_id=self.execution_id,
            payload=agent_output.model_dump(exclude_none=True),
        )

    def _send_customizations_if_any(self, position: str) -> None:
        """Send customization messages for given position."""
        if self.current_agent.first_message_customizations and self.is_first_agent_message():
            for msg_customization in self.current_agent.first_message_customizations:
                if msg_customization.position == position:
                    self.send_custom_message(msg_customization)

    def send_laas_message(self, output_message: dict):
        """Send message via LaaS client, checking for audio preference."""
        send_laas_message_with_audio_support(
            claim_id=self.claim_id,
            message_str=output_message["content"],
            agent_name=self.current_agent.name,
            prefers_audio=self.claim_cfg_mem.claim_config.prefers_audio,
            langfuse_trace_id=self.request_id,
            header_args=self.header_args,
        )

    def _update_claim_config_current_agent_name(self, agent_name: str) -> None:
        """Update the current agent name in the claim config."""
        if agent_name == shared_agents.abandoned_claim_reactivation.name:
            return

        config_crud.update_claim_config_current_agent(
            table=table,
            partner_id=self.partner_id,
            claim_id=self.claim_id,
            current_agent_name=agent_name,
        )
        self.claim_cfg_mem.claim_config.current_agent_name = agent_name
        logger.debug(f"Updated current agent name to: {agent_name}")

    def _prepare_agent_output(self) -> AgentOutput:
        """Create and configure the agent output."""
        agent_output = AgentOutput()
        if cfg.DEBUG_MODE:
            agent_output.memory = self.memory

        return agent_output

    def is_flag_enabled(self, flag: str) -> bool:
        return flag in self.feature_flags

    def process_tool_audit(self, audit_agent_name: str) -> ToolAuditResult:
        """Process a tool call through an audit agent to verify if it's appropriate."""
        if audit_agent_name not in self.AGENT_MAP:
            logger.warning(f"Audit agent '{audit_agent_name}' not found")
            return ToolAuditResult(approved=True)  # Default to approve if agent not found

        try:
            audit_agent = self.AGENT_MAP[audit_agent_name]
            logger.info(f"Audit agent: {audit_agent}")
            audit_response = self.invoke(agent=audit_agent, messages=[])

            # Parse the response to get the structured result
            content = audit_response.content
            if isinstance(content, str) and "```json" in content:
                # Extract JSON if it's wrapped in markdown code blocks
                json_str = content.split("```json")[1].split("```")[0].strip()
                result_dict = json.loads(json_str)
            elif isinstance(content, str) and content.startswith("{"):
                # Direct JSON string
                result_dict = json.loads(content)
            else:
                # Default to approval if can't parse
                logger.warning(f"Could not parse audit result from content: {content}")
                return ToolAuditResult(approved=True)

            return ToolAuditResult.model_validate(result_dict)

        except Exception as e:
            logger.error(f"Error in audit: {e}")
            return ToolAuditResult(approved=True)  # Default to approve on error

    def is_first_agent_message(self) -> bool:
        """Check if this is the first message from the current agent."""
        assistant_messages = self.laas_messages_mem.assistant_messages

        if not assistant_messages:
            return True

        return assistant_messages[-1].agent_name != self.current_agent.name

    def send_custom_message(self, msg_customization: MessageCustomization) -> None:
        """Send support documents with custom message to client via LaaS server."""
        message_sender.send_custom_message(
            claim_id=self.claim_id,
            agent_name=self.current_agent.name,
            msg_customization=msg_customization,
            support_docs=self.support_docs,
            langfuse_trace_id=self.request_id,
        )

    def _publish_agent_alert_if_needed(self, agent: SubAgent) -> None:
        """Publish an alert if the agent has an alert message configured."""
        if agent.alert_message:
            self.publish_alert(f"🔔 Alerta do Agente: `{agent.name}`", agent.alert_message)

    def publish_alert(
        self,
        title: str,
        message: str,
        channel_name: str = cfg.external_services.LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME,
        color_name: Literal["green", "yellow", "red"] = "yellow",
    ) -> bool:
        """Send a Slack alert with claim context."""
        return send_claim_slack_alert(
            title=title,
            fields=[SlackField(title="Msg", value=message)],
            claim=self.claim_mem.claim,
            request_id=self.request_id,
            agent_name=self.current_agent.name,
            channel=channel_name,
            color_name=color_name,
            execution_id=self.execution_id,
        )

    def _handle_image_evaluation(self) -> Optional[ProcessSkillOutput]:
        """Evaluate last user image and return output if image needs handling, else None."""

        if not self.current_agent.check_document_quality:
            return None

        last_user_image_messages = self.laas_messages_mem.last_user_messages_with_media
        if not last_user_image_messages:
            return None

        logger.info("Handling Ask Docs to Client agent logic for received image.")
        document_id = last_user_image_messages[0].media.document_id

        try:
            logger.info(f"Calling document pipeline for document_id: {document_id}")
            evaluation_result = image_eval.evaluate_document_quality(document_id, self.header_args)
            self.publish_alert("🔍 Avaliação de Qualidade de Documento", "Agent de avaliação de qualidade foi ativado.")

            if not evaluation_result.get("is_valid", False):
                logger.warning(f"Image is not valid for continue the process. Document ID: {document_id}")
                user_instructions = evaluation_result.get("user_instructions", "Por favor, envie uma imagem mais clara do seu documento.")

                support_doc_code = "how_to_photograph_documents"
                support_doc = self.support_docs[support_doc_code]

                last_10_msgs = self.laas_messages_mem.laas_messages[-10:]

                # Check if any of the last 10 messages sent a media with a document_id matching the support doc's document_ids
                support_doc_already_sent = any(msg.media is not None and msg.media.document_id in support_doc.document_ids for msg in last_10_msgs)

                if not support_doc_already_sent:
                    msg_customization = MessageCustomization(
                        support_docs_codes=[support_doc_code],
                        message=user_instructions,
                    )
                    self.send_custom_message(msg_customization)
                else:
                    # If already sent, just send the instructions again without the support doc
                    self.send_laas_message({"content": user_instructions})

                return SuccessProcessSkillOutput(
                    execution_id=self.execution_id,
                    payload={},
                )

        except Exception as e:
            logger.error(f"Error during document evaluation pipeline for document_id {document_id}: {e}")
            error_message = "Ocorreu um erro ao tentar analisar a imagem do seu documento. Por favor, tente novamente mais tarde."
            return FailedProcessSkillOutput(
                execution_id=self.execution_id,
                error=error_message,
            )
        return None

    def _send_support_docs_if_any(self):
        """Send support documents to the client."""
        if not self.support_docs_to_send:
            logger.debug("No support docs to send")
            return

        logger.info(f"Sending {len(self.support_docs_to_send)} support documents")
        for support_doc in self.support_docs_to_send:
            # Send each support doc without any additional message text
            # The main message was already sent, these are just the document attachments
            msg_customization = MessageCustomization(
                support_docs_codes=[support_doc.code], message="", position="after"  # Empty message since the main message was already sent
            )
            self.send_custom_message(msg_customization)

    def error_callback(self, base_payload: BaseLambdaPayload, input_: ProcessSkillInput) -> bool:
        """
        Handle error callback for the base agent.
        Updates claim execution status to failed and publishes error alert to Slack.
        """
        try:
            # Initialize conversation context to access claim and execution data
            self.initialize_conversation_context(input_)

            # Extract error context from base payload
            error_context = {
                "state_machine": base_payload.Context.StateMachine.Name,
                "execution_id": base_payload.Context.Execution.Name,
                "input_type": base_payload.Body.get("input_type"),
                "errors": {k: v for k, v in base_payload.Body.items() if "error" in k},
            }

            error_message = "Houve uma falha ao processar a mensagem do cliente. Um alerta foi enviado para o suporte."
            error_type = "ClaimProcessingError"
            if error_context["errors"]:
                error_details = next(iter(error_context["errors"].values()))
                error_message = f"{error_message}\nDetalhes: {flatten_multiline_text(str(error_details))[:200]}"

            # Update claim execution status to failed
            self._update_claim_execution_status(ClaimExecutionStatus.FAILED)
            logger.info(f"Updated claim execution {self.execution_id} status to FAILED for claim {self.claim_id}")

            # Publish error alert to Slack
            fields = [
                SlackField(title="Error Type", value=error_type, short=True),
                SlackField(title="Claim ID", value=self.claim_id, short=True),
                SlackField(title="Execution ID", value=self.execution_id, short=True),
                SlackField(title="Agent", value=self.current_agent.name if hasattr(self, "current_agent") else "Unknown", short=True),
            ]

            # Add error details if present
            if error_context["errors"]:
                for error_key, error_value in error_context["errors"].items():
                    error_str = flatten_multiline_text(str(error_value)).replace("`", " ")[:200]
                    fields.append(SlackField(title=error_key, value=f"`{error_str}`", short=False))

            success = send_claim_slack_alert(
                title=f"❌ Base Agent Error: `{self.__full_name__}`",
                fields=fields,
                claim=self.claim_mem.claim,
                request_id=self.request_id,
                agent_name=self.current_agent.name if hasattr(self, "current_agent") else "Unknown",
                channel=cfg.external_services.LIA_NEED_TECH_ACTION_SLACK_CHANNEL_NAME,
                color_name="red",
                execution_id=self.execution_id,
            )
            logger.info(f"Slack alert {'sent' if success else 'failed'} for claim {self.claim_id}")
            return True

        except Exception as e:
            logger.exception(f"Error in error_callback for claim {getattr(self, 'claim_id', 'unknown')}: {e}")
            return False

    def _get_company_info(self, input_: ProcessSkillInput) -> Dict[str, Any]:
        """Extract and enhance company information."""
        company_info = utils.extract_company_info(input_.header_args)
        logger.info(f"Company_info: {company_info}")

        if self.partner_config_mem.partner_config:
            company_info.update({"FAQ": self.partner_config_mem.partner_config.partner_info})

        return company_info.copy()

    def _check_agent_validity_and_ai_status(self) -> Optional[ProcessSkillOutput]:
        """
        Check agent validity and AI status to determine if processing should continue.

        Returns:
            ProcessSkillOutput if processing should stop early, None if should continue
        """
        is_shared_agent = self.current_agent in shared_agents.AGENTS
        is_ai_enabled = self.claim_mem.claim.ai_enabled
        is_valid_agent = self.current_agent in self.VALID_AGENTS_BY_STAGE.get(self.claim_mem.claim.stage, [])

        if is_shared_agent:
            logger.debug("Shared agent, continuing with flow")
            return None

        if is_ai_enabled:
            if not is_valid_agent:
                raise ValueError(
                    f"Current agent `{self.current_agent.name}` is not valid for stage `{self.claim_mem.claim.stage}`. Valid agents: {self.VALID_AGENTS_BY_STAGE.get(self.claim_mem.claim.stage, [])}"
                )
            logger.debug("AI enabled and agent valid, continuing with default flow")
        else:
            if not is_valid_agent:
                logger.info("AI disabled and agent invalid, returning success without processing")
                return self.prepare_success_output()
            elif not self.current_agent.proceed_when_ai_disabled:
                logger.info("AI disabled, agent valid but not configured to proceed, returning success")
                return self.prepare_success_output()
            logger.debug("AI disabled but agent valid and configured to proceed, continuing with flow")
        return None

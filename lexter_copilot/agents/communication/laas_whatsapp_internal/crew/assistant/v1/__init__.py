from copy import deepcopy
from typing import Dict, List, Optional, Tuple

from lexter_copilot.agents.communication.laas_whatsapp_internal.base import ConversationStepStatus, LaasWhatsappInternalBaseAgent
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1 import agents
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1.agents import SubAgent
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1.tools import NO_ARGS_TOOL_NAMES, TOOLS_MAP
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.core.step_functions import BaseLambdaPayload
from lexter_copilot.external_services import urls
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.slack.schemas import SlackField
from lexter_copilot.external_services.slack.send_thread_message_slack_alert import send_thread_message_slack_alert
from lexter_copilot.memory.base import AgentMemory, MemoryKey
from lexter_copilot.memory.pieces.claim import ClaimMemoryPiece
from lexter_copilot.memory.pieces.claim_cfg import ClaimCfgMemoryPiece
from lexter_copilot.memory.pieces.current_date import CurrentDateMemoryPiece
from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece
from lexter_copilot.memory.pieces.requester_info import RequesterInfoMemoryPiece
from lexter_copilot.memory.pieces.thread_messages import ThreadMessagesMemoryPiece
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.services.laas_assistant import crud
from lexter_copilot.services.laas_assistant.actions import SendSlackNotificationAction, send_slack_notification
from lexter_copilot.services.laas_assistant.schemas import (
    ActionStatus,
    AssistantAgentPayload,
    ExecutionStatus,
    MessageResultData,
    ThreadMessage,
    ThreadMessageEnhanced,
)
from lexter_copilot.services.partner_configs.crud import get_partner_config
from lexter_copilot.simple_utils import flatten_multiline_text

assistant_table = get_assistant_table()
agent_location = "communication/laas_whatsapp_internal/crew/assistant/v1"


class Agent(LaasWhatsappInternalBaseAgent):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(
            agent_location=agent_location,
            load_prompts=False,
            skip_agent_config_load=True,
            is_laas=True,
            *args,
            **kwargs,
        )

    def initialize_crew_params(self) -> None:
        """Initialize assistant crew-specific parameters."""
        self.AGENT_MAP = deepcopy(agents.AGENT_MAP)
        self.DEFAULT_INITIAL_AGENT = agents.DEFAULT_INITIAL_AGENT
        self.support_docs = {}
        self.NO_ARGS_TOOL_NAMES = NO_ARGS_TOOL_NAMES
        self.TOOLS_MAP = TOOLS_MAP
        self.iteractive_messages = []
        self.appended_messages = []

    def initialize_conversation_context(self, input_: ProcessSkillInput) -> None:
        """Initialize agent context with thread message details and memory."""

        self.input_ = input_
        self.header_args = input_.header_args
        self.feature_flags = input_.feature_flags
        self.execution_id = input_.execution_id
        self.request_id = input_.header_args.request_id or ""
        self.agent_input = AssistantAgentPayload(**input_.payload)

        # Store message details for easier access
        self.user_id = self.agent_input.user_id
        self.thread_id = self.agent_input.thread_id
        self.thread_msg_id = self.agent_input.thread_message_id
        logger.info(f"Check traces at {urls.langfuse_trace(self.thread_msg_id)}")

        # Get thread and thread messages
        self.thread = crud.get_thread_or_raise(assistant_table, self.user_id, self.thread_id)
        self.thread_msgs: List[ThreadMessageEnhanced] = crud.get_all_thread_messages(assistant_table, self.user_id, self.thread_id)
        self.thread_msg: ThreadMessageEnhanced = [msg for msg in self.thread_msgs if msg.message_id == self.thread_msg_id][0]
        self.claim_id = self.thread_msg.metadata.get("claim_id")

        # Initialize memory with thread messages
        self.memory = AgentMemory()

        # Initialize claim memory
        if self.claim_id:
            claim = laas_client.get_claim(self.claim_id)  # Claim memory for basic claim information
            self.claim_mem = ClaimMemoryPiece(
                partner_id=claim.partner_id,
                claim_id=self.claim_id,
                execution_timestamp=input_.execution_timestamp,
            )
            self.memory.pieces[MemoryKey.CLAIM] = self.claim_mem

            self.partner_id = claim.partner_id
            self.partner_config = get_partner_config(self.partner_id)

            self.laas_messages_mem = LaasMessagesMemoryPiece(
                partner_id=self.partner_id,
                claim_id=self.claim_id,
                execution_timestamp=input_.execution_timestamp,
            )
            self.memory.pieces[MemoryKey.LAAS_MESSAGES] = self.laas_messages_mem

            # Requester info memory
            self.requester_info_mem = RequesterInfoMemoryPiece(
                partner_id=self.partner_id,
                claim_id=self.claim_id,
            )
            self.memory.pieces[MemoryKey.REQUESTER_INFO] = self.requester_info_mem

            # Claim configuration memory
            self.claim_cfg_mem = ClaimCfgMemoryPiece(
                partner_id=self.partner_id,
                claim_id=self.claim_id,
                execution_timestamp=input_.execution_timestamp,
                claim_mem=self.claim_mem,
                laas_messages_mem=self.laas_messages_mem,
                partner_config=self.partner_config,
            )
            self.memory.pieces[MemoryKey.CLAIM_CFG] = self.claim_cfg_mem

        # Add thread messages to memory
        self.thread_messages_mem = ThreadMessagesMemoryPiece(
            user_id=self.user_id,
            thread_id=self.thread_id,
        )
        self.memory.pieces[MemoryKey.THREAD_MESSAGES] = self.thread_messages_mem

        # Add current date memory
        self.current_date_mem = CurrentDateMemoryPiece()
        self.memory.pieces[MemoryKey.CURRENT_DATE] = self.current_date_mem

        self.thread_messages_mem.load()

    def _determine_initial_agent(self) -> SubAgent:
        """
        Always restart with the default initial agent, but track the last agent for context.
        """
        last_agent_name = None

        # Check what the last agent was for context
        if self.thread.current_agent:
            last_agent_name = self.thread.current_agent
        else:
            # Check last message's agent_name
            ordered_agent_names = [m.agent_name for m in self.thread_messages_mem.messages if m.agent_name]
            if ordered_agent_names:
                last_agent_name = ordered_agent_names[-1]

        # If there was a previous agent different from the default, add context message
        if last_agent_name and last_agent_name != self.DEFAULT_INITIAL_AGENT.name:
            context_message = f"Retomando conversa (último agente: {last_agent_name})"
            self.appended_messages.append({"role": "system", "content": context_message})
            logger.info(f"Restarting with default agent, last agent was: {last_agent_name}")

        # Always return the default initial agent
        return self.AGENT_MAP[self.DEFAULT_INITIAL_AGENT.name]

    def skill_predict(self, input_: ProcessSkillInput) -> ProcessSkillOutput:  # noqa: C901
        """
        Main method to process input and generate appropriate responses.

        Handles the conversation flow by invoking the LLM, executing tool calls,
        and preparing the final output.
        """
        self.initialize_crew_params()
        self.initialize_conversation_context(input_)

        self.current_agent = self._determine_initial_agent()
        if self.thread.current_agent != self.current_agent.name:
            self._update_thread_current_agent_name(self.current_agent.name)

        # Main conversation loop
        max_iterations = 3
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
                return output

        # If we reach here, we've hit the max iterations limit
        if iteration_count >= max_iterations and last_status != ConversationStepStatus.BREAK:
            logger.warning(f"Reached maximum iterations limit ({max_iterations}) in conversation loop")
            # Note: Assistant agent doesn't have publish_alert method, so we'll just log the warning

        # Handle break case - extract assistant response and mark message processed
        content = ""
        if self.appended_messages:
            content = str(self.appended_messages[-1].get("content", ""))

        # Create result data with assistant response
        result = MessageResultData(
            markdown_content=content,
            actions=[],
            files=[],
        )

        # Finalize conversation
        self._update_thread_current_agent_name(self.current_agent.name)
        self.mark_message_processed_with_result(result)

        return SuccessProcessSkillOutput(
            execution_id=self.input_.execution_id,
            payload={},
        )

    def error_callback(self, base_payload: BaseLambdaPayload, input_: ProcessSkillInput) -> bool:
        """
        Handle error callback for the assistant agent.
        Updates thread message status to failed and publishes error alert to Slack.
        """
        # Extract error information from kwargs if available
        agent_input = AssistantAgentPayload(**input_.payload)
        self.thread_id = agent_input.thread_id
        self.thread_msg_id = agent_input.thread_message_id
        thread_msg = crud.get_thread_message(assistant_table, self.thread_id, self.thread_msg_id)
        assert thread_msg is not None
        self.thread_msg = thread_msg

        # Extract error context from base payload
        error_context = {
            "state_machine": base_payload.Context.StateMachine.Name,
            "execution_id": base_payload.Context.Execution.Name,
            "input_type": base_payload.Body.get("input_type"),
            "errors": {k: v for k, v in base_payload.Body.items() if "error" in k},
        }

        error_message = "Houve uma falha ao processar a mensagem do assistente. Um alerta foi enviado para o suporte."
        error_type = "AssistantProcessingError"
        if error_context["errors"]:
            error_details = next(iter(error_context["errors"].values()))
            error_message = f"{error_message}\nDetalhes: {flatten_multiline_text(str(error_details))[:200]}"
        # Update message execution status to failed
        self.mark_message_failed(error_message)
        logger.info(f"Updated thread message {self.thread_msg_id} status to FAILED")

        # Publish error alert to Slack
        fields = [
            SlackField(title="Error Type", value=error_type, short=True),
            SlackField(title="Thread ID", value=self.thread_id, short=True),
            SlackField(title="Message ID", value=self.thread_msg_id, short=True),
        ]
        success = send_thread_message_slack_alert(
            title=f"❌ Assistant Agent Error: `{self.__full_name__}`",
            fields=fields,
            thread_message=self.thread_msg,
            request_id=base_payload.Context.Execution.Name,
        )
        logger.info(f"Slack alert {'sent' if success else 'failed'} for thread message {self.thread_msg_id}")
        return True

    def _update_thread_current_agent_name(self, agent_name: str) -> None:
        """Update the current agent name in the thread."""
        self.thread.current_agent = agent_name
        crud.update_thread(assistant_table, self.user_id, self.thread_id, current_agent=agent_name)

    def _prepare_initial_replacement_map(self) -> Dict[str, str]:
        """Prepare the replacement map for the initial message."""
        AGENTS_STR = "\n".join([agent.get_info() for agent in self.AGENT_MAP.values()])
        TOOLS_STR = "\n".join([f"{tool.name}: {tool.description}" for tool in self.TOOLS_MAP.values()])
        return {"AGENTS": AGENTS_STR, "TOOLS": TOOLS_STR}

    def _conversation_step(self) -> Tuple[ConversationStepStatus, Optional[ProcessSkillOutput]]:
        """Process a single step in the conversation loop."""
        initial_replacement_map = self._prepare_initial_replacement_map()
        response = self.invoke(
            agent=self.current_agent,
            messages=[],
            appended_messages=self.appended_messages,
            replace_map=initial_replacement_map,
        )

        # Process LLM response directly
        tool_calls = response.additional_kwargs.get("tool_calls")
        self.iteractive_messages.append({"role": "assistant", "content": response.content})
        if response.content:
            self.appended_messages.append({"role": "developer", "content": response.content})

        if not tool_calls:
            return ConversationStepStatus.BREAK, None

        return self._process_tool_calls(tool_calls)

    # def skill_predict_deprecated(self, input_: ProcessSkillInput) -> ProcessSkillOutput:
    #     """Process the skill input and return appropriate output."""
    #     self.initialize_conversation_context(input_)

    #     # Select appropriate agent based on request type
    #     if self._is_batch_processing_request():
    #         self.current_agent = self.AGENT_MAP["Batch Processing Agent"]
    #     else:
    #         self.current_agent = agents.legal_ops_default_agent

    #     try:
    #         self.update_message_execution_status(ExecutionStatus.IN_PROGRESS)

    #         # Determine request type and handle accordingly
    #         # Dossie generation is now handled by the generate_claim_dossie tool
    #         # which returns NO_FURTHER_ACTION and processes everything automatically
    #         elif self._is_batch_processing_request():
    #             result = self._handle_batch_processing_request()
    #         else:
    #             result = self._handle_regular_request()

    #         self.mark_message_processed_with_result(result)

    #         return SuccessProcessSkillOutput(
    #             execution_id=input_.execution_id,
    #             payload={},
    #         )
    #     except Exception as e:
    #         self.update_message_execution_status(ExecutionStatus.FAILED)
    #         self._send_error_notification(e)
    #         return FailedProcessSkillOutput(
    #             execution_id=input_.execution_id,
    #             payload={},
    #             error=str(e),
    #         )

    def _is_batch_processing_request(self) -> bool:
        """Check if the current request is for batch processing."""
        content_lower = self.thread_msg.content.lower()
        batch_keywords = [
            "lote",
            "batch",
            "múltiplos casos",
            "vários casos",
            "listar casos",
            "casos em",
            "última mensagem",
            "processar casos",
            "estágio",
        ]
        return any(keyword in content_lower for keyword in batch_keywords)

    # _handle_dossie_request method removed - now handled by generate_claim_dossie tool

    def _handle_batch_processing_request(self) -> MessageResultData:
        """Handle batch processing request."""
        # Get agent response using the batch processing agent with tools
        agent_response = self.invoke(agent=self.current_agent, messages=[])
        content = str(agent_response.content)

        # Prepare notification info
        additional_info = {
            "Mensagem": self.thread_msg.content[:100] + "..." if len(self.thread_msg.content) > 100 else self.thread_msg.content,
            "Tipo": "Processamento em lote",
        }
        if self.claim_id and self.claim_id != "unknown":
            additional_info["Acessar Caso"] = urls.claim(self.claim_id)

        # Create notification action
        notification_action = SendSlackNotificationAction(
            message="Processamento em lote executado",
            channel_name=cfg.external_services.FEATURE_FLAGS_SLACK_CHANNEL_NAME,
            status=ActionStatus.PENDING,
            message_type="AVISO",
            additional_info=additional_info,
            context={
                "user_id": self.thread_msg.user_id,
                "partner_id": self.partner_id,
            },
        )

        notification_action = send_slack_notification(notification_action)

        return MessageResultData(
            markdown_content=content,
            actions=[notification_action],
            files=[],
        )

    def _handle_regular_request(self) -> MessageResultData:
        """Handle regular agent response request."""
        # Get agent response
        agent_response = self.invoke(agent=self.current_agent, messages=[])
        content = str(agent_response.content)

        # Prepare notification info
        additional_info = {
            "Mensagem": self.thread_msg.content[:100] + "..." if len(self.thread_msg.content) > 100 else self.thread_msg.content,
            "Resposta": content[:100] + "..." if len(content) > 100 else content,
        }
        if self.claim_id and self.claim_id != "unknown":
            additional_info["Acessar Caso"] = urls.claim(self.claim_id)

        # Create notification action
        notification_action = SendSlackNotificationAction(
            message="Nova mensagem processada pelo assistente",
            channel_name=cfg.external_services.FEATURE_FLAGS_SLACK_CHANNEL_NAME,
            status=ActionStatus.PENDING,
            message_type="AVISO",
            additional_info=additional_info,
            context={
                "user_id": self.thread_msg.user_id,
                "partner_id": self.partner_id,
            },
        )

        notification_action = send_slack_notification(notification_action)

        return MessageResultData(
            markdown_content=content,
            actions=[notification_action],
            files=[],
        )

    def _send_error_notification(self, error: Exception) -> None:
        """Send error notification to Slack."""
        try:
            additional_info = {"Erro": str(error)[:200]}
            if self.claim_id:
                additional_info["Acessar Caso"] = urls.claim(self.claim_id)

            error_action = SendSlackNotificationAction(
                message="Erro ao processar mensagem",
                channel_name=cfg.external_services.LIA_DOCUMENTS_SLACK_CHANNEL_NAME,
                status=ActionStatus.PENDING,
                message_type="AÇÃO",
                responsible_person="@tech_team",
                deadline="24 horas",
                additional_info=additional_info,
                context={
                    "user_id": self.thread_msg.user_id,
                    "partner_id": self.partner_id,
                },
            )
            send_slack_notification(error_action)
        except Exception:
            pass  # Suppress errors in error reporting

    def get_thread_message(self) -> ThreadMessage:
        thread_message = crud.get_thread_message(
            assistant_table,
            thread_id=self.thread_id,
            message_id=self.thread_msg_id,
            populate_urls=False,
        )
        if thread_message is None:
            raise ValueError("Thread message not found")
        return thread_message

    def update_message_execution_status(self, execution_status: ExecutionStatus) -> None:
        """Update the execution status of the current message."""
        crud.update_message_execution_status(
            assistant_table,
            thread_id=self.thread_id,
            message_id=self.thread_msg_id,
            execution_status=execution_status,
        )

    def mark_message_processed_with_result(self, result: MessageResultData) -> None:
        """Mark the current message as processed with the given result data."""
        crud.mark_message_processed_with_result(
            assistant_table,
            thread_id=self.thread_id,
            message_id=self.thread_msg_id,
            result=result,
        )

    def mark_message_failed(self, error_message: str) -> None:
        """Mark the current message as failed."""
        crud.mark_message_processed_with_result(
            assistant_table,
            thread_id=self.thread_id,
            message_id=self.thread_msg_id,
            execution_status=ExecutionStatus.FAILED,
            result=MessageResultData(markdown_content=error_message, actions=[], files=[]),
        )


if __name__ == "__main__":
    from lexter_copilot.core.database import get_assistant_table
    from lexter_copilot.experiments.utils import try_get_process_skill_input_output
    from lexter_copilot.schemas.base import HeaderArgs
    from lexter_copilot.schemas.skills import ProcessSkillInput

    print("How would you like to process?")
    print("1. Using request_id")
    print("2. Using thread message")

    # choice = input("Enter your choice (1 or 2): ")
    choice = "1"

    if choice == "1":
        # Get input using request_id
        request_id = "7565554400964626b088b6cdde98ffc2"
        input_, _ = try_get_process_skill_input_output(request_id)

        if not input_:
            raise ValueError(f"Could not get input data for request_id {request_id}")

    elif choice == "2":
        # Get the assistant table
        table = get_assistant_table()

        # Thread ID to process
        thread_id = "8fe97e9c07d4497b96175dc411ec1a3a"
        message_id = "b8afa0d5bb9f451d9c9aba7ce12d3e99"
        user_id = "683dcc6cafdbbf804cf5aa70"
        message = crud.get_thread_message(table, thread_id, message_id)

        # Create input for processing
        payload = AssistantAgentPayload(user_id=user_id, thread_id=thread_id, thread_message_id=message_id)

        input_ = ProcessSkillInput(
            skill_id="laas_assistant",
            payload=payload.model_dump(),
            header_args=HeaderArgs.model_validate(
                {
                    "x-user-id": user_id,
                    "x-partner-id": "6821f90f219d6482dbad22f7",
                    "x-claim-id": message.metadata.get("claim_id") if message and message.metadata else None,
                    "x-lexter-origin": "laas-assistant",
                    "x-session-id": str(thread_id),
                    "x-request-id": str(message_id),
                    "x-platform": "web",
                    "x-company-product": "LAAS",
                    "x-device": "web",
                    "x-source": "laas-assistant-api",
                },
            ),
        )
    else:
        raise ValueError("Invalid choice. Please select 1 or 2.")

    agent = Agent()
    self = agent

    output = agent.skill_predict(input_)
    print(output.model_dump_json(indent=2))

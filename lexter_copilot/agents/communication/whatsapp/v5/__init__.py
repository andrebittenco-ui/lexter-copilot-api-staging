import json
from copy import deepcopy
from typing import Any, Dict, List, Optional

from langchain_core.language_models import LanguageModelInput
from langchain_core.messages import BaseMessage
from langchain_core.runnables import Runnable

from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.agents.communication.schemas import (
    ApplicantInfo,
    CaseSummaryAction,
    InvokeLawyerAction,
    SendWhatsAppMessageAction,
    TicketSummaryAction,
)
from lexter_copilot.agents.communication.whatsapp import utils
from lexter_copilot.agents.communication.whatsapp.schemas import AgentInput, AgentOutput
from lexter_copilot.agents.communication.whatsapp.v5 import agents, tools
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_table
from lexter_copilot.crud import ticket
from lexter_copilot.external_services.clients import copilot_client
from lexter_copilot.external_services.lite_llm import create_chat_openai
from lexter_copilot.schemas.skills import FailedProcessSkillOutput, ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput


class Agent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(agent_location="communication/whatsapp/v5", load_prompts=False)

        # Agente vem depois do case_detail_agent que responde dúvidas do usuário.
        self.case_question_answer_agent = agents.SubAgent(
            name="Case Question Answer",
            instructions="""
                "Você é um advogado especialista continuando uma conversa previamente iniciada. "
                "Você irá receber todas as informações do caso do cliente. "
                "Além disso, receberá o histórico de mensagens do cliente. "
                "Pergunte qual é a dúvida da pessoa sobre o caso. "
                "Entenda a dúvida do cliente e responda com base nas informações informadas. "
                "Caso ela já tenha falado a dúvida, responda essa dúvida com base nas informações fornecidas"
                "Não forneça informações que o cliente não pediu. "
                "Não forneça recomendações sobre próximo passos, se o cliente quiser, use a tool escalate_to_lawyer.. "
                "Caso a dúvida da pessoa não esteja nas informações fornecidas, não assuma nada e use a tool escalate_to_lawyer. "
                "Se o cliente trouxer novas informações, atualize o resumo do caso usando a tool transfer_to_update_case_summary. "
                "Caso a pessoa identifique que está no fluxo errado, ou que a última triagem estava errada, use a tool return_tool para retornar para o agente de triagem. "
                "Caso a pessoa não tenha mais dúvidas use a tool finish_chat_and_summary_to_lawyer e escreva uma mensagem agradecendo o contato. "
                "{{short_memory}} "
                "Escreva em texto corrido. "
            """,
            tools=[
                tools.escalate_to_lawyer,
                tools.finish_chat_and_summary_to_lawyer,
                tools.transfer_to_update_case_summary,
                tools.return_tool,
                # tools.date_time_tool,
            ],
        )

        # Primeiro agente, faz a recepção.
        self.front_desk = agents.SubAgent(
            name="Front Desk",
            instructions=(
                "Você trabalha em um escritório de advocacia. "
                "Seja cordial, receptivo e tenha empatia pela situação do cliente. "
                "Caso a pessoa já fale o problema dela, não pergunte com o que você pode ajudar hoje. "
                "Você aceita mensagens de áudio. "
                "Apresente-se brevemente falando que trabalha no ESCRITORIO_DE_ADVOCACIA. "
                "Converse com o cliente e procure entender o contexto de forma geral. "
                "Caso a pessoa não tenha se apresentando ou você não saiba o nome, pergunte o nome. "
                "Somente se o cliente perguntar com o que você pode ajudar, diga que consegue ajudar com problemas jurídicos, acompanhamento de processos, duvidas administrativas do escritório ou pagamentos. "
                "Não forneça informações sobre localização, contato, endereço, etc. "
                "Em vez de perguntar número do processo ou informações adicionais, use a tool transfer_to_triage_agent. "
                "Uma vez que você tenha uma compreensão geral do assunto, use a tool transfer_to_triage_agent. "
                "Se o cliente encerrar a conversa ou falar que não precisa mais, use imediatamente a tool finish_chat_and_summary_to_lawyer. "
                "Não mencione o agente de triagem em hipotese nenhuma, somente transfira. "
                "inclua um resumo do que foi conversado em texto corrido. "
                "Sempre escreva em texto corrido. "
                "Dados do ESCRITORIO_DE_ADVOCACIA e do cliente: "
                """
                "{{short_memory}} "
                """
            ),
            tools=[
                tools.transfer_to_triage_agent,
                tools.finish_chat_and_summary_to_lawyer,
                # tools.date_time_tool,
            ],
        )

        # Responsável por triar o caso, vem depois do front desk
        self.triage_agent = agents.SubAgent(
            name="Triage Agent",
            instructions=(
                "Use a tool transfer_to_legal_triage caso seja um assunto jurídico ou problema cabível de processo juridico. "
                "Use a tool transfer_to_legal_triage caso seja acompanhamento de processos ou casos. "
                "Use a tool transfer_to_other_triage se for outro assunto, como parte administrativa ou algum outro pedido do cliente. "
            ),  # Esse aqui não precisa de memória.
            tools=[
                tools.transfer_to_legal_triage,
                tools.transfer_to_other_triage,
            ],
            tool_choice="required",
        )

        # Especialista de triagem juridica, vem depois do Triage Agent
        self.legal_triage_agent = agents.SubAgent(
            name="Legal Triage",
            instructions=(
                "Use a tool transfer_to_question_asker caso seja um novo problema, dúvida ou caso jurídico. "
                "Use a tool transfer_to_question_asker caso a pessoa esteja com um problema com um advogado. "
                "Use a tool transfer_to_show_cases_agent caso a pessoa esteja falando sobre um acompanhamento de processo ou adicionar novas informações a um processo. "
                "Sempre use suas tools para transferir."
                "Não fale que vai transferir, só transfira. "
                "Dados do escritório e do cliente: "
                """
                "{{short_memory}} "
                """
            ),
            tools=[
                tools.transfer_to_question_asker,
                tools.transfer_to_show_cases_agent,
            ],
            tool_choice="required",
        )

        # Responsável por atualizar o caso do cliente, vem depois do fluxo de consultar o caso ou processo.
        self.update_case_summary = agents.SubAgent(
            name="Update Case Summary",
            instructions="""
                    Você é um advogado experiente.
                    Você receberá o contexto de um caso de um cliente.
                    Seu trabalho é atualizar o resumo do caso.
                    Não remova informações já existentes, apenas adicione novas informações.
                    Após atualizar o resumo, use a tool transfer_to_case_question_answer.
                    Se baseie somente na conversa com o usuário.
                    Dados do escritório e do cliente:
                    "{{short_memory}} "

                    O texto deve vir na seguinte formatação:

                    **Resumo Jurídico**

                    **1. Identificação das Partes**
                    - bullet points

                    **2. Área Jurídica**
                    - Texto corrido

                    **3. Fatos**
                    - Texto corrido

                    **4. Documentação e provas**
                    - bullet points

                    **5. Questões Jurídicas**
                    - bullet points

                    **6. Recomendações**
                        - bullet points

                    **7. Conclusão**
                        - Texto corrido

                    Não faça preâmbulo.
                """,
            tools=[tools.update_case_summary, tools.transfer_to_case_question_answer],
        )

        # Vem após a triagem especialista juridica, responsável por pegar todos os casos dos clientes e perguntal sobre qual quer falar.
        self.show_cases_agent = agents.SubAgent(
            name="Show Cases",
            instructions=(
                "Você é um advogado especialista continuando uma conversa previamente iniciada. "
                "Se o cliente não tiver nenhum caso, use imediatamente a tool escalate_to_lawyer. "
                "Liste os casos pelo nome para o cliente e pergunte sobre qual caso ele quer falar. "
                "Não liste o case_id e nem o status do caso. "
                "Se o cliente falar que não é nenhum desses, use a tool escalate_to_lawyer. "
                "Se o cliente identificar que está no fluxo errado, ou que a última triagem estava errada, use a tool return_tool para retornar para o agente de triagem. "
                "Quando o cliente escolher um caso identifique o case_id do mesmo. "
                "Use a tool transfer_to_case_question_answer com esse case_id. "
                "Dados do escritório e do cliente: "
                """
                "{{short_memory}} "
                """
            ),
            tools=[
                tools.transfer_to_case_question_answer,
                tools.escalate_to_lawyer,
                tools.return_tool,
            ],
        )

        self.question_asker_agent = deepcopy(agents.question_asker_agent)
        self.case_summary_lawyer = deepcopy(agents.case_summary_lawyer)
        self.case_summary_client = deepcopy(agents.case_summary_client)
        self.retry_contact = deepcopy(agents.retry_contact)
        self.ticket_summary_agent = deepcopy(agents.ticket_summary_agent)
        self.other_triage_agent = deepcopy(agents.other_triage_agent)
        self.name_extractor_agent = deepcopy(agents.name_extractor_agent)
        self.ask_docs_to_client_agent = deepcopy(agents.ask_docs_to_client_agent)

        self.agent_map = {
            "Front Desk": self.front_desk,
            "Triage Agent": self.triage_agent,
            "Legal Triage": self.legal_triage_agent,
            "Question Asker": self.question_asker_agent,
            "Case Summary Lawyer": self.case_summary_lawyer,
            "Case Summary Client": self.case_summary_client,
            "Case Question Answer": self.case_question_answer_agent,
            "Update Case Summary": self.update_case_summary,
            "Retry Contact": self.retry_contact,
            "Show Cases": self.show_cases_agent,
            "Ticket Summary": self.ticket_summary_agent,
            "Other Triage": self.other_triage_agent,
            "Ask Docs to Client": self.ask_docs_to_client_agent,
        }
        self.repeated_message_counter = 0

        self.tools = [
            tools.escalate_to_lawyer,
            tools.transfer_to_case_summary_client,
            tools.transfer_to_case_summary_lawyer,
            tools.transfer_to_question_asker,
            tools.transfer_to_administrative_sector,
            tools.transfer_to_financial_sector,
            tools.transfer_to_triage_agent,
            tools.transfer_to_case_question_answer,
            tools.transfer_to_update_case_summary,
            tools.transfer_to_legal_triage,
            tools.update_case_summary,
            tools.finish_chat_and_summary_to_lawyer,
            tools.return_tool,
            tools.transfer_to_show_cases_agent,
            tools.transfer_to_other_triage,
        ]

        self.table = get_table()

        self.extract_applicant_info = False
        self.flag_return_to_triage = False

    def create_llm_runnable(
        self,
        _tools: Optional[List[Any]] = None,
        tool_choice: Optional[str] = "auto",
        feature_flags: Optional[List[str]] = None,
    ) -> Runnable[LanguageModelInput, BaseMessage]:
        llm = create_chat_openai(model="gpt-4o", max_tokens=4096, temperature=0.1, feature_flags=feature_flags)
        if _tools:
            llm_with_tools = llm.bind_tools(_tools, tool_choice=tool_choice)
        else:
            llm_with_tools = llm
        return llm_with_tools

    def skill_predict(  # noqa
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        # Parse the input payload into an AgentInput object

        ticket_id = input_.header_args.get("ticket_id")

        if ticket.get_last_ticket_version(self.table, ticket_id) is None:
            logger.info("Empty memory, creating new ones.")
            metadata_memory = create_memory_data(input_)

            short_memory = ticket.ticket_schemas.TicketDB.model_validate(
                {
                    "ticket_id": ticket_id,
                    "company_id": metadata_memory["COMPANY_INFO"]["COMPANY_ID"],
                    "applicant_phone_number": metadata_memory["COMPANY_INFO"]["USER_NUMBER"],
                    "metadata": metadata_memory,
                }
            )

            ticket.insert_ticket(self.table, short_memory)
            logger.info("Done.")

        try:
            input_.payload["chat_history"] = json.loads(input_.payload["chat_history"])
            if input_.payload.get("subagent_name") == "Ticket Summary":
                logger.info("Formatting history to summary")
                input_.payload["chat_history"] = utils.format_chat_to_summary(input_.payload["chat_history"])
                self.extract_applicant_info = True
            else:
                input_.payload["chat_history"] = utils.format_chat_history(input_.payload["chat_history"])
        except TypeError:
            logger.warning("Chat history does not contains dicts. Parsing as list of strings.")
        agent_input = AgentInput.model_validate(input_.payload)

        current_agent = self.agent_map.get(agent_input.subagent_name, self.front_desk)
        messages = agent_input.chat_history

        if agent_input.subagent_name == "Front Desk":
            logger.info("Cleaning history")
            utils.del_memory(company_id=input_.header_args.company_id, user_number=input_.header_args.session_id)

        llm_runnable = self.create_llm_runnable(current_agent.tools, tool_choice=current_agent.tool_choice, feature_flags=input_.feature_flags)

        while True:
            logger.info("Invoking LLM with tools.")
            logger.info(f"Current agent: {current_agent.name}")

            short_memory, short_memory_formated = get_short_memory_and_format(self.table, ticket_id)
            logger.info(f"Memory: {short_memory_formated}")

            system_prompt = current_agent.instructions.replace("{{short_memory}}", short_memory_formated)

            logger.info(f"Current instructions: {system_prompt}")
            response = llm_runnable.invoke(
                input=[{"role": "system", "content": system_prompt}] + messages,
                extra_body=utils.prepare_extra_body(
                    base_agent=self,
                    current_agent_name=current_agent.name,
                    header_args=input_.header_args,
                ),
                timeout=60,
            )

            if self.extract_applicant_info:
                logger.info("Extracting applicant info")
                applicant_info = self._extract_applicant_info(input_, llm_runnable, messages)
            else:
                applicant_info = None

            logger.info(f"Response: {response}")
            message = response.content
            messages.append({"role": "assistant", "content": message})

            tool_call = response.additional_kwargs.get("tool_calls")
            logger.info(f"TOOL CALL: {tool_call}")
            if not tool_call:
                logger.info("No tool call found in response.")

                transfer_phrases = [
                    "vou transferir",
                    "vou registrar",
                    "vou encaminhar",
                    "vou repassar",
                    "vou precisar transferir",
                    "vou precisar registrar",
                    "vou precisar encaminhar",
                    "vou precisar repassar",
                    "eu transfiro",
                    "eu registro",
                    "eu encaminho",
                    "eu repasso",
                ]
                if "compnay_id" in message or "user_number" in message:
                    return self.create_failure_output(input_, current_agent)
                if any(phrase in message.lower() for phrase in transfer_phrases) or message == "" or current_agent.name == "CNJ Format":
                    continue
                break

            try:
                result = self.execute_tool_call(tool_call, self.tools)
                logger.info(f"Execute tool call: {result}")
            except json.JSONDecodeError:
                logger.error(f"Error decoding arguments for tool call: {tool_call['arguments']}\nRetrying.")
                messages = messages[:-1]
                continue
            except Exception as e:
                logger.error(f"Error executing tool call: {e}. Returning failure.\nTool Call: {tool_call}")
                return self.create_failure_output(input_, current_agent)

            if isinstance(result, InvokeLawyerAction):
                return self.create_success_output(input_, current_agent, result)

            if result == "return_to_triage":
                if self.flag_return_to_triage == True:
                    logger.info("return to triage again in the same looping, calling lawyer.")
                    return self.create_failure_output(input_, current_agent)
                result = self.triage_agent
                messages.append({"role": "user", "content": "A última triagem estava errada, por favor, tente novamente."})
                logger.info("First return to triage.")
                self.flag_return_to_triage = True

            if "Esse usuário não tem casos associados a ele" in result:
                current_agent = self.show_cases_agent
                llm_runnable = self.create_llm_runnable(
                    [a for a in current_agent.tools if a.name == "escalte_to_lawyer"], feature_flags=input_.feature_flags
                )

            if isinstance(result, agents.SubAgent):  # if agent transfer, update current agent
                current_agent = result
                llm_runnable = self.create_llm_runnable(result.tools, feature_flags=input_.feature_flags)
                result = f"Transferred to {current_agent.name}. Adopt persona immediately."

            if isinstance(result, dict):  # if agent transfer, update current agent
                if "metadata" in result:
                    for k, v in result["metadata"].items():
                        short_memory.metadata.update({k: v})
                        del short_memory.created_at  # Atualizar a data
                        short_memory = ticket.ticket_schemas.TicketDB.model_validate(short_memory.model_dump())
                        logger.info(f"updating memory: {short_memory}")
                        ticket.insert_ticket(self.table, short_memory)
                        logger.info("Done.")

                current_agent = self.agent_map[result["name"]]

                if "placeholders" in result:
                    for k, v in result["placeholders"].items():
                        logger.info(f"Instruction {result['name']} before replace: {current_agent.instructions}")
                        current_agent.instructions = current_agent.instructions.replace(k, v)
                        logger.info(f"Instruction {result['name']} after replace: {current_agent.instructions}")

                llm_runnable = self.create_llm_runnable(current_agent.tools, feature_flags=input_.feature_flags)
                result = f"Transferred to {current_agent.name}. Adopt persona immediately."

            result_message = {
                "role": "function",
                "name": tool_call[0]["function"]["name"],
                "content": result if result is not None else "",
            }

            # Check if the result message is the same as the last message
            # If it is, increment the counter
            # The idea here is catch scenarios where the agent is stuck in a loop
            if result_message in messages[-3:]:
                if self._handle_repeated_message():
                    return self.create_failure_output(input_, current_agent)
            messages.append(result_message)

        return self.create_final_output(input_, current_agent, messages[-1], applicant_info)

    def _handle_repeated_message(self):
        """Handle repeated messages and return True if failure threshold is reached."""
        logger.warning("Result message is the same as the last message.")
        self.repeated_message_counter += 1
        if self.repeated_message_counter > 3:
            logger.error("Repeated message limit reached. Exiting.")
            return True
        return False

    def execute_tool_call(self, tool_call: List[Dict[str, Any]], _tools: List[Any]) -> Any:
        function_call = tool_call[0].get("function")
        name = function_call["name"]

        if name in tools.NO_ARGS_TOOLS:
            function_call["arguments"] = "{}"

        args = json.loads(function_call["arguments"])

        for _tool in _tools:
            if _tool.name == name:
                return _tool(tool_input=args)

    def _extract_applicant_info(
        self,
        input_,
        llm_runnable: Runnable[LanguageModelInput, BaseMessage],
        messages: List[BaseMessage],
    ) -> Optional[ApplicantInfo]:
        system_prompt = self.name_extractor_agent.instructions
        response = llm_runnable.invoke(
            input=[{"role": "system", "content": system_prompt}] + messages,
            extra_body=utils.prepare_extra_body(
                base_agent=self,
                current_agent_name=self.name_extractor_agent.name,
                header_args=input_.header_args,
            ),
            timeout=60,
        )
        content = response.content

        try:
            if isinstance(content, str) and content.startswith("```json") and content.endswith("```"):
                content = content.removeprefix("```json").removesuffix("```")
                content = content.strip()

            applicant_info = ApplicantInfo.model_validate_json(content)
            name = applicant_info.name
            logger.info(f"Applicant info: {applicant_info}")
            logger.info(f"Name: {name}")
            return applicant_info

        except (ValueError, AttributeError) as e:
            logger.error(f"Failed to parse applicant info: {e}")
            return None

    def create_failure_output(self, input_: ProcessSkillInput, current_agent: agents.SubAgent) -> ProcessSkillOutput:
        agent_output = AgentOutput(
            subagent_name=current_agent.name,
            action=InvokeLawyerAction(
                reason="FALHA",
                message="Encontrei um erro que me impede de seguir esta conversa, estou tranferindo você para outra pessoa. Nada que foi conversado será perdido.",
                summary_text="Houve um erro no nosso sistema, entre em contato com a lexter.",
                splitted_summary={},
            ),
        )
        return FailedProcessSkillOutput(
            execution_id=input_.execution_id,
            error=agent_output.model_dump_json(),
        )

    def create_success_output(self, input_: ProcessSkillInput, current_agent: agents.SubAgent, action: InvokeLawyerAction) -> ProcessSkillOutput:
        agent_output = AgentOutput(
            subagent_name=current_agent.name,
            action=action,
        )
        return SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )

    def create_final_output(
        self,
        input_: ProcessSkillInput,
        current_agent: agents.SubAgent,
        output_message: str,
        applicant_info: Optional[ApplicantInfo] = None,
    ) -> ProcessSkillOutput:
        if current_agent == agents.case_summary_lawyer:
            summary_text = output_message["content"]
            splitted_summary = {
                "title": summary_text.split("**1. Título do caso**")[1].split("**2. Identificação das Partes**")[0].strip(),
                "party_identification": summary_text.split("**2. Identificação das Partes**")[1].split("**3. Área Jurídica**")[0].strip(),
                "legal_area": summary_text.split("**3. Área Jurídica**")[1].split("**4. Fatos**")[0].strip(),
                "facts": summary_text.split("**4. Fatos**")[1].split("**5. Documentação e provas**")[0].strip(),
                "documentation_and_evidence": summary_text.split("**5. Documentação e provas**")[1].split("**6. Questões Jurídicas**")[0].strip(),
                "legal_questions": summary_text.split("**6. Questões Jurídicas**")[1].split("**7. Recomendações**")[0].strip(),
                "recommendations": summary_text.split("**7. Recomendações**")[1].split("**8. Conclusão**")[0].strip(),
                "conclusion": summary_text.split("**8. Conclusão**")[1].strip(),
            }
            client_message = (
                "Estou encaminhando nossa conversa para o setor jurídico. Outro especialista entrará em contato o mais breve possível.\n"
                + "Enquanto isso, por favor, me envie os documentos listados abaixo e quaisquer outros que julgar pertinente:"
                + "Nome Completo\n- Cópia do RG ou CNH\n- CPF\n- CNPJ (caso aplicável)\n- Comprovante de Endereço\n"
                # + splitted_summary["documentation_and_evidence"]
            )
            action = InvokeLawyerAction(
                reason="RESUMO",
                message=client_message,
                summary_text=summary_text,
                splitted_summary=splitted_summary,
            )
        elif current_agent == agents.ticket_summary_agent:
            content = output_message["content"]
            content = content.replace("```json", "").replace("```", "")
            content = json.loads(content)
            action = TicketSummaryAction.model_validate_json(
                json.dumps(
                    {
                        "summary_text": content["summary_text"],
                        "applicant_info": applicant_info.model_dump(exclude_none=True) if applicant_info else None,
                    }
                )
            )
        else:
            output_message["content"] = utils.clean_interview_message(output_message["content"])
            action = SendWhatsAppMessageAction(message=output_message["content"])

        agent_output = AgentOutput(
            subagent_name=current_agent.name,
            action=action,
        )

        return SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(exclude_none=True),
        )


def create_memory_data(input_):
    company_info = json.loads(utils.extract_company_info(input_))
    logger.info(f"Company_info: {company_info}")

    cases = copilot_client.get_cases_by_phone_number(company_info["USER_NUMBER"], company_info["COMPANY_ID"])["data"]
    perfil = copilot_client.get_applicant_by_phone_number(company_info["USER_NUMBER"], company_info["COMPANY_ID"])

    short_memory_metada_data = {"COMPANY_INFO": company_info.copy()}

    if cases:
        cases = {cases[k]["name"]: {"id": k, "status": cases[k]["status"]} for k in cases.keys()}
        short_memory_metada_data.update({"CASES_GENERAL_INFO": cases})
    else:
        short_memory_metada_data.update({"NO_CASES": "True"})
    logger.info(f"cases: {cases}")

    if perfil:
        personal_infos_exclude = [
            "id",
            "userId",
            "companyId",
            "whatsappName",
            "name",
            "active",
            "profilePictureUrl",
            "lastModifiedAt",
            "createdAt",
            "displayName",
        ]

        perfil = {k: perfil[k] for k in perfil if k not in personal_infos_exclude and perfil[k] is not None}
        short_memory_metada_data.update({"APPLICANT_PERFIL": perfil})

    return short_memory_metada_data


def get_short_memory_and_format(table, ticket_id):
    short_memory = ticket.get_last_ticket_version(table, ticket_id)
    metadata = short_memory.metadata

    company_info = metadata["COMPANY_INFO"]

    memory_str = "\nInformações do escritório:\n\n"

    for k, v in company_info.items():
        memory_str = memory_str + f"{k}: {v}\n"

    if "APPLICANT_PERFIL" in metadata:
        memory_str = memory_str + "\nInformações desse cliente:\n\n"

        for k, v in metadata["APPLICANT_PERFIL"].items():
            memory_str = memory_str + f"{k}: {v}\n"

    if "CASES_GENERAL_INFO" in metadata:
        memory_str = memory_str + "\nCasos que esse cliente tem com o escritório:\n\n"

        for k, v in metadata["CASES_GENERAL_INFO"].items():
            memory_str = memory_str + f"Nome do caso: {k} | case_id: {v['id']} | status: {v['status']}\n"

    if "NO_CASES" in metadata:
        memory_str = memory_str + "\nEsse usuário não tem casos associados a ele. "

    if "CASE_DETAIL" in metadata:
        memory_str = memory_str + metadata["CASE_DETAIL"]

    return short_memory, memory_str


if __name__ == "__main__":
    from tests import samples as smp

    run_event = False
    run_chat = True

    if run_event:
        agent = Agent()

        # Get input_ from event.json
        event = {
            "skill_id": "whatsapp_chat",
            "payload": {
                "chat_history": '["{\\"from\\":\\"client\\",\\"isForwarded\\":false,\\"body\\":\\"Oi\\",\\"type\\":\\"text\\",\\"timestamp\\":1737485837531}","{\\"from\\":\\"assistant\\",\\"isForwarded\\":false,\\"body\\":\\"Olá! Meu nome é Lia e eu trabalho no escritório Romero Advogados. Como posso ajudar você hoje?\\",\\"type\\":\\"text\\",\\"timestamp\\":1737485845669}","{\\"from\\":\\"client\\",\\"isForwarded\\":false,\\"body\\":\\"Vocês trabalham com recisão indireta hospitalar ?\\",\\"type\\":\\"text\\",\\"timestamp\\":1737485896706}","{\\"from\\":\\"client\\",\\"isForwarded\\":false,\\"body\\":\\"Estou com um processo judicial com uma advogada, porém teve situações que ela não me prestou suporte\\",\\"type\\":\\"text\\",\\"timestamp\\":1737485897207}","{\\"from\\":\\"client\\",\\"isForwarded\\":false,\\"body\\":\\"Estou com um processo em andamento a cerca de quase 9 meses, sem receber e ainda não tive retorno de audiência\\",\\"type\\":\\"text\\",\\"timestamp\\":1737485897334}","{\\"from\\":\\"assistant\\",\\"isForwarded\\":false,\\"body\\":\\"Entendo a sua preocupação. Pode me informar seu nome, por favor, para que eu possa te ajudar melhor?\\",\\"type\\":\\"text\\",\\"timestamp\\":1737485960763}","{\\"from\\":\\"client\\",\\"isForwarded\\":false,\\"body\\":\\"Maiara\\",\\"type\\":\\"text\\",\\"timestamp\\":1737486017096}"]',
                "subagent_name": "Front Desk",
            },
            "callbackUrl": "https://bsp-connection-server.lexter.ai/api/callback/skill?skillId=whatsapp_chat&endClientNumber=555183224722&companyId=65f8a3b6a3cf977790b74aba&requestId=7fe726b6-992c-4f6a-be45-c66dcd16acaa&ticketId=01JJ53KS95D3JX5PWG4XDTBERW",
            "execution_id": "7fe726b6-992c-4f6a-be45-c66dcd16acaa",
            "input_type": "ProcessSkillInput",
            "header_args": {
                "company_id": "65f8a3b6a3cf977790b74aba",
                "session_id": "555183224722",
                "request_id": "7fe726b6-992c-4f6a-be45-c66dcd16acaa",
                "ticket_id": "999999_test",
                "tracestate": "dd=t.tid:678feefd00000000;t.dm:-1;s:1;p:5ba88e5de4b591cb",
                "x-datadog-tags": "_dd.p.tid=678feefd00000000,_dd.p.dm=-1",
                "x-assistant-name": "",
                "x-company-name": "Romero Advogados",
                "x-datadog-parent-id": "6604685387459039691",
                "x-datadog-sampling-priority": "1",
                "x-datadog-trace-id": "6604685387459039691",
                "traceparent": "00-678feefd000000005ba88e5de4b591cb-5ba88e5de4b591cb-01",
            },
            "feature_flags": [
                "WhatsappV5Enabled",
            ],
            "output_check_files": {
                "files_content_location": "s3://backoffice-ml-worker-production/random/4f778c69eb7f44be920c6fdb71da6b91/data.json",
                "status": "PROCESSED",
            },
        }
        input_ = ProcessSkillInput(
            skill_id="whatsapp_chat",
            payload=event["payload"],
            header_args=event["header_args"],
        )

        output = agent.skill_predict(input_)
        print(output.payload)

    if run_chat:
        header_args = smp.HEADER_ARGS
        header_args.company_id = "6716d7fd0af2dae4d1e60511"
        header_args.session_id = "5521979151009"
        header_args.ticket_id = "999999999_test"

        output = ProcessSkillInput(
            skill_id="whatsapp_chat",
            payload={"subagent_name": "Front Desk", "chat_history": []},
            header_args=header_args,
        )

        chat_history = []

        while True:
            agent = Agent()

            new_message = input("Cliente: ")
            chat_history.append(json.dumps({"from": "client", "body": new_message, "type": "text", "isForwarded": False}))
            agent_input = AgentInput(
                subagent_name=output.payload["subagent_name"] if not None else "Front Desk",
                chat_history=chat_history,
            )
            input_ = ProcessSkillInput(
                skill_id="whatsapp_chat",
                payload=agent_input.model_dump(),
                header_args=header_args,
            )

            output = agent.skill_predict(input_)

            if isinstance(output.payload["action"], CaseSummaryAction):
                print("=== Resumo do Caso ===")
                print(output.payload["action"]["summary_text"])
                chat_history.append(output.payload["action"]["summary_text"])
                print("=======================")
            elif isinstance(output.payload["action"], InvokeLawyerAction):
                print("=== Resumo do Caso ===")
                print(output.payload["action"]["summary_text"])
                print(output.payload["action"]["message"])
                print("=======================")
                break
            else:
                chat_history.append(
                    json.dumps({"from": "assistent", "body": output.payload["action"]["message"], "type": "text", "isForwarded": False})
                )
                print("Assistente Digital: ", output.payload["action"]["message"])

            print(output.payload["subagent_name"])

        table = get_table()
        ticket.delete_ticket(table, "999999999_test")

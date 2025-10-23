import json
from datetime import datetime, timedelta

from langchain_core.tools import tool

from lexter_copilot.agents.communication.schemas import InvokeLawyerAction
from lexter_copilot.agents.communication.whatsapp import crud
from lexter_copilot.agents.communication.whatsapp.utils import del_memory, format_case, get_cases
from lexter_copilot.agents.communication.whatsapp.v5 import agents
from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import bsp_server_client, copilot_client


@tool
def transfer_to_triage_agent():
    """Use isso para fazer transferir para o agente de triagem"""
    logger.info("Transfering to TA")
    return {"name": "Triage Agent"}


@tool
def transfer_to_other_triage():
    """Use isso para transferir para o agente Other Triage."""
    logger.info("Transfering to Other Triage")
    return {"name": "Other Triage"}


@tool
def transfer_to_update_case_summary():
    """Use isso para transferir para o agente Update Case Summary."""
    logger.info("Transfering to Update Case Summary")
    return {"name": "Update Case Summary"}


@tool
def transfer_to_legal_triage():
    """Use isso para transferir para o agente Legal Triage."""
    logger.info("Transfering to Legal Triage")
    return {"name": "Legal Triage"}


@tool
def transfer_to_show_cases_agent(user_number: str, company_id: str):
    """Use isso para transferir para o agente Show Cases."""
    logger.info("Transfering to show Cases")

    cases = json.loads(get_cases(user_number, company_id))

    if cases:
        cases = [{"name": cases[k]["name"], "case_id": cases[k]["id"]} for k in cases.keys()]
    else:
        cases = "Esse usuário não tem casos associados a ele, use imediatamente a tool escalate_to_lawyer. "
    logger.info(f"cases: {cases}")

    crud.insert_metadata(company_id, user_number, "show_cases", str(cases))

    return {"name": "Show Cases"}


@tool
def get_show_cases_data(user_number: str, company_id: str):
    """Use isso para obter os casos."""
    try:
        metadata = crud.get_metadata(company_id, user_number, "show_cases")
        logger.info(f"get show cases data: {metadata}")
        return metadata
    except Exception as e:
        logger.error(f"Error getting case data: {e}")
        return f"A tool get_case_data com os argumentos {company_id}, {user_number} retornou o seguinte erro: {e}"


@tool
def transfer_to_case_question_answer(company_id: str, user_number: str, case_id: str):
    """Use isso para transferir para o agente Case Question Answer e responder as dúvidas do cliente sobre o caso ou processo."""
    try:
        logger.info("Getting case data")
        case_data = copilot_client.get_case_detail(case_id, company_id)["data"]
        case_data = format_case(case_data)
        logger.info(f"Case data: {case_data}")

        return {"name": "Case Question Answer", "metadata": {"CASE_DETAIL": case_data}}

    except Exception as e:
        logger.error(f"Error getting case data: {e}")
        return f"A tool case_question_answer com os argumentos {company_id}, {case_id} retornou o seguinte erro: {e}"


@tool
def get_case_question_answer_data(user_number: str, company_id: str):
    """Use isso para obter o detalhe do caso."""
    try:
        metadata = crud.get_metadata(company_id, user_number, "case_question_answer")
        return metadata
    except Exception as e:
        logger.error(f"Error getting case data: {e}")
        return f"A tool case_question_answer com os argumentos {company_id}, {user_number} retornou o seguinte erro: {e}"


@tool
def escalate_to_lawyer(summary: str):
    """Chame isso apenas se for explicitamente solicitado."""
    logger.info("Escalating to lawyer...")
    logger.info("\n=== Escalation Report ===")
    logger.info(f"Summary: {summary}")
    logger.info("=========================\n")
    return InvokeLawyerAction(
        reason="CLIENTE_PEDIU",
        message="Estou encaminhando nossa conversa para o setor jurídico. Alguém vai entrar em contato o mais breve possível.",
        summary_text=summary,
    )


@tool
def finish_chat_and_summary_to_lawyer(message: str, summary: str):
    """Utilize isso quando perceber que a o assunto encerrou.
    --Parametros:
        message: mensagem encerrando a conversa com o usuário, agradecendo pelo contato.
        summary: Resumo da conversa com o usuário para o advogado"""
    logger.info("Escalating to lawyer...")
    logger.info("\n=== Escalation Report ===")
    logger.info(f"Summary: {summary}")
    logger.info("=========================\n")
    logger.info(f"message: {message}")
    return InvokeLawyerAction(
        reason="CONVERSA_FINALIZADA",
        message=message,
        summary_text=summary,
        close_current_ticket=True,
    )


@tool
def transfer_to_question_asker():
    """Use isso para fazer perguntas ao cliente."""
    logger.info("Transfering to QA")
    return agents.question_asker_agent


@tool
def transfer_to_administrative_sector(summary: str):
    """Use isso para transferir para o setor administrativo."""
    logger.info("Transfering to Administrative Sector")
    return InvokeLawyerAction(
        reason="TRANSFER_ADMINISTRATIVE_SECTOR",
        message="Estou transferindo nossa conversa para o setor Administrativo. Alguém vai entrar em contato o mais breve possível.",
        summary_text=summary,
    )


@tool
def transfer_to_financial_sector(summary: str):
    """Use isso para transferir para o setor financeiro."""
    logger.info("Transfering to Financial Sector")
    return InvokeLawyerAction(
        reason="TRANSFER_FINANCIAL_SECTOR",
        message="Estou transferindo nossa conversa para o setor Financeiro. Alguém vai entrar em contato o mais breve possível.",
        summary_text=summary,
    )


@tool
def transfer_to_case_summary_client():
    """Use isso para confirmar com o cliente o resumo dos fatos dele."""
    logger.info("Transfering to Case Summary Client")
    return agents.case_summary_client


@tool
def transfer_to_case_summary_lawyer():
    """Use isso quando todas as informações estiverem completas para gerar um resumo para o advogado."""
    logger.info("Transfering to Case Summary Lawyer")
    return agents.case_summary_lawyer


@tool
def update_case_summary(summary_text: str, case_id: str, company_id: str, ticket_id: str, applicant_phone_number: str):
    """Use isso para atualizar o resumo do caso."""
    logger.info("Updating case summary")

    party_identification = summary_text.split("**1. Identificação das Partes**")[1].split("**2. Área Jurídica**")[0].strip()
    legal_area = summary_text.split("**2. Área Jurídica**")[1].split("**3. Fatos**")[0].strip()
    facts = summary_text.split("**3. Fatos**")[1].split("**4. Documentação e provas**")[0].strip()
    documentation_and_evidence = summary_text.split("**4. Documentação e provas**")[1].split("**5. Questões Jurídicas**")[0].strip()
    legal_questions = summary_text.split("**5. Questões Jurídicas**")[1].split("**6. Recomendações**")[0].strip()
    recommendations = summary_text.split("**6. Recomendações**")[1].split("**7. Conclusão**")[0].strip()
    conclusion = summary_text.split("**7. Conclusão**")[1].strip()

    try:
        response = bsp_server_client.update_case_summary(
            case_id=case_id,
            company_id=company_id,
            applicant_phone_number=applicant_phone_number,
            ticket_id=ticket_id,
            party_identification=party_identification,
            legal_area=legal_area,
            facts=facts,
            documentation_and_evidence=documentation_and_evidence,
            legal_questions=legal_questions,
            recommendations=recommendations,
            conclusion=conclusion,
        )
        logger.info(response)
        return "Resumo do caso atualizado com sucesso."
    except Exception as e:
        logger.error(f"Error updating case summary: {e}")
        return "Não foi possível atualizar o resumo do caso."


@tool
def return_tool(company_id: str, user_number: str):
    """Use isso para retornar para o agente de triagem."""
    del_memory(company_id=company_id, user_number=user_number)
    return "return_to_triage"


@tool
def date_time_tool():
    """Use isso para obter a data e hora atual no Brasil."""
    logger.info("Getting date and time in Brazil timezone")
    # Brazil is UTC-3
    brazil_time = datetime.now() - timedelta(hours=3)
    return brazil_time.strftime("%Y/%m/%d %H:%M:%S")


NO_ARGS_TOOLS = [
    "transfer_to_question_asker",
    "transfer_to_case_summary_client",
    "transfer_to_case_summary_lawyer",
    "transfer_to_triage_agent",
    "tranfers_to_legal_triage",
    "transfer_to_update_case_summary",
    # "date_time_tool",
]

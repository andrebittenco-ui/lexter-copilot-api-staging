import json
import re
from datetime import datetime
from typing import Any, Dict, Optional

import pandas as pd

from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.agents.communication.whatsapp import crud
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.clients import copilot_client
from lexter_copilot.schemas import LiteLLMMetadata
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.skills import ProcessSkillInput


def format_chat_history(chat_history) -> list:
    chat_history_text = []

    for line in chat_history:
        line = json.loads(line)

        types = line["type"]

        if types == "ptt":
            line_text = {
                "role": "user" if line["from"] == "client" else "assistant",
                "content": line["body"] + "-Transcrição de áudio- " + line["transcription"],
            }

        elif types == "image":
            body = line["body"]
            media = line["media"]

            if body == media:
                body = ""

            line_text = {"role": "user" if line["from"] == "client" else "assistant", "content": body + "-Imagem-  " + media}

        elif types == "document":  # Deixei separado pq no futuro provavelmente vms ter tratamento diferentes entre imagems e documentos
            body = line["body"]
            media = line["media"]

            if body == media:
                body = ""

            line_text = {"role": "user" if line["from"] == "client" else "assistant", "content": body + "-Documento- " + media}

        else:
            line_text = {"role": "user" if line["from"] == "client" else "assistant", "content": line["body"]}

        if line.get("isForwarded"):
            line_text["content"] += "\nA mensagem anterior foi encaminhada pelo cliente."

        chat_history_text.append(line_text)

    return chat_history_text


def format_chat_to_summary(chat_history) -> list:
    chat_history_text = []

    for line in chat_history:
        line = json.loads(line)
        types = line["type"]

        if types == "ptt":
            body = line["body"] + "-Transcrição de áudio- " + line["transcription"]
        elif types == "image":
            body = line["body"]
            media = line["media"]
            if body == media:
                body = ""
            body = body + "-Imagem-  " + media
        elif types == "document":
            body = line["body"]
            media = line["media"]
            if body == media:
                body = ""
            body = body + "-Documento- " + media
        else:
            body = line["body"]

        if line.get("isForwarded"):
            body += "\nA mensagem anterior foi encaminhada pelo cliente."

        if line["from"] == "client":
            chat_history_text.append({"client": body})
        else:
            chat_history_text.append({"assistant": body})

    return [json.dumps({"role": "user", "content": chat_history_text})]


def prepare_extra_body(base_agent: BaseAgent, current_agent_name: str, header_args: Optional[HeaderArgs] = None) -> Dict[str, Any]:
    """This function will prepare the metadata for the agent to store in the observability system."""

    agent_name_version = base_agent.__name__ + "-" + base_agent.__version__
    metadata_dict = {"tags": cfg.langfuse.tags.copy()}
    metadata_dict["tags"] += [agent_name_version, f"agent:{base_agent.__name__}", f"version:{base_agent.__version__}"]
    metadata_dict["trace_name"] = agent_name_version

    if header_args:
        if header_args.request_id:
            metadata_dict["generation_name"] = f"{datetime.now().strftime('%H-%M-%S')} - {current_agent_name} - {header_args.request_id}"
            metadata_dict["generation_id"] = f"{header_args.request_id}-{datetime.now().strftime('%Y-%m-%d-%H-%M-%S.%f')}"

        if header_args.session_id:
            metadata_dict["session_id"] = f"{header_args.session_id}-{header_args.company_id}"

            if header_args.user_id:
                metadata_dict["trace_id"] = f"{header_args.session_id}-{header_args.user_id}-{datetime.now().strftime('%Y-%m-%d')}"

        metadata_dict["trace_user_id"] = header_args.user_id if header_args.user_id else "user_id_not_found"

        # Initialize trace_metadata dict
        metadata_dict["trace_metadata"] = {"subagent_name": current_agent_name}

        if header_args.company_id:
            metadata_dict["trace_metadata"]["company_id"] = header_args.company_id

        if header_args.ticket_id:
            metadata_dict["trace_metadata"]["ticket_id"] = header_args.ticket_id

    metadata = LiteLLMMetadata(**metadata_dict)
    return {"metadata": metadata.model_dump(exclude_none=True)}


def extract_company_info(input_: ProcessSkillInput) -> Dict[str, Any]:
    header_args = input_.header_args
    assistant_name = header_args.get("x-assistant-name") or "Lia"
    company_name = header_args.get("x-company-name") or "Escritório"
    company_id = header_args.get("company_id") or "5fd13c33e96a640f022410e6"
    user_number = header_args.get("session_id") or "5511984476477"

    company_info = {
        "ASSISTANT_NAME": assistant_name,
        "COMPANY_NAME": company_name,
        "COMPANY_ID": company_id,
        "USER_NUMBER": user_number,
    }
    return json.dumps(company_info)


def clean_interview_message(message: str) -> str:
    return re.sub(r"(?:###|\*\*\*) Grupo \d+:", "", message)


def format_case(case_data: str):
    text = "\nInformações sobre o caso: \n\n"

    name = case_data["name"]
    partyIdentification = case_data["partyIdentification"]
    facts = case_data["facts"]
    legalQuestions = case_data["legalQuestions"]
    documentationAndEvidence = case_data["documentationAndEvidence"]
    applicantName = case_data["applicantName"]

    text = text + f"Nome do caso: {name}\n\n"

    if partyIdentification:
        text = text + f"Partes envolvidas: {partyIdentification}\n\n"
    if facts:
        text = text + f"Fatos: {facts}\n\n"
    if legalQuestions:
        text = text + f"Questões Legais: {legalQuestions}\n\n"
    if documentationAndEvidence:
        text = text + f"Provas e docoumentos: {documentationAndEvidence}\n\n"
    if applicantName:
        text = text + f"Nome do contato: {applicantName}\n"

    process_data = case_data.get("legalProceedings")

    if process_data:
        text = text + "Informações sobre o processo: \n\n"

        for process in process_data:  # É uma lista pq um processo pode estar rolando em mais de um instância.
            if process.get("instance"):
                text += f"As seguintes informações são referentes ao trâmite na seguinte instância: {process['instance']}\n"
            if process.get("tribunalAcronym"):
                text += f"E do seguinte tribunal: {process['tribunalAcronym']}\n"
            if process.get("cnj"):
                text += f"Número do Processo: {process['cnj']}\n"
            if process.get("area"):
                text += f"Área do direito: {process['area']}\n"
            if process.get("status"):
                text += f"Etapa do processo: {process['area']}\n\n"

            history = process.get("history", [])

            if history:
                history = pd.DataFrame(history)[["date", "content"]].sort_values(by="date", ascending=False)
                history = history.head(10)

                text += "As movimentações mais recentes foram as seguintes: \n\n"

                for _, row in history.iterrows():
                    date = row["date"]
                    content = row["content"]
                    text += f"Motivo da movimentação que foi realizada em {date}: ```{content}```\n\n"

            text += "\n\n"

    text += f"A data de hoje é {str(datetime.now().date())}"

    return text


def get_cases(user_number: str, company_id: str):
    """Use isso para obter os dados do caso."""
    logger.info("Getting case data")
    try:
        cases = copilot_client.get_cases_by_phone_number(user_number, company_id)
        cases_data = cases.get("data", {})

        if not cases_data:
            logger.info("No cases found for this client")
            return str({})

        cases_dict = {}
        for case_id, case in cases_data.items():
            case_data = {"name": case.get("name", ""), "id": case.get("id", "")}

            if cnj := case.get("cnj"):
                case_data["cnj"] = cnj

            logger.info(f"Found case - Name: {case_data['name']}, " f"ID: {case_data['id']}" + (f", CNJ: {cnj}" if cnj else ""))
            cases_dict[case_id] = case_data

        logger.info(f"Total cases found: {len(cases_dict)}")
        return json.dumps(cases_dict)

    except Exception as e:
        logger.error(f"Error getting cases: {str(e)}")
        return "Erro ao buscar casos do cliente."


def del_memory(company_id: str, user_number: str):
    crud.delete_metadata(company_id, user_number, "show_cases")
    crud.delete_metadata(company_id, user_number, "case_question_answer")


if __name__ == "__main__":
    from pprint import pprint

    print(clean_interview_message("### Grupo 1: Olá, tudo bem? *** Grupo 2: Olá, tudo bem? ## Grupo 3: Olá, tudo bem?"))

    phone_number = "5511984476477"
    company_id = "5fd13c33e96a640f022410e6"
    pprint(copilot_client.get_cases_by_phone_number(phone_number, company_id))

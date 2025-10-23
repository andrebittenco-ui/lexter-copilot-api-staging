import json
import random
import shutil
import time
import uuid
from pathlib import Path
from typing import Dict, Optional, Set, Tuple

import boto3

from lexter_copilot import enums, schemas
from lexter_copilot.agents_v2 import cases_crud
from lexter_copilot.agents_v2.logic.lines_to_html import convert_case_markdown_files
from lexter_copilot.agents_v2.utils import get_digits_prefix
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_table, get_table_from_stage
from lexter_copilot.core.settings import SRC_DIR
from lexter_copilot.crud import messages as m_crud
from lexter_copilot.experiments.utils import try_get_execution_data
from lexter_copilot.external_services.clients import documents_pipeline_client
from lexter_copilot.external_services.documents_pipeline.enums import DocumentStatus
from lexter_copilot.external_services.documents_pipeline.schemas import DocumentOut, PostDocumentBodyIn, UploadDocument
from lexter_copilot.schemas import cases as case_schemas
from lexter_copilot.schemas.base import HeaderArgs

table = get_table()

step_function_client = boto3.client("stepfunctions")

MAX_TIME = 5 * 60  # 5 minutes
INTERVAL = 5

HEADER_ARGS = HeaderArgs.model_validate(
    {
        "x-user-id": "test-user_id",
        "x-company-id": "test-company_id",
        "x-session-id": "test-session_id",
        "x-request-id": f"test-request_id-{uuid.uuid4().hex}",
        "x-platform": "test-platform",
        "x-company-product": "test-product",
        "x-device": "test-device",
        "x-source": "test-source",
    }
)

CREATE_INITIAL_PETITION_TXT = """Ação de Indenização por danos morais e matérias decorrentes de acidente de trânsito resultante em óbito.

No dia 03 de dezembro de 2023, o Sr. ALEJANDRO JOSE BISCOCHEA RODRIGUES estava retornando para sua residência após realizar compras de mantimentos para sua família, trafegando em sua bicicleta pela BR 401, sentido Olaria, quando ao final da ponte dos Macuxis, foi vítima de um grave acidente de trânsito. Devido à forte pancada sofrida no acidente, ele foi socorrido e encaminhado ao hospital, onde infelizmente veio a óbito.
 A Polícia Rodoviária Federal (PRF) chegou ao local do acidente e constatou que a cena já havia sido desfeita e não havia testemunhas presentes. O laudo pericial da PRF também indicou que não foi realizado o teste do etilômetro no condutor do veículo envolvido no acidente, uma vez que ele já havia sido liberado pela Polícia Militar (PM), que chegou primeiro ao local. Importante destacar que o Sr. Alejandro estava trafegando no mesmo sentido do condutor do veículo, conforme demonstrado pelo croqui da cena do acidente.
 No momento do trágico evento, deixou esposa grávida e duas enteadas, que criava como se suas filhas fossem. Após o óbito, a filha que estava por nascer não teve a oportunidade de conhecer o pai ou ser registrada em seu nome. O Sr. Alejandro era oleiro e o único provedor da família, cuja ausência deixou um vazio insuportável e uma situação financeira extremamente precária para seus dependentes.
 Diante dessa situação devastadora, a família do Sr. Alejandro busca reparação pelos danos morais e materiais sofridos em decorrência deste trágico acidente de trânsito que resultou na morte do chefe da família e único provedor financeiro.

Pela grave lesão do falecido, pelo prontuário médico que o sr. Alejandro sofreu TCE grave, pode se notar que o condutor estava em alta velocidade, sendo que próximo de uma ponte não se pode dirigir em alta velocidade, além do mais o condutor estava muito próximo ao acostamento, ocasionando ainda mais o perigo a ciclista e pedestres.

Destacar pontos de não foi feito etilômetro no condutor, legislação sobre velocidade próximo de pontes de grande acesso
Condutor estava muito próximo de acostamento"""


def log(msg: str, case_id: str = None, how: str = "info"):
    """Log with case ID prefix if available"""
    log_func = getattr(logger, how, logger.info)
    prefix = f"'{get_digits_prefix(case_id)}': " if case_id else ""
    log_func(f"{prefix}{msg}")


def try_get_message_mulitple_stages(request_id: str) -> schemas.Message:
    # Try current stage first, then try other stages
    default_stages = ["sandbox", "staging", "production"]
    stages = [cfg.STAGE] + [s for s in default_stages if s != cfg.STAGE]
    for stage in stages:
        try:
            msg = m_crud.get_message(get_table_from_stage(stage), request_id)
            if msg:
                return msg
            else:
                logger.warning(f"Message not found for request_id: {request_id} in stage: {stage}")
        except Exception as e:
            logger.warning(f"Error getting message for request_id: {request_id} in stage: {stage}: {e}")
            continue
    raise Exception(f"Message not found for request_id: {request_id}")


def try_get_session_mulitple_stages(session_id: str) -> schemas.Session:
    # Try current stage first, then try other stages
    default_stages = ["sandbox", "staging", "production"]
    stages = [cfg.STAGE] + [s for s in default_stages if s != cfg.STAGE]
    for stage in stages:
        try:
            session = m_crud.get_session(get_table_from_stage(stage), session_id)
            if session:
                return session
            else:
                logger.warning(f"Session not found for request_id: {session_id} in stage: {stage}")
        except Exception as e:
            logger.warning(f"Error getting session for request_id: {session_id} in stage: {stage}: {e}")
            continue


def get_inputs_from_request_id_in_db(
    request_id: Optional[str] = None,
) -> Tuple[schemas.PostChatMessageBody, schemas.CreateOnePieceAction]:
    """Get inputs from a request ID"""
    if request_id is None:
        test_request_ids = json.load(open(SRC_DIR / "agents_v2/test_request_ids.json"))
        request_ids = test_request_ids["agnostic_complaint"].get(cfg.STAGE, [])
        request_id = random.choice(request_ids) if request_ids else None
    log(f"Using request_id: {request_id}")

    msg = try_get_message_mulitple_stages(request_id)
    session = try_get_session_mulitple_stages(msg.session_id)

    action = msg.actions[0]
    case = case_schemas.Case(
        id=request_id,
        text=action.case_breakdown.text,
        client=action.client,
        area=action.area,
        legal_piece_micro_type=action.legal_piece_micro_type,
        legal_piece_macro_type=action.legal_piece_macro_type,
        case_breakdown=action.case_breakdown,
        documents=[],
        user_id=session.user_id,
    )
    action.case = case
    # Create input message
    header_args = HEADER_ARGS
    header_args.request_id = request_id
    input_ = schemas.PostChatMessageBody(
        header_args=header_args,
        content="",
        messages=[msg],
    )
    return input_, action


def get_inputs_from_request_id_in_step_function(
    request_id: str,
) -> Tuple[schemas.PostChatMessageBody, schemas.CreateOnePieceAction]:
    """Get inputs from a request ID in Step Function"""
    input_, _ = try_get_execution_data(request_id)
    action = input_.messages[-1].actions[0]
    return input_, action


def get_inputs_from_case_id(
    agent_full_name: str,
    case_id: str,
    overwrite: bool = False,
) -> Tuple[schemas.PostChatMessageBody, schemas.CreateOnePieceAction]:
    """Get inputs from a case ID"""
    case = cases_crud.load_case(agent_full_name, case_id, overwrite)
    if not case:
        raise FileNotFoundError(f"Case not found: {case_id}")

    # Try to create action from request ID first, fall back to creating from case data if that fails
    try:
        case_name = case_id.split("_")[-1]
        _, action = get_inputs_from_request_id_in_db(request_id=case_name)
    except Exception as e:
        logger.warning(f"Error getting inputs from request ID '{case_name}': {str(e)}")
        logger.warning("Trying to get inputs from case data instead.")
        action = schemas.CreateOnePieceAction(
            case_breakdown=case.case_breakdown,
            area=case.area,
            legal_piece_micro_type=case.legal_piece_micro_type,
            legal_piece_macro_type=case.legal_piece_macro_type,
            client=case.client,
        )
    action.case = case

    # Create input message
    header_args = HEADER_ARGS
    header_args.request_id = case_id
    input_ = schemas.PostChatMessageBody(
        header_args=header_args,
        content="",
        messages=[schemas.Message(text="", actions=[action])],
    )
    return input_, action


def get_agnostic_complaint_inputs_from_case_name(
    agent_full_name: str,
    case_name: str,
    case_area: str = "civel",
    case_legal_piece_micro_type: str = "inicial",
    case_legal_piece_macro_type: str = "peca_inaugural",
) -> Tuple[schemas.PostChatMessageBody, schemas.CreateOnePieceAction]:
    """Get inputs from a case directory"""
    cases_dir = SRC_DIR / "data/cases"
    case_dir = cases_dir / case_name
    if not case_dir.exists():
        raise FileNotFoundError(f"Case directory not found: {case_dir}")

    input_dir = case_dir / "complete_initial_petition_input"

    # Get input files
    client_documents_fpaths = sorted(input_dir.rglob("*.pdf"))
    input_fpath = sorted(case_dir.glob("*_initial_petition_input.json"))[-1]
    input_json = json.load(open(input_fpath))

    # Build case breakdown
    case_breakdown_str = "\n".join(f"{key}: {value}" for key, value in input_json.items())
    case_breakdown = schemas.UserInput(source=enums.SourceType.TEXT, text=case_breakdown_str)

    # Create list of CaseDocument objects
    documents = [case_schemas.CaseDocument(name=fpath.name, fpath=fpath, context="Upload feito pelo usuário") for fpath in client_documents_fpaths]

    # Add field with "original case segments" used for ground truth
    original_case_segments_fpaths = sorted(case_dir.glob("*_consolidated_segments.json"))
    if original_case_segments_fpaths:
        original_case_segments = json.load(open(original_case_segments_fpaths[-1]))
    else:
        original_case_segments = None

    # Create case object
    case = case_schemas.Case(
        client=input_json["Author Name"],
        area=case_area,
        legal_piece_micro_type=case_legal_piece_micro_type,
        legal_piece_macro_type=case_legal_piece_macro_type,
        case_breakdown=case_breakdown,
        documents=documents,
        original_case_segments=original_case_segments,
        user_id=HEADER_ARGS.user_id,
    )

    # Generate case ID using agent full name and case name
    case.id = f"{agent_full_name}_{case_name}"

    # Create action
    action = schemas.CreateOnePieceAction(
        case_breakdown=case_breakdown,
        area=case_area,
        legal_piece_micro_type=case_legal_piece_micro_type,
        client=input_json["Author Name"],
        legal_piece_macro_type=case_legal_piece_macro_type,
        case=case,
    )

    # Create input
    input_ = schemas.PostChatMessageBody(
        messages=[schemas.Message(actions=[action], text="")],
        content="",
        header_args=HEADER_ARGS,
    )
    input_.header_args.request_id = case.id

    return input_, action


def get_agnostic_reply_inputs_from_case_name(
    case_name: str,
) -> Tuple[schemas.PostChatMessageBody, schemas.CreateOnePieceAction]:
    """Get inputs from a case directory"""
    case_dir = SRC_DIR / "data/cases" / case_name
    if not case_dir.exists():
        raise FileNotFoundError(f"Case directory not found: {case_dir}")

    temp_dir = case_dir / f"{case_name}_temp"
    temp_dir.mkdir(exist_ok=True)

    input_fpath = case_dir / "input.json"
    input_json = json.load(open(input_fpath))

    # TODO: upload all documents and then wait for them to be processed
    fpath = case_dir / input_json["reference_piece"]
    temp_fpath = temp_dir / f"{case_name}_{fpath.name}"
    shutil.copy(fpath, temp_fpath)
    reference_piece = prepare_user_input_from_fpath(temp_fpath)

    temp_evidence_documents_dir = temp_dir / "evidence_documents"
    temp_evidence_documents_dir.mkdir(exist_ok=True)
    evidence_documents = []
    for fname in input_json["evidence_documents"]:
        fpath = case_dir / "evidence_documents" / fname
        temp_fpath = temp_evidence_documents_dir / f"{case_name}_{fpath.name}"
        shutil.copy(fpath, temp_fpath)
        evidence_documents.append(prepare_user_input_from_fpath(temp_fpath))

    action = schemas.CreateOnePieceAction(
        id="CREATE_ONE_PIECE",
        client_version="stable",
        client=input_json["client"],
        legal_piece_macro_type=input_json["legal_piece_macro_type"],
        area=input_json["area"],
        legal_piece_micro_type=input_json["legal_piece_micro_type"],
        case_breakdown=input_json["case_breakdown"],
        reference_piece=reference_piece,
        theses="",
        evidence_text="",
        requests="",
        preliminary_objections="",
        evidence_documents=evidence_documents,
        text="Criar Contestação",
    )

    # Remove temp files after processing
    shutil.rmtree(temp_dir)

    input_ = schemas.PostChatMessageBody(
        messages=[schemas.Message(actions=[action], text="")],
        content="",
        header_args=HEADER_ARGS,
    )
    input_.header_args.request_id = case_name

    return input_, action


def prepare_user_input_from_fpath(fpath: Path) -> schemas.FileUserInput:
    """
    Prepare a FileUserInput object from a file path.
    If a document with the same name is already in the documents pipeline, it is used instead.
    """
    doc = prepare_doc_from_fpath(fpath)
    user_input = schemas.FileUserInput(file=schemas.File(documentId=doc.document_id))
    return user_input


def prepare_doc_from_fpath(fpath: Path) -> DocumentOut:
    """
    Uploads and waits for a document to be processed in the documents pipeline.
    If a document with the same name is already in the documents pipeline, it is used instead.
    """
    doc_resp = documents_pipeline_client.get_documents_all(search=fpath.name)
    if len(doc_resp):
        logger.info(f"Document already in the pipeline: '{fpath.name}'")
        doc_dict = doc_resp[0]
    else:
        logger.info("Uploading document to the pipeline")
        body_in = UploadDocument(company_id="test_company_id", user_id="test_user_id")

        # Get document location
        location = documents_pipeline_client.get_document_location(fpath)

        # Create post document body
        post_doc_body = PostDocumentBodyIn(name=fpath.name, location=location, pr_provider="LLM_V1", **body_in.model_dump())

        # Post document
        post_doc_resp = documents_pipeline_client.post_document(post_doc_body)

        # Wait for document to be processed
        start = time.time()
        while True:
            time.sleep(INTERVAL)
            logger.info("Checking document_status")
            doc_dict = documents_pipeline_client.get_document(post_doc_resp["document_id"], return_json=True, raise_for_status=True)
            if doc_dict["status"] in [DocumentStatus.PARSED, DocumentStatus.UNREADABLE]:
                logger.info("Finished ")
                break
            if time.time() - start > MAX_TIME:
                logger.error("Timeout reached")
                raise TimeoutError("Timeout reached")

    doc = DocumentOut(**doc_dict)
    return doc


def get_inputs_dummy() -> Tuple[schemas.PostChatMessageBody, schemas.CreateOnePieceAction]:
    """Get sample test inputs"""
    client = "LISETH"
    case_breakdown = schemas.UserInput(source=enums.SourceType.TEXT, text=CREATE_INITIAL_PETITION_TXT)

    case = case_schemas.Case(
        client=client,
        area="civel",
        legal_piece_micro_type="inicial",
        legal_piece_macro_type="peca_inaugural",
        text=CREATE_INITIAL_PETITION_TXT,
        case_breakdown=case_breakdown,
        documents=[],
        user_id=HEADER_ARGS.user_id,
    )

    action = schemas.CreateOnePieceAction(
        case_breakdown=case_breakdown,
        area="civel",
        legal_piece_micro_type="inicial",
        client=client,
        legal_piece_macro_type="peca_inaugural",
        case=case,
    )

    last_msg = schemas.Message(actions=[action], text="")
    input_ = schemas.PostChatMessageBody(messages=[last_msg], content="", header_args=HEADER_ARGS)

    return input_, action


def get_inputs_from_chat_worker() -> Tuple[schemas.PostChatMessageBody, schemas.CreateOnePieceAction]:
    """Get inputs from chat_worker.json file"""
    # Load from chat_worker.json file
    fpath = Path("/workspaces/lexter-copilot-api/chat_worker_event.json")
    event = json.loads(fpath.read_text())["Payload"]

    # Parse input and action from event
    input_ = schemas.PostChatMessageBody.model_validate(event["Body"])

    # Update action with client version
    action_dict = event["Body"]["messages"][-1]["actions"][0]
    action_dict["client_version"] = "stable"
    action = input_.messages[-1].actions[0]

    return input_, action


def consolidate_all_case_files(agent_full_name: str):
    """Consolidate all case files from a directory."""
    cases_dir = SRC_DIR / "data/cases_db"
    agent_cases_dir = cases_dir / agent_full_name
    if not agent_cases_dir.exists():
        raise FileNotFoundError(f"Agent cases directory not found: {agent_cases_dir}")

    cases_dirs = [case_dir for case_dir in agent_cases_dir.iterdir() if case_dir.is_dir() and case_dir.name != "consolidated"]

    consolidated_output_dir = agent_cases_dir / "consolidated"
    if consolidated_output_dir.exists():
        shutil.rmtree(consolidated_output_dir)
    consolidated_output_dir.mkdir(exist_ok=True)

    for case_dir in cases_dirs:
        consolidate_case_files(case_dir, consolidated_output_dir)

    log(f"Consolidated all case files for agent '{agent_full_name}'")

    # Convert consolidated markdown files to HTML
    convert_case_markdown_files(consolidated_output_dir)
    log(f"Converted markdown files to HTML in '{consolidated_output_dir.relative_to(consolidated_output_dir.parent.parent)}'")


def consolidate_case_files(case_dir: Path, consolidated_output_dir: Path):
    """Consolidate case files from a specific case directory."""
    case_id = case_dir.name
    outputs_dir = case_dir / "outputs"

    if not outputs_dir.exists():
        log(f"Outputs directory not found for case {case_id}", case_id, "warning")
        return

    for file in outputs_dir.iterdir():
        if file.is_file():
            dest_dir = consolidated_output_dir / file.stem
            dest_dir.mkdir(exist_ok=True)
            shutil.copy(file, dest_dir / f"{case_id}_{file.suffix}")

    log(f"Consolidated files for case {case_id}", case_id)


def prepare_input_and_action(
    agent_full_name: str,
    case_name: str,
    input_how: str,
    overwrite: bool = False,
    area: str = "civel",
    case_legal_piece_micro_type: str = "peticao_inicial",
    case_legal_piece_macro_type: str = "peca_inaugural",
):
    """Prepare input and action based on selected input mode.

    Args:
        agent_full_name: Full name of the agent
        case_name: Name/ID of the case to process
        input_how: Method to load case inputs (request_id, case_id, cases_dir, sample, chat_worker)
        overwrite: Whether to overwrite existing case files when using case_id mode

    Returns:
        Tuple of (PostChatMessageBody, CreateOnePieceAction)
    """
    try:
        if input_how == "request_id_in_db":
            logger.info(f"Getting inputs from request ID '{case_name}'")
            return get_inputs_from_request_id_in_db(request_id=case_name)

        elif input_how == "request_id":
            logger.info(f"Getting inputs from request ID '{case_name}'")
            return get_inputs_from_request_id_in_step_function(case_name)

        elif input_how == "case_id":
            try:
                case_id = agent_full_name + "_" + case_name
                return get_inputs_from_case_id(agent_full_name, case_id, overwrite=overwrite)
            except Exception as e:
                logger.error(f"Error getting inputs from case ID '{case_name}': {str(e)}")
                logger.warning(f"Trying to get inputs from case name '{case_name}' instead.")
                try:
                    return get_agnostic_complaint_inputs_from_case_name(
                        agent_full_name,
                        case_name,
                        case_area=area,
                        case_legal_piece_micro_type=case_legal_piece_micro_type,
                        case_legal_piece_macro_type=case_legal_piece_macro_type,
                    )
                except Exception as e2:
                    logger.error(f"Error getting inputs from case name '{case_name}': {str(e2)}")
                    logger.warning(f"Trying to get inputs from request ID '{case_name}' instead.")
                    return get_inputs_from_request_id_in_db(case_name)

        elif input_how == "cases_dir":
            return get_agnostic_complaint_inputs_from_case_name(
                agent_full_name,
                case_name,
                case_area=area,
                case_legal_piece_micro_type=case_legal_piece_micro_type,
                case_legal_piece_macro_type=case_legal_piece_macro_type,
            )

        elif input_how == "sample":
            return get_inputs_dummy()

        elif input_how == "chat_worker":
            return get_inputs_from_chat_worker()

        raise ValueError(f"Invalid input_how: {input_how}")
    except Exception as e:
        print(f"Error in prepare_input_and_action for {case_name}: {str(e)}")
        raise


def show_tasks_dependencies(agent) -> Dict[str, Set[str]]:
    """Show tasks dependencies for a given agent.

    Returns:
        Dict[str, Set[str]]: Dictionary mapping task names to their dependencies
    """
    if not getattr(agent, "tasks_cfg", None):
        logger.warning(f"No tasks found for agent '{agent.__full_name__}'")
        return {}

    task_dependencies = {}

    for task_cfg_name, task_cfg in agent.tasks_cfg.items():
        logger.info(f"Task: '{task_cfg_name}'")
        if task_cfg.type != "direct_prompt":
            logger.info(f"Skipping task '{task_cfg_name}' because it's not a direct prompt")
            continue

        dep_references = set()
        for msg in task_cfg.complete_prompt:
            msg_dependencies = get_msg_dependencies(msg.content)
            dep_references.update(msg_dependencies)

        task_dependencies[task_cfg_name] = dep_references
        logger.info(f"Dependencies: {dep_references}")

    return task_dependencies


def get_msg_dependencies(msg_content: str) -> Set[str]:
    """Get dependencies from a message."""
    # Find all {{...}} patterns in the message content
    dependencies = set()
    content = msg_content
    start = 0
    while True:
        start = content.find("{{", start)
        if start == -1:
            break
        end = content.find("}}", start)
        if end == -1:
            break
        dependency = content[start + 2 : end]
        dependencies.add(dependency)
        start = end + 2

    return dependencies


if __name__ == "__main__":
    from lexter_copilot.agents_v2.pieces.agnostic_reply.v7 import Agent

    agent = Agent()
    tasks_dependencies = show_tasks_dependencies(agent)
    tasks_dependencies

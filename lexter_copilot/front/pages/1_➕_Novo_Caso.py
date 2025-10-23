import uuid
from pathlib import Path
from textwrap import dedent

import streamlit as st

from lexter_copilot import enums, schemas
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_table
from lexter_copilot.external_services.clients import documents_pipeline_client, lexter_copilot_client
from lexter_copilot.external_services.documents_pipeline.schemas import UploadDocument
from lexter_copilot.front import auth, buttons, page_config, sidebar, urls, utils
from lexter_copilot.one_piece_router import INITIAL_PLEADING, RESPONSE, REVIEW_MOTION
from lexter_copilot.schemas import CreateOnePieceAction, File, FileUserInput, TextUserInput
from lexter_copilot.schemas.base import HeaderArgs

# Hardcoded messages and texts
REQUIRED_FIELDS_CAPTION = "\* Campos obrigatórios"  # noqa: W605
UNDER_DEVELOPMENT_WARNING = "🚧 Desculpe! Esta funcionalidade ainda está em desenvolvimento para outros tipos de peça além de Resposta. Em breve você poderá criar outros tipos de peças processuais por aqui!"
AREA_PLACEHOLDER = "Exemplos: Direito Ambiental, Direito Administrativo..."
REFERENCE_DOC_HELP = dedent(
    """
    Este campo é essencial para a análise técnica do caso.

    Por gentileza, anexe a peça processual que demanda resposta
    (por exemplo: petição inicial para contestação ou contestação para réplica).

    A análise minuciosa deste documento é fundamental para elaborarmos uma resposta processual precisa e tecnicamente adequada.
    """
)
CLIENT_PLACEHOLDER = "Ex: João da Silva ou Empresa ABC Ltda."
CASE_BREAKDOWN_PLACEHOLDER = (
    "Descreva os fatos relevantes do caso de forma clara e cronológica.\n\n"
    "Ex: Em 10/01/2023, o autor ajuizou ação de cobrança alegando inadimplemento contratual...\n"
    "Em 15/01/2023, foi realizada tentativa de acordo extrajudicial..."
)
THESES_PLACEHOLDER = (
    "Liste as principais teses jurídicas para defesa.\n\n"
    "Ex: 1. Ausência de responsabilidade civil por inexistência de nexo causal\n"
    "2. Inaplicabilidade do CDC ao caso concreto\n"
    "3. Inexistência de danos morais indenizáveis"
)
EVIDENCE_PLACEHOLDER = (
    "Descreva as principais provas disponíveis.\n\n"
    "Ex: 1. Contrato social atualizado\n"
    "2. Comprovantes de pagamento das parcelas 1 a 5\n"
    "3. Notificação extrajudicial enviada em 20/12/2022"
)
REQUESTS_PLACEHOLDER = (
    "Liste os pedidos principais e subsidiários.\n\n"
    "Ex: 1. Extinção do processo sem resolução de mérito\n"
    "2. Improcedência total dos pedidos\n"
    "3. Condenação em litigância de má-fé"
)
PRELIMINARY_OBJECTIONS_PLACEHOLDER = (
    "Indique as preliminares a serem arguidas.\n\n"
    "Ex: 1. Ilegitimidade passiva\n"
    "2. Incompetência territorial\n"
    "3. Ausência de interesse processual"
)
TIMELINESS_PLACEHOLDER = (
    "Informe dados sobre prazos e tempestividade.\n\n"
    "Ex: Citação juntada em 01/02/2023. Prazo de 15 dias úteis.\n"
    "Término do prazo em 22/02/2023."
)
EVIDENCE_FILES_HELP = dedent(
    """
    Faça upload dos documentos que serão utilizados como evidências na peça, como:

    - Documentos de identificação e qualificação (RG, CPF, Contrato Social etc)
    - Documentos que comprovam os fatos narrados
    - Documentos que fundamentam argumentos jurídicos

    Cada documento será analisado e utilizado adequadamente nas seções apropriadas da peça."""
)
EVIDENCE_FILES_INFO = (
    "Os documentos serão analisados e utilizados nas seções apropriadas da peça (endereçamento, fatos ou mérito), conforme sua relevância."
)
CREATING_CASE_INFO = "Iniciando criação do caso..."
PREPARING_DATA_MSG = "Preparando dados do caso..."
UPLOADING_REFERENCE_DOC_MSG = "Fazendo upload do documento de referência..."
UPLOADING_COMPLEMENTARY_DOCS_MSG = "Fazendo upload dos documentos complementares..."
PROCESSING_DOC_MSG = "Processando documento {} de {}..."
SENDING_DATA_MSG = "Enviando dados para processamento..."
CASE_CREATED_SUCCESS = "Caso criado com sucesso!"
REQUEST_ID_INFO = "Request ID: {}"
SESSION_ID_INFO = "Session ID: {}"

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
ss = st.session_state
table = get_table()

# Initialize session state variables with default values
area_options = ["Cível", "Trabalhista", "Previdenciário", "Tributário", "Criminal", "Administrativo", "Outros"]

# Mapeamento de tipos de peça para exibição mais clara
macro_type_display = {INITIAL_PLEADING: "⚖️ Peça Inaugural", RESPONSE: "🛡️ Resposta", REVIEW_MOTION: "📋 Recurso"}

# Descrições detalhadas para cada tipo de peça
macro_type_descriptions = {
    INITIAL_PLEADING: dedent(
        """
        - Peça inaugural do processo judicial
        - Exemplos: Petição Inicial, Denúncia Criminal, Reclamação Trabalhista
        - Utilize para iniciar uma nova ação judicial"""
    ),
    RESPONSE: dedent(
        """
        - Peça de defesa em resposta aos argumentos da parte contrária
        - Exemplos: Contestação, Réplica, Impugnação
        - Utilize para exercer o contraditório processual"""
    ),
    REVIEW_MOTION: dedent(
        """
        - Peça recursal para reforma de decisões judiciais
        - Exemplos: Apelação, Agravo de Instrumento, Embargos
        - Utilize para recorrer de decisões desfavoráveis"""
    ),
}

macro_type_options = [INITIAL_PLEADING, RESPONSE, REVIEW_MOTION]

if "area" not in ss:
    ss.area = "Cível"
if "legal_piece_macro_type" not in ss:
    ss.legal_piece_macro_type = "Resposta"
if "client" not in ss:
    ss.client = ""
if "case_breakdown" not in ss:
    ss.case_breakdown = ""
if "theses" not in ss:
    ss.theses = ""
if "evidence_text" not in ss:
    ss.evidence_text = ""
if "requests" not in ss:
    ss.requests = ""
if "preliminary_objections" not in ss:
    ss.preliminary_objections = ""
if "timeliness_text" not in ss:
    ss.timeliness_text = ""
if "uploaded_reference_document" not in ss:
    ss.uploaded_reference_document = None
if "evidence_files" not in ss:
    ss.evidence_files = None


def main(user: dict):
    utils.title_ui(file)
    create_ui(user)


def create_ui(user: dict, key: str = "create_case"):
    st.caption(REQUIRED_FIELDS_CAPTION)

    st.subheader("1. Informações Básicas")
    # Seleção do tipo de peça com nome mais amigável e descrição detalhada
    ss.legal_piece_macro_type = st.selectbox(
        "Tipo de Peça*",
        options=macro_type_options,
        format_func=lambda x: macro_type_display[x],
        key="macro_type_select",
        index=macro_type_options.index(ss.legal_piece_macro_type) if ss.legal_piece_macro_type in macro_type_options else 1,
    )
    selected_type = ss.legal_piece_macro_type
    st.info(f"**{macro_type_display[selected_type]}**\n\n{macro_type_descriptions[selected_type]}")
    if ss.legal_piece_macro_type != RESPONSE:
        st.warning(UNDER_DEVELOPMENT_WARNING)
        st.stop()

    ss.area = st.selectbox(
        "Área Jurídica*",
        options=area_options,
        key="area_select",
        index=area_options.index(ss.area) if ss.area in area_options else 0,
    )
    if ss.area == "Outros":
        ss.area = st.text_input("Digite a área jurídica*", placeholder=AREA_PLACEHOLDER)

    st.markdown("---")
    st.subheader("2. Documento de Referência")
    # Upload do Documento de Referência
    if "uploaded_reference_document" not in ss:
        ss.uploaded_reference_document = None

    uploaded_file = st.file_uploader(
        "Anexar Peça a ser Respondida*",
        accept_multiple_files=False,
        help=REFERENCE_DOC_HELP,
        key="reference_document_uploader",
    )
    ss.uploaded_reference_document = uploaded_file

    st.markdown("---")
    st.subheader("3. Detalhes do Caso")
    # Detalhes do caso
    ss.client = st.text_input("Nome do Cliente*", value=ss.client, placeholder=CLIENT_PLACEHOLDER)

    ss.case_breakdown = st.text_area(
        "Exposição dos Fatos*",
        value=ss.case_breakdown,
        placeholder=CASE_BREAKDOWN_PLACEHOLDER,
    )

    # Campos opcionais
    with st.expander("Campos opcionais", expanded=False):
        ss.theses = st.text_area(
            "Teses Jurídicas",
            value=ss.theses,
            placeholder=THESES_PLACEHOLDER,
        )

        ss.evidence_text = st.text_area(
            "Provas",
            value=ss.evidence_text,
            placeholder=EVIDENCE_PLACEHOLDER,
        )

        ss.requests = st.text_area(
            "Pedidos",
            value=ss.requests,
            placeholder=REQUESTS_PLACEHOLDER,
        )

        ss.preliminary_objections = st.text_area(
            "Preliminares",
            value=ss.preliminary_objections,
            placeholder=PRELIMINARY_OBJECTIONS_PLACEHOLDER,
        )

        ss.timeliness_text = st.text_area(
            "Tempestividade",
            value=ss.timeliness_text,
            placeholder=TIMELINESS_PLACEHOLDER,
        )

    st.markdown("---")
    st.subheader("4. Documentos Complementares")

    uploaded_files = st.file_uploader(
        "Anexar Documentos Complementares",
        accept_multiple_files=True,
        key="evidence_files_uploader",
        help=EVIDENCE_FILES_HELP,
    )
    if uploaded_files is not None:
        ss.evidence_files = uploaded_files
        st.info(EVIDENCE_FILES_INFO)
    if st.button("Criar Caso"):
        st.info(CREATING_CASE_INFO)

        st.write(PREPARING_DATA_MSG)
        action = CreateOnePieceAction(
            client=ss.client,
            area=ss.area,
            legal_piece_macro_type=ss.legal_piece_macro_type,
            legal_piece_micro_type="",
            case_breakdown=TextUserInput(text=ss.case_breakdown),
            theses=ss.theses if ss.theses else None,
            evidence_text=ss.evidence_text if ss.evidence_text else None,
            requests=ss.requests if ss.requests else None,
            timeliness_text=ss.timeliness_text if ss.timeliness_text else None,
            preliminary_objections=ss.preliminary_objections if ss.preliminary_objections else None,
        )

        company_id = user.get("company_id_by_stage", {}).get(cfg.STAGE, "undefined")
        user_id = user.get("user_id_by_stage", {}).get(cfg.STAGE, "undefined")

        progress_bar = st.progress(0)
        progress_text = st.empty()

        # Create header args dict for document uploads
        header_args_dict = {"user_id": user_id, "company_id": company_id, "product": "COPILOT", "source": "streamlit"}

        # Upload reference document if provided
        if ss.uploaded_reference_document:
            progress_text.write(UPLOADING_REFERENCE_DOC_MSG)
            temp_path = Path(f"/tmp/{ss.uploaded_reference_document.name}")
            temp_path.write_bytes(ss.uploaded_reference_document.getvalue())

            body_in = UploadDocument(company_id=company_id, user_id=user_id)
            doc_dict = documents_pipeline_client.upload_document(temp_path, body_in, header_args_dict=header_args_dict)
            temp_path.unlink()

            file = File(documentId=doc_dict["document_id"], name=ss.uploaded_reference_document.name)
            action.reference_piece = FileUserInput(source=enums.SourceType.FILE, file=file)
            progress_bar.progress(40)

        # Upload evidence documents if provided
        if ss.evidence_files:
            progress_text.write(UPLOADING_COMPLEMENTARY_DOCS_MSG)
            action.evidence_documents = []
            total_files = len(ss.evidence_files)

            for i, ef in enumerate(ss.evidence_files, 1):
                progress_text.write(PROCESSING_DOC_MSG.format(i, total_files))
                temp_path = Path(f"/tmp/{ef.name}")
                temp_path.write_bytes(ef.getvalue())

                body_in = UploadDocument(company_id=company_id, user_id=user_id)
                doc_dict = documents_pipeline_client.upload_document(temp_path, body_in, header_args_dict=header_args_dict)
                temp_path.unlink()

                file = File(documentId=doc_dict["document_id"], name=ef.name)
                action.evidence_documents.append(FileUserInput(source=enums.SourceType.FILE, file=file))
                progress_bar.progress((40 + (40 * i / total_files)) / 100)

        # Post chat message
        progress_text.write(SENDING_DATA_MSG)
        files = []
        if ss.uploaded_reference_document:
            files.append(action.reference_piece.file)
        if ss.evidence_files:
            files.extend([ed.file for ed in action.evidence_documents])
        message = schemas.Message(
            session_id=str(uuid.uuid4()),
            text="Criando caso...",
            actions=[action],
            files=files,
            author="Current User",
        )
        messages = [message]
        header_args = HeaderArgs(
            user_id=user_id,
            company_id=company_id,
            session_id=message.session_id,
            request_id=message.id,
            product="COPILOT",
            source="streamlit",
        )
        body = schemas.PostChatMessageBody(messages=messages, content="", header_args=header_args)
        lexter_copilot_client.post_chat_message(body)
        progress_bar.progress(100)
        progress_text.empty()

        st.success(CASE_CREATED_SUCCESS)
        st.info(REQUEST_ID_INFO.format(header_args.request_id))
        st.info(SESSION_ID_INFO.format(header_args.session_id))
        buttons.button1(st, "Ir para Sessão", urls.session(header_args.session_id))


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)

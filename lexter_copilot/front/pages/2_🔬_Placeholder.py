import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

import boto3
import streamlit as st

from lexter_copilot.agents.communication.schemas import ApplicantInfo
from lexter_copilot.core.config import cfg
from lexter_copilot.enums import ApplicantFieldNames
from lexter_copilot.external_services.clients import copilot_client
from lexter_copilot.front import auth, page_config, sidebar
from lexter_copilot.logic.placeholder import DocumentPlaceholderManager

sfn_client = boto3.client("stepfunctions")
file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
qp = st.query_params

REQUIRED_FIELDS = [
    ApplicantFieldNames.NOME,
    ApplicantFieldNames.CPF,
    ApplicantFieldNames.ENDERECO,
    ApplicantFieldNames.PROFISSAO,
    ApplicantFieldNames.NACIONALIDADE,
    ApplicantFieldNames.GENERO,
    ApplicantFieldNames.ESTADO_CIVIL,
    ApplicantFieldNames.RG,
    ApplicantFieldNames.CEP,
    ApplicantFieldNames.BAIRRO,
    ApplicantFieldNames.CIDADE,
    ApplicantFieldNames.ESTADO,
]


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


def initialize_session_state():
    """Initialize session state variables if they don't exist."""
    if "placeholders" not in st.session_state:
        st.session_state["placeholders"] = []
    if "placeholder_values" not in st.session_state:
        st.session_state["placeholder_values"] = {}
    if "tmp_file_path" not in st.session_state:
        st.session_state["tmp_file_path"] = None
    if "placeholder_form_values" not in st.session_state:
        st.session_state.placeholder_form_values = {field: "" for field in REQUIRED_FIELDS}
        st.session_state.placeholder_form_values.update(
            {
                ApplicantFieldNames.NACIONALIDADE: "brasileiro",
                ApplicantFieldNames.GENERO: "Masculino",
            }
        )
    if "custom_fields" not in st.session_state:
        st.session_state.custom_fields = []

    process_query_parameters()


def process_query_parameters():
    """Process query parameters to pre-fill form fields."""
    phone_param = qp.get("phone", "")
    template_param = qp.get("template", "")

    if phone_param and "phone_param_processed" not in st.session_state:
        st.session_state["phone_input"] = phone_param
        st.session_state["phone_param_processed"] = True
        # Flag to trigger phone lookup on initial page load
        st.session_state["auto_lookup_phone"] = True

    if template_param and "template_param_processed" not in st.session_state:
        st.session_state["template_selection"] = template_param
        st.session_state["template_param_processed"] = True


def show_instructions():
    """Display instructions for using the placeholder system."""
    st.title("Placeholder")
    st.markdown(
        """
    ## Para utilizar o sistema de placeholders:
        * Altere um arquivo docx com os placeholders que deseja substituir;
            * [[[ e ]]] são usados  para demilitar os placeholders;
        * Faça o upload do arquivo.
        * Adicione um texto resumo que será utilizado para substituir os placeholders.
        * Clique em "Substituir placeholders".
    """
    )


def handle_file_selection_or_upload():
    """Handle file selection from S3 or file upload."""
    st.subheader("Selecione o modelo de documento")

    templates = get_templates_from_s3()
    template_names = ["Novo"] + [template["name"] for template in templates if "name" in template]

    default_index = 0
    if "template_selection" in st.session_state:
        template_param = st.session_state["template_selection"]
        if template_param in template_names:
            default_index = template_names.index(template_param)

    selected_template = st.selectbox(
        "Selecione um modelo ou escolha 'Novo' para fazer upload de um arquivo",
        template_names,
        index=default_index,
    )

    if selected_template == "Novo":
        uploaded_file = st.file_uploader("Fazer upload de um novo arquivo", type=["docx"])
        if uploaded_file:
            st.session_state.uploaded_file = uploaded_file

        if "uploaded_file" not in st.session_state:
            st.warning("Por favor, faça upload de um arquivo")
            return None

        with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp_file:
            tmp_file.write(st.session_state.uploaded_file.getvalue())
            st.session_state.tmp_file_path = tmp_file.name
    else:
        try:
            template_key = f"templates/{selected_template}"
            st.info(f"Baixando o modelo: {selected_template}")

            tmp_file_path = os.path.join(tempfile.gettempdir(), f"template_{os.urandom(8).hex()}.docx")

            s3_client = boto3.client("s3")
            s3_client.download_file(cfg.BUCKET_ML_WORKER, template_key, tmp_file_path)

            st.session_state.tmp_file_path = tmp_file_path
            st.success(f"Modelo '{selected_template}' carregado com sucesso!")
        except Exception as e:
            st.error(f"Erro ao baixar o modelo: {str(e)}")
            return None

    return DocumentPlaceholderManager(st.session_state.tmp_file_path)


def get_templates_from_s3():
    """Get a list of available templates from S3."""
    try:
        s3_client = boto3.client("s3")
        response = s3_client.list_objects_v2(Bucket=cfg.BUCKET_ML_WORKER, Prefix="templates/")

        templates = []
        if "Contents" in response:
            for item in response["Contents"]:
                key = item["Key"]
                if not key.endswith("/") and key != "templates/":
                    template_name = key.split("/")[-1]
                    templates.append({"key": key, "name": template_name})

        return templates
    except Exception as e:
        st.error(f"Erro ao buscar modelos: {str(e)}")
        return []


def handle_summary_input():
    """Handle summary text input for placeholders."""
    summary_text = st.text_area("Enter summary text for placeholders")
    if summary_text:
        st.session_state["placeholder_value"] = summary_text


def process_document(
    doc_manager: Optional[DocumentPlaceholderManager],
    placeholder_values: Optional[Dict[str, Any]] = None,
):
    """Process document by replacing placeholders and upload to S3."""
    if not doc_manager:
        doc_manager = DocumentPlaceholderManager(st.session_state.tmp_file_path)

    output_path = os.path.join(tempfile.gettempdir(), f"processed_{os.urandom(8).hex()}.docx")
    output_path = doc_manager.replace_placeholders(
        output_path,
        user_info=placeholder_values or st.session_state.placeholder_values,
    )

    return output_path


# TODO move to another module
def upload_to_s3(file_path: str):
    """Upload file to S3 and generate a presigned URL."""
    if not file_path:
        st.error("File path is empty")
        return None

    s3_client = boto3.client("s3")
    bucket_name = cfg.BUCKET_ML_WORKER
    s3_key = f"/placeholders/documents/{os.path.basename(file_path)}"
    s3_client.upload_file(file_path, bucket_name, s3_key)

    return s3_client.generate_presigned_url(
        "get_object",
        Params={"Bucket": bucket_name, "Key": s3_key},
        ExpiresIn=3600,
    )


def clean_up_files(output_path):
    """Clean up temporary files and reset session state."""
    if os.path.exists(st.session_state.tmp_file_path):
        os.unlink(st.session_state.tmp_file_path)
    if os.path.exists(output_path):
        os.unlink(output_path)

    st.session_state.placeholders = []
    st.session_state.placeholder_values = {}
    st.session_state.tmp_file_path = None


def handle_user_search():
    """Create a form to search for user by phone number"""
    st.subheader("Buscar informações do cliente")
    col1, col2 = st.columns([3, 1])

    with col1:
        # Use the phone from query parameter if available
        default_phone = st.session_state.get("phone_input", "")
        phone_number = st.text_input(
            "Número de telefone (com DDD)",
            key="phone_input",
            placeholder="55XXXXXXXXXX",
            value=default_phone,
        )

    with col2:
        fetch_user = st.button("Preencher Informações", key="fetch_user_button")

    auto_lookup = False
    if st.session_state.get("auto_lookup_phone", False) and phone_number:
        auto_lookup = True
        st.session_state["auto_lookup_phone"] = False

    return phone_number, fetch_user, auto_lookup


def fetch_and_apply_user_info(phone_number):
    """Fetch user info and update the session state"""
    try:
        # Get raw applicant info from API
        applicant_info_dict = copilot_client.get_applicant_by_phone_number(phone_number)
        if not applicant_info_dict:
            st.warning(f"Nenhum usuário encontrado com o número de telefone {phone_number}")
            return False

        # Parse into ApplicantInfo model
        try:
            applicant_info = ApplicantInfo(**applicant_info_dict)
        except Exception as e:
            st.warning(f"Erro ao processar dados do usuário: {e}")
            # Fall back to dictionary if model validation fails
            applicant_info = applicant_info_dict

        # Store in session state for later use
        st.session_state.raw_applicant_info = applicant_info

        # Get street and house number safely - using model attributes if available
        if hasattr(applicant_info, "street_name") and hasattr(applicant_info, "house_number"):
            street_name = applicant_info.street_name or ""
            house_number = applicant_info.house_number or ""
        else:
            # Fall back to dict access if we're using the raw dict
            street_name = applicant_info_dict.get("streetName", "") or ""
            house_number = applicant_info_dict.get("houseNumber", "") or ""

        # Map applicant info to form fields
        st.session_state.placeholder_form_values = {
            ApplicantFieldNames.NOME: getattr(applicant_info, "name", "") or "",
            ApplicantFieldNames.CPF: getattr(applicant_info, "cpf", "") or "",
            ApplicantFieldNames.ENDERECO: f"{street_name} {house_number}".strip(),
            ApplicantFieldNames.PROFISSAO: getattr(applicant_info, "occupation", "") or "",
            ApplicantFieldNames.NACIONALIDADE: "brasileiro",  # Default value
            ApplicantFieldNames.GENERO: "Masculino",  # Default value
            ApplicantFieldNames.EMAIL: getattr(applicant_info, "email", "") or "",
            ApplicantFieldNames.CEP: getattr(applicant_info, "zip_code", "") or "",
            ApplicantFieldNames.BAIRRO: getattr(applicant_info, "neighborhood", "") or "",
            ApplicantFieldNames.CIDADE: getattr(applicant_info, "city", "") or "",
            ApplicantFieldNames.ESTADO: getattr(applicant_info, "state", "") or "",
            ApplicantFieldNames.COMPLEMENTO: getattr(applicant_info, "complement", "") or "",
            ApplicantFieldNames.ESTADO_CIVIL: getattr(applicant_info, "marital_status", "") or "",
            ApplicantFieldNames.RG: getattr(applicant_info, "rg", "") or "",
        }

        # Process custom fields
        process_custom_fields(applicant_info_dict)  # Use raw dict for custom fields

        st.success(f"Informações de {getattr(applicant_info, 'name', '')} carregadas com sucesso!")
        return True
    except Exception as e:
        st.error(f"Erro ao buscar informações do usuário: {str(e)}")
        return False


def process_custom_fields(applicant_info):
    """Process and add custom fields from applicant info"""
    standard_fields = [
        "name",
        "cpf",
        "streetName",
        "houseNumber",
        "occupation",
        "email",
        "zipCode",
        "city",
        "state",
        "id",
        "userId",
        "companyId",
        "phoneNumber",
        "profilePictureUrl",
        "createdAt",
        "lastModifiedAt",
        "neighborhood",
        "complement",
        "maritalStatus",
        "rg",
    ]

    for key, value in applicant_info.items():
        if key not in standard_fields and value and key not in REQUIRED_FIELDS and key not in st.session_state.custom_fields:
            st.session_state.custom_fields.append(key)
            st.session_state.placeholder_form_values[key] = value


def initialize_form_values():
    """Initialize form values if they don't exist"""
    if "placeholder_form_values" not in st.session_state:
        st.session_state.placeholder_form_values = {
            "Nome": "",
            "CPF": "",
            "Endereço": "",
            "Profissão": "",
            "Nacionalidade": "brasileiro",
            "Gênero": "Masculino",
            "Estado Civil": "",
            "RG": "",
            "CEP": "",
            "Bairro": "",
            "Cidade": "",
            "Estado": "",
            "Complemento": "",  # Not required but displayed
        }

    if "custom_fields" not in st.session_state:
        st.session_state.custom_fields = []


def render_required_fields():
    """Render the required fields section"""
    st.write("Campos obrigatórios:")

    # First row - Basic information
    col1, col2, _ = st.columns(3)
    with col1:
        st.session_state.placeholder_form_values[ApplicantFieldNames.NOME] = st.text_input(
            "Nome",
            value=st.session_state.placeholder_form_values[ApplicantFieldNames.NOME],
        )
        st.session_state.placeholder_form_values[ApplicantFieldNames.CPF] = st.text_input(
            "CPF",
            value=st.session_state.placeholder_form_values[ApplicantFieldNames.CPF],
        )
        st.session_state.placeholder_form_values[ApplicantFieldNames.RG] = st.text_input(
            "RG", value=st.session_state.placeholder_form_values[ApplicantFieldNames.RG]
        )
        st.session_state.placeholder_form_values[ApplicantFieldNames.ESTADO_CIVIL] = st.text_input(
            "Estado Civil",
            value=st.session_state.placeholder_form_values[ApplicantFieldNames.ESTADO_CIVIL],
        )

    with col2:
        st.session_state.placeholder_form_values[ApplicantFieldNames.PROFISSAO] = st.text_input(
            "Profissão",
            value=st.session_state.placeholder_form_values[ApplicantFieldNames.PROFISSAO],
        )
        st.session_state.placeholder_form_values[ApplicantFieldNames.NACIONALIDADE] = st.text_input(
            "Nacionalidade",
            value=st.session_state.placeholder_form_values[ApplicantFieldNames.NACIONALIDADE],
        )
        st.session_state.placeholder_form_values[ApplicantFieldNames.GENERO] = st.selectbox(
            "Gênero",
            options=["Masculino", "Feminino", "Outro"],
            index=["Masculino", "Feminino", "Outro"].index(st.session_state.placeholder_form_values.get(ApplicantFieldNames.GENERO, "Masculino")),
        )

    st.write("Endereço:")
    col1, col2 = st.columns(2)

    with col1:
        st.session_state.placeholder_form_values[ApplicantFieldNames.ENDERECO] = st.text_input(
            "Logradouro e Número",
            value=st.session_state.placeholder_form_values[ApplicantFieldNames.ENDERECO],
        )
        st.session_state.placeholder_form_values[ApplicantFieldNames.COMPLEMENTO] = st.text_input(
            "Complemento (opcional)",
            value=st.session_state.placeholder_form_values.get(ApplicantFieldNames.COMPLEMENTO, ""),
        )
        st.session_state.placeholder_form_values[ApplicantFieldNames.BAIRRO] = st.text_input(
            "Bairro",
            value=st.session_state.placeholder_form_values.get(ApplicantFieldNames.BAIRRO, ""),
        )

    with col2:
        st.session_state.placeholder_form_values[ApplicantFieldNames.CEP] = st.text_input(
            "CEP",
            value=st.session_state.placeholder_form_values.get(ApplicantFieldNames.CEP, ""),
        )
        st.session_state.placeholder_form_values[ApplicantFieldNames.CIDADE] = st.text_input(
            "Cidade",
            value=st.session_state.placeholder_form_values.get(ApplicantFieldNames.CIDADE, ""),
        )
        st.session_state.placeholder_form_values[ApplicantFieldNames.ESTADO] = st.text_input(
            "Estado",
            value=st.session_state.placeholder_form_values.get(ApplicantFieldNames.ESTADO, ""),
        )


def render_custom_fields():
    """Render custom fields if they exist"""
    if not st.session_state.custom_fields:
        return

    st.write("Campos adicionais:")

    for i in range(0, len(st.session_state.custom_fields), 2):
        col1, col2 = st.columns(2)

        with col1:
            if i < len(st.session_state.custom_fields):
                field = st.session_state.custom_fields[i]
                st.session_state.placeholder_form_values[field] = st.text_input(
                    f"{field}",
                    key=f"custom_{i}",
                    value=st.session_state.placeholder_form_values.get(field, ""),
                )

        with col2:
            if i + 1 < len(st.session_state.custom_fields):
                field = st.session_state.custom_fields[i + 1]
                st.session_state.placeholder_form_values[field] = st.text_input(
                    f"{field}",
                    key=f"custom_{i+1}",
                    value=st.session_state.placeholder_form_values.get(field, ""),
                )


def handle_add_field():
    """Render the add field section and handle field addition"""
    st.write("Adicionar novo campo:")
    col1, col2, col3 = st.columns([2, 2, 1])

    with col1:
        new_field_name = st.text_input("Nome do campo", key="new_field_name")

    with col2:
        new_field_value = st.text_input("Valor do campo", key="new_field_value")

    with col3:
        if st.button("Adicionar", key="add_field_button"):
            if new_field_name and new_field_name not in st.session_state.custom_fields and new_field_name not in REQUIRED_FIELDS:
                st.session_state.custom_fields.append(new_field_name)
                st.session_state.placeholder_form_values[new_field_name] = new_field_value
                st.success(f"Campo '{new_field_name}' adicionado com sucesso!")
                st.rerun()
            elif not new_field_name:
                st.warning("Por favor, insira um nome para o campo.")
            else:
                st.warning("Este campo já existe.")


def handle_remove_fields():
    """Handle removal of custom fields"""
    if st.session_state.custom_fields:
        if st.button("Remover campos adicionais", key="remove_fields_button"):
            for field in st.session_state.custom_fields:
                if field in st.session_state.placeholder_form_values:
                    del st.session_state.placeholder_form_values[field]
            st.session_state.custom_fields = []
            st.rerun()


def handle_placeholder_form():
    """
    Create a form for the user to input placeholder values.
    Returns a dictionary of placeholder values.
    """
    phone_number, fetch_user, auto_lookup = handle_user_search()

    # Process fetch user request from button or auto lookup
    if (fetch_user or auto_lookup) and phone_number:
        if fetch_and_apply_user_info(phone_number):
            if auto_lookup:
                pass
            else:
                st.rerun()
    elif fetch_user:
        st.warning("Por favor, insira um número de telefone válido")

    initialize_form_values()
    st.subheader("Valores dos Placeholders")

    render_required_fields()
    render_custom_fields()

    handle_add_field()
    handle_remove_fields()

    return st.session_state.placeholder_form_values


def main(user: dict):
    """Main function to orchestrate the placeholder replacement workflow."""
    initialize_session_state()
    show_instructions()

    doc_manager = handle_file_selection_or_upload()
    if doc_manager is None:
        return

    placeholder_values = handle_placeholder_form()

    if placeholder_values:
        st.session_state["placeholder_values"] = placeholder_values

    all_required_filled = all((placeholder_values.get(field, "") or "").strip() for field in REQUIRED_FIELDS)

    if placeholder_values and any(placeholder_values.values()):
        with st.expander("Preview dos valores dos placeholders"):
            st.json(placeholder_values)

    if st.button("Replace placeholders", key="replace_button"):
        if all_required_filled:
            output_path = process_document(doc_manager, placeholder_values)

            url = upload_to_s3(output_path)

            st.success("Document processed successfully!")
            st.markdown(f"[Download processed document]({url})")

            clean_up_files(output_path)
        else:
            missing_fields = [field for field in REQUIRED_FIELDS if not (placeholder_values.get(field, "") or "").strip()]
            st.error(f"Por favor, preencha todos os campos obrigatórios: {', '.join(missing_fields)}")


auth.auth_wrapper(page)

if __name__ == "__main__":
    exec_arn = "arn:aws:states:us-east-1:216495393214:execution:lexter-copilot-api-staging:af24fd1d-5478-4dd7-a65e-769a5906c6b7"

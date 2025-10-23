from lexter_copilot import enums


def sessions() -> str:
    return "/Sessões"


def sessions_by_user() -> str:
    return "/Sessões_de_um_usuário"


def session(session_id: str) -> str:
    return f"/Sessão?session_id={session_id}"


def test_agent(action: enums.Action) -> str:
    return f"/Testar_Agente?action={action}"


def describe_output() -> str:
    return "/Checar_Output"


def new_case() -> str:
    return "/Novo_Caso"


def cases_by_user() -> str:
    return "/Casos_de_um_usuário"


def case(case_id: str) -> str:
    return f"/Caso?case_id={case_id}"


def create_one_piece_input_analysis() -> str:
    return "/Análise_Inputs_Criação_de_Peça"


def whatsapp_chat_analysis() -> str:
    return "/Análise_Whatsapp_Chats"


def chat_analysis() -> str:
    return "/Análise_Chats"


def chat(chat_id: str) -> str:
    return f"/Ver_Chat?chat_id={chat_id}"


def ticket_analysis() -> str:
    return "/Análise_Tickets"


def qa_piece() -> str:
    return "/QA_Piece"


def qa_fields() -> str:
    return "/Campos_de_QA"


def qa_field(field_id: str) -> str:
    return f"/Campo_de_QA?field_id={field_id}"


def qa_tags() -> str:
    return "/Tags_de_QA"


def qa_tag(tag_id: str) -> str:
    return f"/Tag_de_QA?tag_id={tag_id}"


def placeholder() -> str:
    return "/Placeholder"


def ticket(ticket_id: str) -> str:
    return f"/Ticket?ticket_id={ticket_id}"

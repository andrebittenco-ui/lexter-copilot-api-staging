from datetime import datetime

from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK

# SESSION


def session(
    session_id: str,
    user_id: str,
    session_date: datetime,
) -> dict:
    return {
        PK: session_pk(session_id),
        SK: session_sk(),
        GSI1_PK: session_gsi1_pk(),
        GSI1_SK: session_gsi1_sk(session_id, user_id, session_date),
    }


def session_key(session_id: str) -> dict:
    return {PK: session_pk(session_id), SK: session_sk()}


def session_pk(session_id: str) -> str:
    return f"SESSION#{session_id}"


def session_sk() -> str:
    return "SESSION"


def session_gsi1_pk() -> str:
    return "SESSION"


def session_gsi1_sk(session_id: str, user_id: str, session_date: datetime) -> str:
    session_date_timestamp = session_date.timestamp()
    return f"{user_id}#{session_date_timestamp}#{session_id}"


# MSG


def msg(msg_id: str, session_id: str, msg_date: datetime) -> dict:
    return {
        PK: msg_pk(msg_id),
        SK: msg_sk(),
        GSI1_PK: msg_gsi1_pk(session_id),
        GSI1_SK: msg_gsi1_sk(msg_id, msg_date),
    }


def msg_key(msg_id: str) -> dict:
    return {PK: msg_pk(msg_id), SK: msg_sk()}


def msg_pk(msg_id: str) -> str:
    return f"MSG#{msg_id}"


def msg_sk() -> str:
    return "MSG"


def msg_gsi1_pk(session_id: str) -> str:
    return f"MSG#SESSION#{session_id}"


def msg_gsi1_sk(msg_id: str, msg_date: datetime) -> str:
    msg_date_timestamp = msg_date.timestamp()
    return f"{msg_date_timestamp}#{msg_id}"


# CASE


def case(case_id: str, user_id: str, timestamp: datetime) -> dict:
    return {
        PK: case_pk(case_id),
        SK: case_sk(),
        GSI1_PK: case_gsi1_pk(),
        GSI1_SK: case_gsi1_sk(user_id, timestamp, case_id),
    }


def case_key(case_id: str) -> dict:
    return {PK: case_pk(case_id), SK: case_sk()}


def case_pk(case_id: str) -> str:
    return f"CASE#{case_id}"


def case_sk() -> str:
    return "CASE"


def case_gsi1_pk() -> str:
    return "CASE"


def case_gsi1_sk(user_id: str, timestamp: datetime, case_id: str) -> str:
    timestamp_str = timestamp.timestamp()
    return f"{user_id}#{timestamp_str}#{case_id}"


# TASK EXECUTION


def task_execution(case_id: str, exec_name: str, timestamp: datetime, user_id: str) -> dict:
    return {
        PK: task_execution_pk(case_id),
        SK: task_execution_sk(exec_name),
        GSI1_PK: task_execution_gsi1_pk(),
        GSI1_SK: task_execution_gsi1_sk(user_id, exec_name, timestamp, case_id),
    }


def task_execution_key(case_id: str, exec_name: str) -> dict:
    return {PK: task_execution_pk(case_id), SK: task_execution_sk(exec_name)}


def task_execution_pk(case_id: str) -> str:
    return f"CASE#{case_id}"


def task_execution_sk(exec_name: str) -> str:
    return f"TASK#{exec_name}"


def task_execution_gsi1_pk() -> str:
    return "TASK"


def task_execution_gsi1_sk(user_id: str, exec_name: str, timestamp: datetime, case_id: str) -> str:
    timestamp_str = timestamp.timestamp()
    return f"{user_id}#{exec_name}#{timestamp_str}#{case_id}"


# CASE DOCUMENT


def case_document(
    case_id: str,
    document_id: str,
    timestamp: datetime,
    user_id: str,
    doc_type: str,
) -> dict:
    return {
        PK: case_document_pk(case_id),
        SK: case_document_sk(document_id),
        GSI1_PK: case_document_gsi1_pk(),
        GSI1_SK: case_document_gsi1_sk(user_id, doc_type, timestamp, case_id),
    }


def case_document_key(case_id: str, document_id: str) -> dict:
    return {PK: case_document_pk(case_id), SK: case_document_sk(document_id)}


def case_document_pk(case_id: str) -> str:
    return f"CASE#{case_id}"


def case_document_sk(document_id: str) -> str:
    return f"DOC#{document_id}"


def case_document_gsi1_pk() -> str:
    return "DOC"


def case_document_gsi1_sk(user_id: str, doc_type: str, timestamp: datetime, case_id: str) -> str:
    timestamp_str = timestamp.timestamp()
    return f"{user_id}#{doc_type}#{timestamp_str}#{case_id}"


# TICKET


def ticket(
    ticket_id: str,
    created_at: datetime,
    company_id: str,
    applicant_phone_number: str,
) -> dict:
    return {
        PK: ticket_pk(ticket_id),
        SK: ticket_sk(created_at),
        GSI1_PK: ticket_gsi1_pk(),
        GSI1_SK: ticket_gsi1_sk(company_id, applicant_phone_number, created_at, ticket_id),
    }


def ticket_key(ticket_id: str, created_at: datetime) -> dict:
    return {PK: ticket_pk(ticket_id), SK: ticket_sk(created_at)}


def ticket_pk(ticket_id: str) -> str:
    return f"TICKET#{ticket_id}"


def ticket_sk(created_at: datetime) -> str:
    created_at_str = created_at.timestamp()
    return f"TICKET#{created_at_str}"


def ticket_gsi1_pk() -> str:
    return "TICKET"


def ticket_gsi1_sk(company_id: str, applicant_phone_number: str, created_at: datetime, ticket_id: str) -> str:
    created_at_str = created_at.timestamp()
    return f"{company_id}#{applicant_phone_number}#{created_at_str}#{ticket_id}"

from datetime import datetime

from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK

# CHAT CLASSIFICATION


def chat_classification(
    chat_id: str,
    company_id: str,
    timestamp: datetime,
) -> dict:
    return {
        PK: chat_classification_pk(chat_id),
        SK: chat_classification_sk(),
        GSI1_PK: chat_classification_gsi1_pk(),
        GSI1_SK: chat_classification_gsi1_sk(company_id, timestamp, chat_id),
    }


def chat_classification_key(chat_id: str) -> dict:
    return {PK: chat_classification_pk(chat_id), SK: chat_classification_sk()}


def chat_classification_pk(chat_id: str) -> str:
    return f"CHAT_CLASS#{chat_id}"


def chat_classification_sk() -> str:
    return "CHAT_CLASS"


def chat_classification_gsi1_pk() -> str:
    return "CHAT_CLASS"


def chat_classification_gsi1_sk(company_id: str, timestamp: datetime, chat_id: str) -> str:
    timestamp_str = timestamp.timestamp()
    return f"{company_id}#{timestamp_str}#{chat_id}"


# CLASSIFICATION FIELD


def classification_field(
    field_id: str,
    company_id: str,
) -> dict:
    return {
        PK: classification_field_pk(field_id),
        SK: classification_field_sk(),
        GSI1_PK: classification_field_gsi1_pk(),
        GSI1_SK: classification_field_gsi1_sk(company_id, field_id),
    }


def classification_field_key(field_id: str) -> dict:
    return {PK: classification_field_pk(field_id), SK: classification_field_sk()}


def classification_field_pk(field_id: str) -> str:
    return f"CLASS_FIELD#{field_id}"


def classification_field_sk() -> str:
    return "CLASS_FIELD"


def classification_field_gsi1_pk() -> str:
    return "CLASS_FIELD"


def classification_field_gsi1_sk(company_id: str, field_id: str) -> str:
    return f"{company_id}#{field_id}"


# CHAT FIELD VALUE


def chat_field_value(
    chat_id: str,
    field_id: str,
    company_id: str,
    timestamp: datetime,
) -> dict:
    return {
        PK: chat_field_value_pk(chat_id),
        SK: chat_field_value_sk(field_id),
        GSI1_PK: chat_field_value_gsi1_pk(field_id),
        GSI1_SK: chat_field_value_gsi1_sk(company_id, timestamp),
    }


def chat_field_value_key(chat_id: str, field_id: str) -> dict:
    return {PK: chat_field_value_pk(chat_id), SK: chat_field_value_sk(field_id)}


def chat_field_value_pk(chat_id: str) -> str:
    return f"CHAT_CLASS#{chat_id}"


def chat_field_value_sk(field_id: str) -> str:
    return f"FIELD#{field_id}"


def chat_field_value_gsi1_pk(field_id: str) -> str:
    return f"FIELD_VALUE#{field_id}"


def chat_field_value_gsi1_sk(company_id: str, timestamp: datetime) -> str:
    timestamp_str = timestamp.timestamp()
    return f"{company_id}#{timestamp_str}"


# TAG DEFINITION


def tag_definition(
    company_id: str,
    tag_name: str,
    tag_id: str,
) -> dict:
    return {
        PK: tag_definition_pk(company_id),
        SK: tag_definition_sk(tag_name),
        GSI1_PK: tag_definition_gsi1_pk(),
        GSI1_SK: tag_definition_gsi1_sk(tag_id),
    }


def tag_definition_key(company_id: str, tag_name: str) -> dict:
    return {PK: tag_definition_pk(company_id), SK: tag_definition_sk(tag_name)}


def tag_definition_pk(company_id: str) -> str:
    return f"TAG_DEF_NAME#{company_id}"


def tag_definition_sk(tag_name: str) -> str:
    return tag_name


def tag_definition_gsi1_pk() -> str:
    return "TAG_DEF"


def tag_definition_gsi1_sk(tag_id: str) -> str:
    return tag_id


# CHAT TAG


def chat_tag(
    chat_id: str,
    tag_id: str,
    company_id: str,
    timestamp: datetime,
) -> dict:
    return {
        PK: chat_tag_pk(chat_id),
        SK: chat_tag_sk(tag_id),
        GSI1_PK: chat_tag_gsi1_pk(tag_id),
        GSI1_SK: chat_tag_gsi1_sk(company_id, timestamp),
    }


def chat_tag_key(chat_id: str, tag_id: str) -> dict:
    return {PK: chat_tag_pk(chat_id), SK: chat_tag_sk(tag_id)}


def chat_tag_pk(chat_id: str) -> str:
    return f"CHAT_TAG#{chat_id}"


def chat_tag_sk(tag_id: str) -> str:
    return f"TAG_DEF#{tag_id}"


def chat_tag_gsi1_pk(tag_id: str) -> str:
    return f"TAG_DEF#{tag_id}"


def chat_tag_gsi1_sk(company_id: str, timestamp: datetime) -> str:
    timestamp_str = timestamp.timestamp()
    return f"{company_id}#{timestamp_str}"


# TICKET TAG


def ticket_tag(
    ticket_id: str,
    tag_id: str,
    company_id: str,
    timestamp: datetime,
) -> dict:
    return {
        PK: ticket_tag_pk(ticket_id),
        SK: ticket_tag_sk(tag_id),
        GSI1_PK: ticket_tag_gsi1_pk(tag_id),
        GSI1_SK: ticket_tag_gsi1_sk(company_id, timestamp),
    }


def ticket_tag_key(ticket_id: str, tag_id: str) -> dict:
    return {PK: ticket_tag_pk(ticket_id), SK: ticket_tag_sk(tag_id)}


def ticket_tag_pk(ticket_id: str) -> str:
    return f"TICKET_TAG#{ticket_id}"


def ticket_tag_sk(tag_id: str) -> str:
    return f"TAG_DEF#{tag_id}"


def ticket_tag_gsi1_pk(tag_id: str) -> str:
    return f"TICKET_TAG_DEF#{tag_id}"


def ticket_tag_gsi1_sk(company_id: str, timestamp: datetime) -> str:
    timestamp_str = timestamp.timestamp()
    return f"{company_id}#{timestamp_str}"

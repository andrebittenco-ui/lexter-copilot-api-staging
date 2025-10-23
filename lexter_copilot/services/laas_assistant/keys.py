from datetime import datetime

from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK

# Thread


def thread(user_id: str, thread_id: str, timestamp: datetime) -> dict:
    """Generates keys for a thread record."""
    return {
        PK: thread_pk(user_id),
        SK: thread_sk(thread_id),
        GSI1_PK: thread_gsi1_pk(user_id),
        GSI1_SK: thread_gsi1_sk(timestamp),
    }


def thread_key(user_id: str, thread_id: str) -> dict:
    """Generates the primary key for retrieving a thread."""
    return {
        PK: thread_pk(user_id),
        SK: thread_sk(thread_id),
    }


def thread_pk(user_id: str) -> str:
    """Generates the partition key for a thread."""
    return f"USER#{user_id}"


def thread_sk(thread_id: str) -> str:
    """Generates the sort key for a thread."""
    return f"THREAD#{thread_id}"


def thread_gsi1_pk(user_id: str) -> str:
    """Generates the GSI1 partition key for a thread."""
    return f"USER#{user_id}"


def thread_gsi1_sk(timestamp: datetime) -> str:
    """Generates the GSI1 sort key for a thread."""
    timestamp_str = timestamp.timestamp()
    return f"#{timestamp_str}"


# ThreadMessage


def thread_message(thread_id: str, message_id: str, user_id: str, timestamp: datetime) -> dict:
    """Generates keys for a thread message record."""
    return {
        PK: thread_message_pk(thread_id),
        SK: thread_message_sk(message_id),
        GSI1_PK: thread_message_gsi1_pk(user_id, thread_id),
        GSI1_SK: thread_message_gsi1_sk(timestamp),
    }


def thread_message_key(thread_id: str, message_id: str) -> dict:
    """Generates the primary key for retrieving a thread message."""
    return {
        PK: thread_message_pk(thread_id),
        SK: thread_message_sk(message_id),
    }


def thread_message_pk(thread_id: str) -> str:
    """Generates the partition key for a thread message."""
    return f"THREAD#{thread_id}"


def thread_message_sk(message_id: str) -> str:
    """Generates the sort key for a thread message."""
    return f"MESSAGE#{message_id}"


def thread_message_gsi1_pk(user_id: str, thread_id: str) -> str:
    """Generates the GSI1 partition key for a thread message."""
    return f"USER#{user_id}#{thread_id}"


def thread_message_gsi1_sk(timestamp: datetime) -> str:
    """Generates the GSI1 sort key for a thread message."""
    timestamp_str = timestamp.timestamp()
    return f"#{timestamp_str}"


def thread_messages_by_thread_key(thread_id: str) -> dict:
    """Generates the key for querying all messages in a thread."""
    return {PK: thread_message_pk(thread_id)}


def thread_messages_by_user_thread_key(user_id: str, thread_id: str) -> dict:
    """Generates the key for querying all messages in a thread for a specific user."""
    return {GSI1_PK: thread_message_gsi1_pk(user_id, thread_id)}


# StepOperation


def step_operation(message_id: str, step_operation_id: str, timestamp: datetime) -> dict:
    """Generates keys for a step operation record."""
    return {
        PK: step_operation_pk(message_id),
        SK: step_operation_sk(step_operation_id),
        GSI1_PK: step_operation_gsi1_pk(),
        GSI1_SK: step_operation_gsi1_sk(timestamp),
    }


def step_operation_key(message_id: str, step_operation_id: str) -> dict:
    """Generates the primary key for retrieving a step operation."""
    return {
        PK: step_operation_pk(message_id),
        SK: step_operation_sk(step_operation_id),
    }


def step_operation_pk(message_id: str) -> str:
    """Generates the partition key for a step operation."""
    return f"MESSAGE#{message_id}"


def step_operation_sk(step_operation_id: str) -> str:
    """Generates the sort key for a step operation."""
    return f"STEP_OPERATION#{step_operation_id}"


def step_operation_gsi1_pk() -> str:
    """Generates the GSI1 partition key for a step operation."""
    return "STEP_OPERATION"


def step_operation_gsi1_sk(timestamp: datetime) -> str:
    """Generates the GSI1 sort key for a step operation."""
    timestamp_str = timestamp.timestamp()
    return f"#{timestamp_str}"


def step_operations_by_message_key(message_id: str) -> dict:
    """Generates the key for querying all step operations for a message."""
    return {PK: step_operation_pk(message_id)}


def step_operations_chronological_key() -> dict:
    """Generates the key for querying step operations chronologically."""
    return {GSI1_PK: step_operation_gsi1_pk()}

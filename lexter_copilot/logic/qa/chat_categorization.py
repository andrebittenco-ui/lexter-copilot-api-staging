import asyncio
import random
import uuid
from datetime import datetime, timedelta
from typing import Optional

import pandas as pd

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_qa_table
from lexter_copilot.crud import qa as qa_crud
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy_async
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.external_services.validators import validate_no_repeated_words, validate_regex_pattern
from lexter_copilot.logic.qa.dataset_preparation import get_chat_messages, get_messages, prepare_messages_data
from lexter_copilot.schemas import qa as qa_schemas
from lexter_copilot.schemas.base import HeaderArgs

SYSTEM_PROMPT = """Você é um Analista de Operações especializado em análise de atendimentos via WhatsApp.

INSTRUÇÕES:
1. Analise a conversa entre os seguintes participantes:
   - APLICANTE (cliente)
   - ASSISTENTE (bot)
   - ESCRITÓRIO (advogados)

2. Use APENAS informações presentes na conversa
3. Seja específico e inclua evidências concretas da conversa
4. Estruture sua análise nos campos abaixo
5. IMPORTANTE: Mantenha exatamente os cabeçalhos SUMMARY, BLOCKING_FACTORS, CASE_STATUS e SUBJECT_TYPE, seguidos por "---"


INSTRUÇÕES PARA CADA CAMPO:
```
SUMMARY
- Faça um resumo conciso do caso e sua evolução em 2-3 frases
- Destaque os principais pontos da conversa e seu desfecho

BLOCKING_FACTORS
- Liste apenas 1-2 fatores bloqueantes mais relevantes
- Para cada fator, forneça explicação com evidências específicas da conversa

Categorias disponíveis:
"Apenas Consultivo" - Cliente buscava somente informações/orientações
"Sem Documentação" - Cliente não possui documentos necessários para prosseguir
"Custo/Benefício" - Cliente avaliou que custos ou riscos não compensam
"Timing Inadequado" - Cliente pretende agir em momento futuro
"Concorrência" - Cliente optou por outro escritório/profissional
"Desqualificado" - Caso não se enquadra nos critérios de aceitação
"Desistência" - Cliente abandonou conversa sem justificativa clara
"Outros" - Caso não se enquadre em nenhuma das categorias anteriores

Formato esperado:
"3. Custo/Benefício:
- Cliente considerou valores muito altos para prosseguir
- Mencionou preferir resolver diretamente com a empresa"

CASE_STATUS
Use EXATAMENTE uma das opções abaixo:
"Etapa 1 - Bot entende caso inicial"
"Etapa 2 - Bot coleta dados e informações do usuário"
"Etapa 3 - Bot faz perguntas específicas sobre o caso"
"Etapa 4 - Bot gera resumo do atendimento"
"Etapa 5 - Bot encaminha para advogado"
"Etapa 6 - Advogado assume a conversa"

SUBJECT_TYPE
- Indique a área jurídica principal
- Separe as subcategorias por hífen
- Exemplo: "Trabalhista - Rescisão Indevida - Horas Extras - FGTS"
```

FORMATO DA RESPOSTA:
```
SUMMARY
- ...
---
BLOCKING_FACTORS
- ...
---
CASE_STATUS
- ...
---
SUBJECT_TYPE
- ...
```
"""


async def analyze_chat_by_id(
    chat_id: str,
    overwrite: bool = False,
) -> Optional[qa_schemas.ChatClassificationDB]:
    """Analyze a specific chat by its ID and save results to JSON

    Args:
        chat_id: ID of the chat to analyze
        overwrite: If False and classification exists, returns existing classification

    Returns:
        ChatClassificationDB object if analysis succeeds, None if analysis fails
    """
    logger.info(f"[{chat_id}] Starting analysis (overwrite={overwrite})")
    qa_table = get_qa_table()

    # Check if classification already exists
    chat_class = qa_crud.get_chat_classification(qa_table, chat_id)
    if chat_class and not overwrite:
        logger.info(f"[{chat_id}] Using existing classification from {chat_class.timestamp}")
        return chat_class

    # Get messages for the chat
    logger.debug(f"[{chat_id}] Fetching messages")
    msgs_df = get_chat_messages(chat_id)

    if msgs_df is None or msgs_df.empty:
        logger.warning(f"[{chat_id}] No messages found in database")
        return None

    # Filter messages for specific chat
    chat_msgs_df = msgs_df[msgs_df["chatid"] == chat_id]
    if chat_msgs_df.empty:
        logger.warning(f"[{chat_id}] No messages found after filtering")
        return None

    # Log message stats
    msg_count = len(chat_msgs_df)
    date_range = f"{chat_msgs_df['timestamp'].min():%Y-%m-%d} to {chat_msgs_df['timestamp'].max():%Y-%m-%d}"
    logger.info(f"[{chat_id}] Analyzing {msg_count} messages from {date_range}")

    # Analyze chat
    header_args = HeaderArgs(user_id="user_id_not_found", session_id=chat_id)
    chat_class = await categorize_chat(chat_msgs_df, header_args)
    if chat_class:
        qa_crud.insert_chat_classification(qa_table, chat_class)
        logger.info(f"[{chat_id}] Successfully saved classification to DynamoDB")
        return chat_class
    else:
        logger.error(f"[{chat_id}] Failed to generate classification")
        return None


async def analyze_sample_chats(
    sample_size: int = 5,
    overwrite: bool = False,
) -> pd.DataFrame:
    """Analyze a sample of recent chats from the previous day and return results as DataFrame"""
    # Get and prepare messages from previous day
    end_time = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    start_time = end_time - timedelta(days=1)
    msgs_df = prepare_messages_data(get_messages(start_time, end_time))

    if msgs_df is None or msgs_df.empty:
        logger.warning("No messages found in the last 24 hours")
        return pd.DataFrame()

    # Sample chats and analyze each one
    chat_ids = random.sample(list(msgs_df["chatid"].unique()), min(sample_size, len(msgs_df["chatid"].unique())))
    results = {}

    header_args = HeaderArgs(user_id="not_found", session_id=str(uuid.uuid4()))

    for chat_id in chat_ids:
        chat_msgs = msgs_df[msgs_df["chatid"] == chat_id]
        chat_class = await categorize_chat(chat_msgs, header_args)
        if chat_class:
            results[chat_id] = {
                "SUBJECT_TYPE": chat_class.subject_type_list,
                "CASE_STATUS": chat_class.normalized_case_status,
                "BLOCKING_FACTORS": chat_class.blocking_factors,
                "SUMMARY": chat_class.summary,
            }

    return export_chat_analysis_to_df(results, start_time, end_time)


async def categorize_chat(chat_msgs_df: pd.DataFrame, header_args: HeaderArgs) -> Optional[qa_schemas.ChatClassificationDB]:
    """Categorize a single chat using LLM analysis

    Args:
        chat_msgs_df: DataFrame containing chat messages
        header_args: Header arguments for the request

    Returns:
        ChatClassificationDB object if analysis succeeds, None if analysis fails
    """
    try:
        chat_text = _format_chat_messages(chat_msgs_df)
        messages = _prepare_llm_messages(chat_text)
        params = llm_schemas.ChatParameters(deployment_name="gpt-4o", temperature=0.5)

        response = await _get_llm_response(messages, params, chat_msgs_df, header_args)

        if not response.success:
            logger.error(f"Failed to categorize chat: {response.error_msg}")
            return None

        content = response.chat_completion.choices[0].message.content
        chat_class_dict = _parse_llm_response(content)

        chat_id = str(chat_msgs_df["chatid"].iloc[0])
        company_id = str(chat_msgs_df["companyid"].iloc[0])
        timestamp = chat_msgs_df["timestamp"].min()

        return qa_schemas.ChatClassificationDB(
            chat_id=chat_id,
            company_id=company_id,
            timestamp=timestamp,
            subject_type=chat_class_dict.get("SUBJECT_TYPE"),
            case_status=chat_class_dict.get("CASE_STATUS"),
            blocking_factors=chat_class_dict.get("BLOCKING_FACTORS"),
            summary=chat_class_dict.get("SUMMARY"),
            metadata={"source": "auto_categorization"},
        )

    except Exception as e:
        logger.error(f"Error categorizing chat: {str(e)}")
        return None


def _format_chat_messages(chat_msgs_df: pd.DataFrame) -> str:
    """Format chat messages into a single string"""
    messages = []
    for _, msg in chat_msgs_df.iterrows():
        content = _get_message_content(msg)
        messages.append(f"{msg['sender_type']}: {content}")
    return "\n".join(messages)


def _get_message_content(msg: pd.Series) -> str:
    """Extract content from a message based on its type"""
    if msg["type"] == "audio":
        transcription = msg["transcription"]
        return "Não foi possível transcribir o áudio" if pd.isna(transcription) else f"(audio) {transcription}"
    elif msg["type"] == "text":
        return "" if pd.isna(msg["body"]) else str(msg["body"])
    else:
        body_text = "" if pd.isna(msg["body"]) else str(msg["body"])
        return f"({msg['type']}) {body_text}"


def _prepare_llm_messages(chat_text: str) -> list[llm_schemas.Message]:
    """Prepare messages for LLM"""
    return [llm_schemas.Message(role="system", content=SYSTEM_PROMPT), llm_schemas.Message(role="user", content=chat_text)]


async def _get_llm_response(
    messages: list[llm_schemas.Message], params: llm_schemas.ChatParameters, chat_msgs_df: pd.DataFrame, header_args: HeaderArgs
) -> llm_schemas.ChatResponse:
    """Get response from LLM service"""
    chat_id = str(chat_msgs_df["chatid"].iloc[0])
    timestamp_format = f"chat_categorization_{chat_msgs_df['timestamp'].min():%Y%m%d}_{chat_msgs_df['timestamp'].max():%Y%m%d}"

    return await try_call_load_balancer_proxy_async(
        messages=messages,
        params=params,
        base_agent=None,
        header_args=header_args,
        action="chat_categorization",
        external_id=timestamp_format,
        base_metadata_dict={
            "tags": ["chat_categorization"],
            "mask_input": True,
            "mask_output": True,
            "trace_id": timestamp_format,
            "session": timestamp_format,
            "generation_name": chat_id,
        },
        content_validators=[
            validate_no_repeated_words(),
            validate_regex_pattern(r"SUMMARY\n.*\n---\nBLOCKING_FACTORS\n.*\n---\nCASE_STATUS\n.*\n---\nSUBJECT_TYPE"),
        ],
        validate_content_retries=3,
    )


def _parse_llm_response(content: str) -> dict:
    """Parse LLM response into categorization dictionary"""
    sections = content.split("---")
    categorization = {}
    for section in sections:
        for key in ["SUMMARY", "BLOCKING_FACTORS", "CASE_STATUS", "SUBJECT_TYPE"]:
            if key in section:
                categorization[key] = section.replace(key, "").strip()
    return categorization


def export_chat_analysis_to_df(chat_results: dict, start_time: datetime, end_time: datetime) -> pd.DataFrame:
    """Export chat analysis results to a pandas DataFrame

    Args:
        chat_results: Dictionary mapping chat IDs to their analysis results
        start_time: Start time of analysis period
        end_time: End time of analysis period

    Returns:
        DataFrame with columns: chatid, subject_type, case_status, blocking_factors
    """
    rows = []
    for chat_id, analysis in chat_results.items():
        try:
            rows.append(
                {
                    "chatid": chat_id,
                    "subject_type": analysis.get("SUBJECT_TYPE", ""),
                    "case_status": analysis.get("CASE_STATUS", ""),
                    "summary": analysis.get("SUMMARY", ""),
                    "blocking_factors": analysis.get("BLOCKING_FACTORS", ""),
                }
            )
        except Exception as e:
            logger.error(f"Error parsing analysis for chat {chat_id}: {str(e)}")
            continue

    df = pd.DataFrame(rows)
    # Export to CSV if DataFrame is not empty
    if not df.empty:
        output_path = f"chat_analysis_results_{start_time:%Y%m%d}_{end_time:%Y%m%d}.csv"
        df.to_csv(output_path, index=False)
        logger.info(f"Analysis results exported to {output_path}")

    return df


if __name__ == "__main__":
    chat_id = "5581935000878_558788158715"
    overwrite = True

    if chat_id:
        result = asyncio.run(analyze_chat_by_id(chat_id, overwrite=overwrite))
        if result:
            print(f"\nAnalysis Results for chat {chat_id}:")
    else:
        sample_size = 10
        df = asyncio.run(analyze_sample_chats(sample_size, overwrite=overwrite))

        print("\nAnalysis Results DataFrame:")
        print(df)

import asyncio
from typing import Optional

import pandas as pd

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_qa_table
from lexter_copilot.crud import qa as qa_crud
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy_async
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.external_services.validators import validate_no_repeated_words, validate_regex_pattern
from lexter_copilot.front.components.qa.utils import prepare_message_content
from lexter_copilot.schemas import qa as qa_schemas
from lexter_copilot.schemas.base import HeaderArgs


async def predict_ticket_tag(
    ticket_id: str,
    tag_id: str,
    overwrite: bool = False,
) -> Optional[qa_schemas.TicketTagDB]:
    """Predict if a ticket should have a specific tag using LLM.

    Args:
        ticket_id: ID of the ticket to analyze
        tag_id: ID of the tag to predict
        overwrite: If False and tag exists, returns existing tag

    Returns:
        TicketTagDB object with prediction results
    """
    logger.info(f"[{ticket_id}] Starting tag prediction for tag {tag_id}")
    qa_table = get_qa_table()

    # Get tag definition
    tag_def = qa_crud.get_tag_definition_by_id(qa_table, tag_id)
    if not tag_def:
        logger.error(f"[{ticket_id}] Tag {tag_id} not found")
        return None

    # Check if tag already exists
    existing_tags = qa_crud.get_ticket_tags(qa_table, ticket_id)
    if any(tag.tag_id == tag_id for tag in existing_tags) and not overwrite:
        logger.info(f"[{ticket_id}] Tag {tag_id} already exists")
        return next(tag for tag in existing_tags if tag.tag_id == tag_id)

    # Get messages for the ticket
    msgs_df = pd.read_parquet("/tmp/analise_ticket.parquet")
    if msgs_df is None or msgs_df.empty:
        logger.warning(f"[{ticket_id}] No messages found")
        return None

    ticket_msgs_df = msgs_df[msgs_df["ticket_id"] == ticket_id]
    if ticket_msgs_df.empty:
        logger.warning(f"[{ticket_id}] No messages found for ticket")
        return None

    ticket_tag = await predict_ticket_tag_from_data(ticket_id, tag_def, ticket_msgs_df)
    if ticket_tag:
        qa_crud.insert_ticket_tag(qa_table, ticket_tag)
        logger.info(f"[{ticket_id}] Successfully processed tag {tag_id} with value {ticket_tag.value}")

    return ticket_tag


async def predict_ticket_tag_from_data(
    ticket_id: str,
    tag_def: qa_schemas.TagDefinitionDB,
    ticket_msgs_df: pd.DataFrame,
) -> Optional[qa_schemas.TicketTagDB]:
    """Predict ticket tag using LLM. Args: ticket_id: Ticket ID, tag_def: Tag definition, msgs_df: Messages DataFrame. Returns: TicketTagDB with prediction."""
    ticket_text = _prepare_ticket_text(ticket_msgs_df)
    system_prompt = _create_system_prompt(tag_def)

    response = await _get_llm_prediction(ticket_id, tag_def, ticket_text, system_prompt)
    if not response.success:
        logger.error(f"[{ticket_id}] Failed to predict tag {tag_def.tag_id}: {response.error_msg}")
        return None

    return _parse_prediction_response(ticket_id, tag_def, response.chat_completion.choices[0].message.content)


def _prepare_ticket_text(ticket_msgs_df: pd.DataFrame) -> str:
    """Format DataFrame messages into text for LLM."""
    formatted_messages = []
    for _, message in ticket_msgs_df.iterrows():
        message_lines = prepare_message_content(message).splitlines()
        cleaned_content = " ".join(line for line in message_lines if line.strip())
        formatted_messages.append(f"<message sender_type='{message['sender_type']}'>{cleaned_content}</message>")
    formatted_conversation = "\n".join(formatted_messages)
    ticket_text = f"TROCA DE MENSAGENS:\n```\n{formatted_conversation}\n```"
    return ticket_text


def _create_system_prompt(tag_def: qa_schemas.TagDefinitionDB) -> str:
    """Create system prompt for tag prediction."""
    return f"""Você é um classificador preciso de tickets especializado em analisar conversas de atendimento ao cliente.

Sua tarefa é determinar se o seguinte ticket deve ser marcado com:

Nome da Tag: `{tag_def.tag_name}`
Descrição: `{tag_def.description or 'Nenhuma descrição fornecida'}`
Categoria: {tag_def.category or 'Nenhuma categoria fornecida'}

Diretrizes:
1. Analise o ticket minuciosamente, considerando o contexto completo
2. Concentre-se em evidências objetivas que correspondam à descrição da tag
3. Seja decisivo, mas mantenha alta precisão
4. Ao explicar sua decisão, cite trechos relevantes do ticket

Formato de Resposta Obrigatório:
```
<INICIO>
MOTIVO:
<explicação detalhada em múltiplas linhas>

CITAÇÃO: <citação relevante do ticket, ou "Não foi possível identificar uma citação relevante" se não houver>

VALOR: <SIM ou NAO>
<FIM>
```

Forneça apenas a resposta no formato acima, sem comentários adicionais.
"""


async def _get_llm_prediction(ticket_id: str, tag_def: qa_schemas.TagDefinitionDB, ticket_text: str, system_prompt: str):
    """Get prediction from LLM."""
    messages = [llm_schemas.Message(role="system", content=system_prompt), llm_schemas.Message(role="user", content=ticket_text)]

    params = llm_schemas.ChatParameters(deployment_name="gpt-4o", temperature=0.3)
    header_args = HeaderArgs(user_id="tag_prediction", session_id=ticket_id)

    return await try_call_load_balancer_proxy_async(
        messages=messages,
        params=params,
        base_agent=None,
        header_args=header_args,
        action="tag_prediction",
        external_id=f"tag_{tag_def.tag_id}_{ticket_id}",
        base_metadata_dict={
            "tags": ["tag_prediction"],
            "mask_input": False,
            "mask_output": False,
            "trace_id": ticket_id,
            "session": ticket_id,
            "generation_name": tag_def.tag_id,
        },
        content_validators=[
            validate_no_repeated_words(),
            validate_regex_pattern(r"<INICIO>.*MOTIVO:.*VALOR:\s*(SIM|NAO).*<FIM>"),
        ],
        validate_content_retries=3,
    )


def _parse_prediction_response(ticket_id: str, tag_def: qa_schemas.TagDefinitionDB, content: str) -> Optional[qa_schemas.TicketTagDB]:
    """Parse LLM response into TicketTagDB."""
    try:
        # Extract content between markers
        start_idx = content.find("<INICIO>") + len("<INICIO>")
        end_idx = content.find("<FIM>")
        if start_idx == -1 or end_idx == -1:
            raise ValueError("Response markers not found")

        content = content[start_idx:end_idx].strip()

        # Get everything between "MOTIVO:" and "VALOR:"
        motivo_start = content.find("MOTIVO:") + len("MOTIVO:")
        valor_start = content.find("VALOR:")
        if motivo_start == -1 or valor_start == -1:
            raise ValueError("Required sections not found")

        reason = content[motivo_start:valor_start].strip()

        # Get value after "VALOR:"
        value_text = content[valor_start:].strip()
        value = "sim" in value_text.lower()

        return qa_schemas.TicketTagDB(
            ticket_id=ticket_id, tag_id=tag_def.tag_id, company_id=tag_def.company_id, tagger_id="llm_tagger", value=value, reason=reason
        )

    except Exception as e:
        logger.error(f"[{ticket_id}] Error parsing tag prediction for {tag_def.tag_id}: {str(e)}")
        return None


if __name__ == "__main__":
    ticket_id = "01JJW9F8GQHVEVJHWW4PVGMC8N"
    tag_id = "ebee5e39-1db9-4a59-9b12-a1c490a7597a"
    overwrite = True
    result = asyncio.run(predict_ticket_tag(ticket_id, tag_id, overwrite=overwrite))
    if result:
        print("Resultados da Predição de Tag:")
        print(f"Tag {result.tag_id} aplicada ao ticket {result.ticket_id} com valor {result.value}")
        if result.reason:
            print(f"Motivo: {result.reason}")

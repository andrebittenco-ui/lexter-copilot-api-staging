from datetime import datetime

import awswrangler as wr
import pandas as pd

from lexter_copilot.core.app_logger import logger

# Constants
APPLICANT = "👨‍👩‍👧‍👦 applicant"
ASSISTANT = "🤖 assistant"
OFFICE = "👨‍⚖️ office"

TIME_THRESHOLDS = [
    (5, "01 0-5 seg"),
    (15, "02 5-15 seg"),
    (30, "03 15-30 seg"),
    (60, "04 30-60 seg"),
    (300, "05 1-5 min"),
    (3600, "06 5-60 min"),
    (43200, "07 1-12 horas"),
    (float("inf"), "08 > 12 horas"),
]

MESSAGE_COUNT_BINS = [0, 2, 3, 5, 10, 20, 50, 100, float("inf")]
MESSAGE_COUNT_LABELS = ["01 1 msg", "02 2 msgs", "03 3-5 msgs", "04 6-10 msgs", "05 11-20 msgs", "06 21-50 msgs", "07 51-100 msgs", "08 100+ msgs"]

OFFICE_MESSAGE_COUNT_BINS = [0, 1, 2, 3, 5, 10, 15, float("inf")]
OFFICE_MESSAGE_COUNT_LABELS = ["01 0 msgs", "02 1 msg", "03 2 msgs", "04 3-5 msgs", "05 6-10 msgs", "06 11-15 msgs", "07 16+ msgs"]


def get_chats_messages(chat_ids: list[str], companyid: str = "67bc9f8b38430bcc74d5b31d") -> pd.DataFrame:
    """Retrieve WhatsApp messages for multiple chats."""
    logger.info(f"Getting messages for {len(chat_ids)} chats")
    chat_ids_str = "','".join(chat_ids)
    query = f"""
        SELECT DISTINCT
        *
        FROM "silver_lexter_bsp_production"."lexter_bsp_messages" AS m
        WHERE m.chatid IN ('{chat_ids_str}')
        AND m.isnotification IS NULL OR m.isnotification = FALSE
        AND m.companyid = '{companyid}'
        ORDER BY m.chatid, m.timestamp
    """
    msgs_df = wr.athena.read_sql_query(sql=query, database="silver_lexter_bsp_production", ctas_approach=False)
    msgs_df = prepare_messages_data(msgs_df)
    logger.info(f"Found {len(msgs_df)} messages")
    return msgs_df


def get_chat_messages(chat_id: str) -> pd.DataFrame:
    """Retrieve WhatsApp messages for a single chat."""
    return get_chats_messages([chat_id])


def get_tickets_messages(ticket_ids: list[str]) -> pd.DataFrame:
    """Retrieve WhatsApp messages for multiple tickets."""
    logger.info(f"Getting messages for {len(ticket_ids)} tickets")
    ticket_ids_str = "','".join(ticket_ids)
    query = f"""
        SELECT DISTINCT
        m.*,
        t.id as ticket_id
        FROM "silver_lexter_bsp_production"."lexter_bsp_messages" AS m
        INNER JOIN "silver_lexter_bsp_production"."lexter_bsp_companies_ticket" AS t
        ON m.companyid = t.companyid
        AND m.companyid = '67bc9f8b38430bcc74d5b31d'
        AND m.applicantphonenumber = t.applicantphonenumber
        AND m.timestamp >= t.createdat
        AND (m.timestamp <= FROM_UNIXTIME(t.closedat) OR t.closedat IS NULL)
        WHERE t.id IN ('{ticket_ids_str}')
        AND m.isnotification IS NULL OR m.isnotification = FALSE
        ORDER BY m.timestamp
    """
    msgs_df = wr.athena.read_sql_query(sql=query, database="silver_lexter_bsp_production", ctas_approach=False)
    msgs_df = prepare_messages_data(msgs_df)
    logger.info(f"Found {len(msgs_df)} messages")
    return msgs_df


def get_ticket_messages(ticket_id: str) -> pd.DataFrame:
    """Retrieve WhatsApp messages for a single ticket."""
    msgs_df = get_tickets_messages([ticket_id])
    return msgs_df


def get_messages(start_datetime: datetime, end_datetime: datetime) -> pd.DataFrame:
    """Retrieve WhatsApp messages for analysis."""
    logger.info(f"Getting messages for {start_datetime} to {end_datetime}")

    query = f"""
        WITH first_messages AS (
            SELECT
                chatid,
                MIN(timestamp) as first_message_time
            FROM "silver_lexter_bsp_production"."lexter_bsp_messages"
            GROUP BY chatid
            HAVING MIN(timestamp) >= TIMESTAMP '{start_datetime.strftime("%Y-%m-%d %H:%M:%S")}'
            AND MIN(timestamp) <= TIMESTAMP '{end_datetime.strftime("%Y-%m-%d %H:%M:%S")}'
        )
        SELECT DISTINCT
            m.*
        FROM "silver_lexter_bsp_production"."lexter_bsp_messages" AS m
        INNER JOIN first_messages fm ON m.chatid = fm.chatid
        WHERE m.isnotification IS NULL OR m.isnotification = FALSE
          AND m.companyid = '67bc9f8b38430bcc74d5b31d'
        ORDER BY m.chatid, m.timestamp
    """  # Filtrando só os do Carreira para a base toda.
    df = wr.athena.read_sql_query(sql=query, database="silver_lexter_bsp_production", ctas_approach=False)
    logger.info(f"Found {len(df)} messages")
    return df


def get_tickets_df(start_datetime: datetime, end_datetime: datetime) -> pd.DataFrame:
    """Retrieve tickets within the specified date range."""
    logger.info("Getting tickets")
    query = f"""
    SELECT t.*, c.name as company_name
    FROM "silver_lexter_bsp_production"."lexter_bsp_companies_ticket" AS t
    INNER JOIN mongo_lexter.companies AS c ON c._id = t.companyid
    WHERE t.createdat >= TIMESTAMP '{start_datetime.strftime("%Y-%m-%d %H:%M:%S")}'
    AND t.companyid = '67bc9f8b38430bcc74d5b31d'
    AND t.createdat <= TIMESTAMP '{end_datetime.strftime("%Y-%m-%d %H:%M:%S")}'
    ORDER BY t.createdat
    """
    tickets_df = wr.athena.read_sql_query(sql=query, database="silver_lexter_bsp_production", ctas_approach=False)
    logger.info(f"Found {len(tickets_df)} tickets")
    return tickets_df


def append_ticket_id_to_messages(msgs_df: pd.DataFrame, tickets_df: pd.DataFrame) -> pd.DataFrame:
    """Append ticket ID to messages based on company ID, applicant phone number and timestamps."""
    logger.info("Appending ticket IDs to messages")

    msgs_df_ = msgs_df.copy()
    tickets_df_ = tickets_df.copy()

    # Convert timestamps to unix milliseconds for comparison
    msgs_df_["message_timestamp_unix"] = msgs_df_["timestamp"].astype(int) // 10**6

    tickets_df_ = tickets_df_.sort_values(["companyid", "applicantphonenumber", "createdat"]).reset_index(drop=True).copy()
    tickets_df_.rename(columns={"id": "ticket_id"}, inplace=True)
    tickets_df_["ticket_created_at_unix"] = tickets_df_["createdat"].astype(int) // 10**6

    # Handle timezone-aware timestamps for closedat
    current_timestamp_unix = int(datetime.now().timestamp() * 1000)
    tickets_df_["ticket_closed_at_unix"] = tickets_df_["closedat"].fillna(current_timestamp_unix)

    # Merge messages with tickets based on company, phone number and timestamp ranges
    msgs_df_ = pd.merge(
        msgs_df_,
        tickets_df_[["ticket_id", "companyid", "applicantphonenumber", "ticket_created_at_unix", "ticket_closed_at_unix"]],
        left_on=["companyid", "applicantphonenumber"],
        right_on=["companyid", "applicantphonenumber"],
    )

    # Filter matches where message timestamp falls within ticket period
    mask = (msgs_df_["message_timestamp_unix"] >= msgs_df_["ticket_created_at_unix"]) & (
        msgs_df_["message_timestamp_unix"] <= msgs_df_["ticket_closed_at_unix"]
    )
    msgs_df_ = msgs_df_[mask]
    msgs_df_ = msgs_df_.drop(["message_timestamp_unix", "ticket_created_at_unix", "ticket_closed_at_unix"], axis=1)

    logger.info(f"Msgs with ticket: {msgs_df_['ticket_id'].notna().sum()}")
    logger.info(f"Msgs no ticket: {msgs_df_['ticket_id'].isna().sum()}")

    return msgs_df_


def get_time_group(seconds: float) -> str:
    """Categorize time differences into groups dynamically based on TIME_THRESHOLDS"""
    if pd.isna(seconds):
        return "Primeira mensagem"

    for threshold, label in TIME_THRESHOLDS:
        if seconds < threshold:
            return label
    return TIME_THRESHOLDS[-1][1]  # Return the last group if no threshold matches


def get_sender_type(row):
    """Determine the sender type based on message metadata."""
    if pd.notna(row["applicantname"]):
        return APPLICANT
    elif pd.notna(row["fromassistant"]) and row["fromassistant"]:
        return ASSISTANT
    elif pd.notna(row["fromlawyer"]) and row["fromlawyer"]:
        return OFFICE
    return "unknown"


def get_messages_per_chat_groups(msgs_df: pd.DataFrame) -> pd.Series:
    """Calculate distribution of messages per chat using predefined bins."""
    messages_per_chat = msgs_df.groupby("chatid").size()
    messages_binned = pd.cut(messages_per_chat, bins=MESSAGE_COUNT_BINS, labels=MESSAGE_COUNT_LABELS, right=False)
    return messages_binned.value_counts().sort_index()


def prepare_messages_data(msgs_df: pd.DataFrame) -> pd.DataFrame:
    """Prepare and transform the messages data for analysis."""
    if msgs_df is None or msgs_df.empty:
        return None

    # Drop duplicates and sort by timestamp within each chat
    msgs_df = msgs_df.drop_duplicates().sort_values(["chatid", "timestamp"]).reset_index(drop=True)

    # Calculate time since last message for each chat separately
    msgs_df["time_since_last"] = msgs_df.groupby("chatid")["timestamp"].diff()
    # Convert timedelta to seconds, handling days correctly
    msgs_df["time_since_last"] = msgs_df["time_since_last"].apply(lambda x: x.total_seconds() if pd.notna(x) else None)
    msgs_df["time_group"] = msgs_df["time_since_last"].apply(get_time_group)

    # Add sender type
    msgs_df["sender_type"] = msgs_df.apply(get_sender_type, axis=1)
    msgs_df["is_repeat_sender"] = (msgs_df.groupby("chatid")["sender_type"].shift() == msgs_df["sender_type"]).fillna(False)

    msgs_df["summary_completed"] = msgs_df["body"].str.contains(
        "Estou encaminhando seu caso para um de nossos advogados, que irá revisar tudo o que discutimos para identificar a melhor solução e entrará em contato com você o mais breve possível.",
        na=False,
    )

    aux_limit_for_audio_timestamp_df = msgs_df[msgs_df["summary_completed"] == True][["chatid", "timestamp"]].drop_duplicates(
        subset="chatid", keep="last"
    )
    aux_limit_for_audio_timestamp_df = aux_limit_for_audio_timestamp_df.rename({"timestamp": "limit_for_audio_timestamp"}, axis=1)

    msgs_df = msgs_df.merge(aux_limit_for_audio_timestamp_df, on="chatid", how="left")
    msgs_df["limit_for_audio_timestamp"] = msgs_df["limit_for_audio_timestamp"].fillna(datetime.today())

    msgs_df["has_applicant_audio_before_summary"] = False
    msgs_df.loc[
        (msgs_df["sender_type"] == APPLICANT) & (msgs_df["type"] == "audio") & (msgs_df["timestamp"] <= msgs_df["limit_for_audio_timestamp"]),
        "has_applicant_audio_before_summary",
    ] = True

    msgs_df["has_assistant_audio_before_summary"] = False
    msgs_df.loc[
        (msgs_df["sender_type"] == ASSISTANT) & (msgs_df["type"] == "audio") & (msgs_df["timestamp"] <= msgs_df["limit_for_audio_timestamp"]),
        "has_assistant_audio_before_summary",
    ] = True
    return msgs_df


def calculate_response_stats(chat_df: pd.DataFrame) -> pd.DataFrame:
    """Calculate response time statistics for each sender type"""
    return chat_df.groupby("sender_type")["time_since_last"].agg(["mean", "median", "min"])


def prepare_chats_df(msgs_df: pd.DataFrame) -> pd.DataFrame:
    """Prepare and transform the chats data for analysis."""
    # Create chats_df with aggregated metrics
    msgs_df_ = msgs_df.copy()
    msgs_df_ = msgs_df_[msgs_df_["type"] != "snippet"]
    chats_df = (
        msgs_df_.groupby("chatid")
        .agg(
            {
                "companyid": "first",
                "applicantname": "first",
                "timestamp": ["min", "max"],
                "sender_type": [
                    "count",  # Total messages
                    lambda x: (x == OFFICE).sum(),  # Office messages count
                    lambda x: x.iloc[0],  # First message sender type
                ],
                "time_since_last": ["mean", "median", "min", "max"],
                "type": [
                    lambda x: ((x == "audio") & (msgs_df_.loc[x.index, "sender_type"] == APPLICANT)).any(),  # Has audio from applicant
                    lambda x: ((x == "audio") & (msgs_df_.loc[x.index, "sender_type"] == OFFICE)).any(),  # Has audio from office
                    lambda x: ((x == "audio") & (msgs_df_.loc[x.index, "sender_type"] == ASSISTANT)).any(),  # Has audio from assistant
                    lambda x: (msgs_df_.loc[x.index, "has_applicant_audio_before_summary"] == True).any(),  # Has audio from applicant
                    lambda x: (msgs_df_.loc[x.index, "has_assistant_audio_before_summary"] == True).any(),  # Has audio from assistant
                    lambda x: (
                        ((x == "image") | (x == "photo")) & (msgs_df_.loc[x.index, "sender_type"] == APPLICANT)
                    ).any(),  # Has image from applicant
                    lambda x: (((x == "image") | (x == "photo")) & (msgs_df_.loc[x.index, "sender_type"] == OFFICE)).any(),  # Has image from office
                ],
                "summary_completed": "any",  # Whether any message has summary completed
            }
        )
        .reset_index()
    )

    # Flatten column names with clearer naming
    chats_df.columns = [
        "chatid",
        "companyid",
        "applicantname",
        "first_message_time",
        "last_message_time",
        "message_count",  # Total messages
        "office_message_count",  # Office messages
        "first_sender_type",  # Who started the chat
        "response_time_mean",
        "response_time_median",
        "response_time_min",
        "response_time_max",
        "has_applicant_audio",  # Whether applicant sent any audio
        "has_office_audio",  # Whether office sent any audio
        "has_assistant_audio",  # Whether assistant sent any audio
        "has_applicant_audio_before_summary",
        "has_assistant_audio_before_summary",
        "has_applicant_image",  # Whether applicant sent any image
        "has_office_image",  # Whether office sent any image
        "has_summary_completed",  # Whether chat has summary completed
    ]

    # Add message count group for all messages
    chats_df["message_count_group"] = pd.cut(
        chats_df["message_count"],
        bins=MESSAGE_COUNT_BINS,
        labels=MESSAGE_COUNT_LABELS,
        right=False,
    )

    # Add office message count group using same bins/labels
    chats_df["office_message_count_group"] = pd.cut(
        chats_df["office_message_count"],
        bins=OFFICE_MESSAGE_COUNT_BINS,
        labels=OFFICE_MESSAGE_COUNT_LABELS,
        right=False,
    )

    return chats_df


def prepare_tickets_df(msgs_df: pd.DataFrame, tickets_df: pd.DataFrame) -> pd.DataFrame:
    """Prepare tickets dataframe with aggregated metrics from messages and original ticket data.

    Args:
        msgs_df: DataFrame containing message data with ticket_id column
        tickets_df: Original tickets DataFrame with status and step information

    Returns:
        DataFrame with aggregated metrics per ticket
    """
    # Group messages by ticket to get aggregated metrics
    agg_tickets_df = (
        msgs_df.groupby("ticket_id")
        .agg(
            {
                "companyid": "first",
                "applicantname": "first",
                "timestamp": ["min", "max"],
                "sender_type": [
                    "count",  # Total messages
                    lambda x: (x == OFFICE).sum(),  # Office messages
                    lambda x: x.iloc[0],  # First sender
                ],
                "type": [
                    lambda x: ((x == "audio") & (msgs_df.loc[x.index, "sender_type"] == APPLICANT)).any(),  # Has audio from applicant
                    lambda x: ((x == "audio") & (msgs_df.loc[x.index, "sender_type"] == OFFICE)).any(),  # Has audio from office
                    lambda x: ((x == "audio") & (msgs_df.loc[x.index, "sender_type"] == ASSISTANT)).any(),  # Has audio from assistant
                    lambda x: (msgs_df.loc[x.index, "has_applicant_audio_before_summary"] == True).any(),  # Has audio from applicant
                    lambda x: (
                        ((x == "image") | (x == "photo")) & (msgs_df.loc[x.index, "sender_type"] == APPLICANT)
                    ).any(),  # Has image from applicant
                    lambda x: (((x == "image") | (x == "photo")) & (msgs_df.loc[x.index, "sender_type"] == OFFICE)).any(),  # Has image from office
                ],
                "summary_completed": "any",  # Whether any message has summary completed
            }
        )
        .reset_index()
    )

    # Flatten column names with clearer naming
    agg_tickets_df.columns = [
        "id",
        "companyid",
        "applicantname",
        "first_message_time",
        "last_message_time",
        "message_count",
        "office_message_count",
        "first_sender_type",
        "has_applicant_audio",
        "has_office_audio",
        "has_assistant_audio",
        "has_applicant_audio_before_summary",
        "has_applicant_image",
        "has_office_image",
        "has_summary_completed",
    ]

    # Add message count groups
    agg_tickets_df["message_count_group"] = pd.cut(
        agg_tickets_df["message_count"],
        bins=MESSAGE_COUNT_BINS,
        labels=MESSAGE_COUNT_LABELS,
        right=False,
    )

    agg_tickets_df["office_message_count_group"] = pd.cut(
        agg_tickets_df["office_message_count"],
        bins=OFFICE_MESSAGE_COUNT_BINS,
        labels=OFFICE_MESSAGE_COUNT_LABELS,
        right=False,
    )

    # Merge with original tickets data to get status and step
    tickets_df = tickets_df[["id", "status", "step", "createdat", "closedat", "companyid", "company_name"]].copy()
    final_df = pd.merge(agg_tickets_df, tickets_df, on="id", how="left")

    return final_df


if __name__ == "__main__":
    from datetime import timedelta

    end_datetime = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    start_datetime = end_datetime - timedelta(days=2)
    msgs_df = get_messages(start_datetime, end_datetime)
    msgs_df = prepare_messages_data(msgs_df)
    print(msgs_df)

    tickets_df = get_tickets_df(start_datetime, end_datetime)
    print(tickets_df)

    msgs_df = append_ticket_id_to_messages(msgs_df, tickets_df)
    print(msgs_df)

from hashlib import sha256

import pandas as pd
import plotly.express as px
import streamlit as st

from lexter_copilot.front.components.qa.msgs import ANALYTICS_HELP_MSGS
from lexter_copilot.logic.qa import dataset_preparation


def display_analytics_ui(msgs_df: pd.DataFrame, chats_df: pd.DataFrame):
    """Display analytics UI with histograms."""
    st.write("### Análise dos Chats")

    col1, col2 = st.columns(2)
    display_chats_by_day(chats_df, col1)
    display_chats_by_hour(chats_df, col2)

    col1, col2 = st.columns(2)
    display_applicant_response_time(msgs_df, col1)
    display_messages_per_chat(chats_df, col2)

    col1, col2 = st.columns(2)
    display_message_sequence(msgs_df, col1)
    display_consecutive_response_time(msgs_df, col2)

    col1, col2 = st.columns(2)
    display_audio_usage(chats_df, col1)
    display_audio_details(msgs_df, chats_df, col2)

    col1, col2 = st.columns(2)
    display_audio_a_b_teste_7_abril(chats_df, col1)
    display_audio_a_b_teste_10_abril(chats_df, col2)
    st.divider()


def display_chats_by_day(chats_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator) -> None:
    """Display bar chart showing chats per day."""
    col.write("#### Chats por Dia")
    with col.expander("ℹ️ Sobre este gráfico"):
        st.write(ANALYTICS_HELP_MSGS["chats_by_day"])

    # Group by date and summary completion status
    chats_per_day = chats_df.groupby([chats_df["first_message_time"].dt.date, chats_df["has_summary_completed"]]).size().unstack(fill_value=0)

    # Only rename columns if we have both True and False values
    if len(chats_per_day.columns) == 2:
        chats_per_day.columns = ["Sem Sumário", "Com Sumário"]
    else:
        # If only one column, determine if it's True or False and name accordingly
        col_value = chats_per_day.columns[0]
        chats_per_day.columns = ["Com Sumário" if col_value else "Sem Sumário"]

    fig = px.bar(
        chats_per_day, labels={"x": "Data", "y": "Quantidade de Chats", "variable": "Status"}, title="Distribuição de Chats por Dia", barmode="stack"
    )

    # Calculate percentages for each day
    daily_totals = chats_per_day.sum(axis=1)
    percentages = chats_per_day.div(daily_totals, axis=0) * 100

    # Add value labels for each segment showing count and percentage
    for i in range(len(chats_per_day.columns)):
        value_labels = [f"{int(val)} ({int(pct)}%)" for val, pct in zip(chats_per_day.iloc[:, i], percentages.iloc[:, i])]
        fig.update_traces(text=value_labels, textposition="inside", selector=dict(type="bar", name=chats_per_day.columns[i]))

    col.plotly_chart(fig, use_container_width=True)


def display_chats_by_hour(chats_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator) -> None:
    """Display bar chart showing chats per hour."""
    col.write("#### Chats por Hora do Dia")
    with col.expander("ℹ️ Sobre este gráfico"):
        st.write(ANALYTICS_HELP_MSGS["chats_by_hour"])

    chats_per_hour = chats_df["first_message_time"].dt.hour.value_counts().sort_index()

    total_chats = chats_per_hour.sum()
    percentages = (chats_per_hour / total_chats * 100).round(0)
    value_labels = [f"{int(val)} ({int(pct)}%)" for val, pct in zip(chats_per_hour, percentages)]

    fig = px.bar(
        x=chats_per_hour.index,
        y=chats_per_hour.values,
        labels={"x": "Hora do Dia", "y": "Quantidade de Chats"},
        title="Distribuição de Chats por Hora",
        text=value_labels,
    )
    fig.update_layout(xaxis=dict(tickmode="linear", tick0=0, dtick=1), showlegend=False)
    fig.update_traces(textposition="inside")
    col.plotly_chart(fig, use_container_width=True)


def display_applicant_response_time(msgs_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator) -> None:
    """Display bar chart showing median response times."""
    col.write("#### Tempo Mediano das Respostas do `Aplicante`")
    with col.expander("ℹ️ Sobre este gráfico"):
        st.write(ANALYTICS_HELP_MSGS["applicant_response_time"])

    applicant_df = msgs_df[msgs_df["sender_type"] == dataset_preparation.APPLICANT]
    applicant_times = applicant_df.groupby("chatid")["time_since_last"].median()
    applicant_times_groups = applicant_times.apply(dataset_preparation.get_time_group)
    applicant_times_counts = applicant_times_groups.value_counts()

    all_groups = [group for _, group in dataset_preparation.TIME_THRESHOLDS]
    applicant_times_counts = applicant_times_counts.reindex(all_groups, fill_value=0)

    total_chats = applicant_times_counts.sum()
    percentages = (applicant_times_counts / total_chats * 100).round(0)
    value_labels = [f"{int(val)} ({int(pct)}%)" for val, pct in zip(applicant_times_counts, percentages)]

    fig = px.bar(
        x=applicant_times_counts.index,
        y=applicant_times_counts.values,
        labels={"x": "Grupo de Tempo", "y": "Quantidade de Chats"},
        title="Distribuição do Tempo Mediano de Resposta dos `Aplicantes`",
        text=value_labels,
    )
    fig.update_layout(showlegend=False)
    fig.update_traces(textposition="inside")
    col.plotly_chart(fig, use_container_width=True)


def display_messages_per_chat(chats_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator) -> None:
    """Display bar chart showing message count distribution."""
    col.write("#### Distribuição da Quantidade de Mensagens por Chat")
    with col.expander("ℹ️ Sobre este gráfico"):
        st.write(ANALYTICS_HELP_MSGS["messages_per_chat"])

    # Create separate counts for chats with and without summary
    with_summary = chats_df[chats_df["has_summary_completed"]]["message_count_group"].value_counts()
    without_summary = chats_df[~chats_df["has_summary_completed"]]["message_count_group"].value_counts()

    # Create DataFrame with both counts
    summary_df = pd.DataFrame({"Sem Sumário": without_summary, "Com Sumário": with_summary}).fillna(0)

    # Sort by message count group
    summary_df = summary_df.reindex(sorted(summary_df.index))

    # Calculate percentages
    total = summary_df.sum(axis=1)
    percentages = (summary_df.div(total, axis=0) * 100).round(0)

    # Create value labels
    value_labels = {}
    for col_name in summary_df.columns:
        labels = []
        for val, pct in zip(summary_df[col_name], percentages[col_name]):
            if pd.isna(val) or pd.isna(pct):
                labels.append("0 (0%)")
            else:
                labels.append(f"{int(val)} ({int(pct)}%)")
        value_labels[col_name] = labels

    fig = px.bar(
        summary_df,
        labels={"index": "Número de Mensagens", "value": "Quantidade de Chats", "variable": "Status"},
        title="Distribuição do Número de Mensagens por Chat",
        barmode="stack",
    )

    # Add value labels for each segment
    for i, col_name in enumerate(summary_df.columns):
        fig.update_traces(text=value_labels[col_name], textposition="inside", selector=dict(type="bar", name=col_name))

    col.plotly_chart(fig, use_container_width=True)


def display_message_sequence(msgs_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator) -> None:
    """Display bar chart showing message sequence patterns."""
    col.write("#### Mensagens por Sequência e Tipo")
    with col.expander("ℹ️ Sobre este gráfico"):
        st.write(ANALYTICS_HELP_MSGS["message_sequence"])

    sequence_type = pd.DataFrame(
        {
            "sender_type": msgs_df["sender_type"],
            "sequence": msgs_df["is_repeat_sender"].map({False: "Nova Sequência", True: "Mensagem Consecutiva"}),
        }
    )
    sequence_counts = sequence_type.groupby(["sender_type", "sequence"]).size().reset_index(name="count")

    sequence_counts["sequence"] = pd.Categorical(sequence_counts["sequence"], categories=["Nova Sequência", "Mensagem Consecutiva"], ordered=True)
    sequence_counts = sequence_counts.sort_values("sequence")

    total_by_sender = sequence_counts.groupby("sender_type")["count"].transform("sum")
    sequence_counts["percentage"] = (sequence_counts["count"] / total_by_sender * 100).round(0)
    sequence_counts["label"] = sequence_counts.apply(lambda x: f"{int(x['count'])} ({int(x['percentage'])}%)", axis=1)

    fig = px.bar(
        sequence_counts,
        x="sender_type",
        y="count",
        color="sequence",
        title="Distribuição de Sequências por Tipo de Remetente",
        labels={"sender_type": "Tipo de Remetente", "count": "Quantidade de Mensagens", "sequence": "Tipo de Sequência"},
        color_discrete_sequence=["#FAD7A0", "#E67E22"],
        text="label",
    )
    fig.update_layout(showlegend=True)
    fig.update_traces(textposition="inside")
    col.plotly_chart(fig, use_container_width=True)


def display_consecutive_response_time(msgs_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator) -> None:
    """Display bar chart showing consecutive response times."""
    col.write("#### Tempos de Resposta em Mensagens Consecutivas do `Aplicante`")
    with col.expander("ℹ️ Sobre este gráfico"):
        st.write(ANALYTICS_HELP_MSGS["consecutive_response_time"])

    consecutive_applicant = msgs_df[(msgs_df["sender_type"] == dataset_preparation.APPLICANT) & (msgs_df["is_repeat_sender"] == True)]

    time_groups = consecutive_applicant["time_since_last"].apply(dataset_preparation.get_time_group)
    time_counts = time_groups.value_counts()

    all_groups = [group for _, group in dataset_preparation.TIME_THRESHOLDS]
    time_counts = time_counts.reindex(all_groups, fill_value=0)

    total_messages = time_counts.sum()
    percentages = (time_counts / total_messages * 100).astype(int)
    labels = [f"{count} ({pct}%)" for count, pct in zip(time_counts.values, percentages)]

    fig = px.bar(
        x=time_counts.index,
        y=time_counts.values,
        title="Distribuição do Tempo entre Mensagens Consecutivas do `Aplicante`",
        labels={"x": "Grupo de Tempo", "y": "Quantidade de Mensagens"},
        color_discrete_sequence=["#E67E22"],
        text=labels,
    )
    fig.update_layout(showlegend=False)
    fig.update_traces(textposition="inside")
    col.plotly_chart(fig, use_container_width=True)

    col.info(f"{len(consecutive_applicant)} msgs consecutivas de `Aplicantes` | Mediana: {consecutive_applicant['time_since_last'].median():.1f}s")


def display_audio_usage(chats_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator) -> None:
    """Display audio usage metrics."""
    col.write("#### Uso de Áudio pelos `Aplicantes`")
    with col.expander("ℹ️ Sobre estas métricas"):
        st.write(ANALYTICS_HELP_MSGS["audio_usage"])
    # Group by audio usage and summary completion
    audio_summary_counts = chats_df.groupby(["has_applicant_audio", "has_summary_completed"]).size().unstack(fill_value=0)

    # Prepare data
    data = []
    for has_audio in [False, True]:
        if has_audio in audio_summary_counts.index:
            row = audio_summary_counts.loc[has_audio]
            total = row.sum()
            data.append(
                {
                    "Audio": "Sem Áudio" if not has_audio else "Com Áudio",
                    "Sem Sumário": row.get(False, 0),  # Use get() with default 0
                    "Com Sumário": row.get(True, 0),  # Use get() with default 0
                    "Total": total,
                }
            )

    df = pd.DataFrame(data)

    # Calculate percentages for labels
    df["Sem Sumário %"] = df.apply(lambda x: f"{int(x['Sem Sumário'])} ({int(x['Sem Sumário']/x['Total']*100)}%)", axis=1)
    df["Com Sumário %"] = df.apply(lambda x: f"{int(x['Com Sumário'])} ({int(x['Com Sumário']/x['Total']*100)}%)", axis=1)

    fig = px.bar(
        df,
        x="Audio",
        y=["Sem Sumário", "Com Sumário"],
        title="Distribuição de Chats por Uso de Áudio e Status do Sumário",
        labels={"value": "Quantidade de Chats", "variable": "Status"},
        barmode="stack",
    )

    # Add text labels for each bar segment
    fig.update_traces(text=df["Sem Sumário %"].tolist(), textposition="inside", selector=dict(name="Sem Sumário"))
    fig.update_traces(text=df["Com Sumário %"].tolist(), textposition="inside", selector=dict(name="Com Sumário"))

    fig.update_layout(showlegend=True)
    col.plotly_chart(fig, use_container_width=True)


def display_audio_details(
    msgs_df: pd.DataFrame,
    chats_df: pd.DataFrame,
    col: st.delta_generator.DeltaGenerator,
) -> None:
    """Display detailed audio message stats."""
    col.write("#### Detalhamento das Mensagens de Áudio dos `Aplicantes`")
    with col.expander("ℹ️ Sobre estas métricas"):
        st.write(ANALYTICS_HELP_MSGS["audio_details"])

    applicant_msgs = msgs_df[msgs_df["sender_type"] == dataset_preparation.APPLICANT]
    total_messages = len(applicant_msgs)
    audio_messages = len(applicant_msgs[applicant_msgs["type"] == "audio"])
    messages_audio_percentage = (audio_messages / total_messages * 100) if total_messages > 0 else 0

    forwarded_audio = len(applicant_msgs[(applicant_msgs["type"] == "audio") & (applicant_msgs["isforwarded"] == True)])
    forwarded_percentage = (forwarded_audio / audio_messages * 100) if audio_messages > 0 else 0

    total_chats = len(chats_df["chatid"].unique())
    chats_with_audio = len(chats_df[chats_df["has_applicant_audio"]]["chatid"].unique())
    audio_percentage = (chats_with_audio / total_chats * 100) if total_chats > 0 else 0

    col.metric("Chats com Áudio", f"{chats_with_audio:,} de {total_chats:,} ({audio_percentage:.1f}%)")
    col.metric("Áudios do Total de Mensagens", f"{audio_messages:,} de {total_messages:,} ({messages_audio_percentage:.1f}%)")
    col.metric("Áudios Encaminhados", f"{forwarded_audio:,} de {audio_messages:,} ({forwarded_percentage:.1f}%)")


def test_a_b_formula(x: str):
    a_b = sha256(x.encode("utf-8")).hexdigest()
    a_b = a_b[-1]
    a = ["0", "1", "2", "3", "4", "5", "6", "7"]

    if a_b in a:
        return "RESPOSTA_AUDIO"
    else:
        return "RESPOSTA_TEXTO"


def display_audio_a_b_teste_7_abril(chats_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator) -> None:
    """Display audio usage metrics."""
    col.write("#### Uso de Áudio pelos `Aplicantes`")
    with col.expander("ℹ️ Sobre estas métricas"):
        st.write(ANALYTICS_HELP_MSGS["audio_usage"])

    chats_df = chats_df[chats_df["has_applicant_audio_before_summary"] == True]
    chats_df = chats_df[chats_df["first_message_time"] >= "2025-04-07"]
    chats_df["test_audio"] = chats_df.apply(lambda x: test_a_b_formula(x["companyid"] + x["chatid"].split("_")[1]), axis=1)
    chats_df.loc[
        (chats_df["test_audio"] == "RESPOSTA_AUDIO")
        & (chats_df["has_summary_completed"] == True)
        & (chats_df["has_assistant_audio_before_summary"] == False),
        "test_audio",
    ] = "RESPOSTA_TEXTO"

    st.dataframe(chats_df.reset_index(drop=True))

    # Group by audio usage and summary completion
    audio_summary_counts = chats_df.groupby(["test_audio", "has_summary_completed"]).size().unstack(fill_value=0)
    audio_assistant_counts = chats_df.groupby(["test_audio", "has_assistant_audio"]).size().unstack(fill_value=0)

    st.dataframe(audio_assistant_counts)

    # Prepare data
    data = []
    for test_audio in ["RESPOSTA_AUDIO", "RESPOSTA_TEXTO"]:
        if test_audio in audio_summary_counts.index:
            row = audio_summary_counts.loc[test_audio]
            total = row.sum()
            data.append(
                {
                    "Test A/B": "RESPOSTA LIA AUDIO" if test_audio == "RESPOSTA_AUDIO" else "RESPOSTA LIA TEXTO",
                    "Sem Sumário": row.get(False, 0),  # Use get() with default 0
                    "Com Sumário": row.get(True, 0),  # Use get() with default 0
                    "Total": total,
                }
            )

    df = pd.DataFrame(data)

    # Calculate percentages for labels
    df["Sem Sumário %"] = df.apply(lambda x: f"{int(x['Sem Sumário'])} ({int(x['Sem Sumário']/x['Total']*100)}%)", axis=1)
    df["Com Sumário %"] = df.apply(lambda x: f"{int(x['Com Sumário'])} ({int(x['Com Sumário']/x['Total']*100)}%)", axis=1)

    fig = px.bar(
        df,
        x="Test A/B",
        y=["Sem Sumário", "Com Sumário"],
        title="Distribuição de Chats pelo teste A/B. Primeira mensagem a partir do dia 7 de abril.",
        labels={"value": "Quantidade de Chats", "variable": "Status"},
        barmode="stack",
    )

    # Add text labels for each bar segment
    fig.update_traces(text=df["Sem Sumário %"].tolist(), textposition="inside", selector=dict(name="Sem Sumário"))
    fig.update_traces(text=df["Com Sumário %"].tolist(), textposition="inside", selector=dict(name="Com Sumário"))

    fig.update_layout(showlegend=True)
    col.plotly_chart(fig, use_container_width=True)


def display_audio_a_b_teste_10_abril(chats_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator) -> None:
    """Display audio usage metrics."""
    col.write("#### Uso de Áudio pelos `Aplicantes`")
    with col.expander("ℹ️ Sobre estas métricas"):
        st.write(ANALYTICS_HELP_MSGS["audio_usage"])

    chats_df = chats_df[chats_df["has_applicant_audio_before_summary"] == True]
    chats_df = chats_df[chats_df["first_message_time"] >= "2025-04-10"]  # Atualizar para dia 10

    chats_df["test_audio"] = chats_df.apply(lambda x: test_a_b_formula(x["companyid"] + x["chatid"].split("_")[1]), axis=1)

    # Group by audio usage and summary completion
    audio_summary_counts = chats_df.groupby(["test_audio", "has_summary_completed"]).size().unstack(fill_value=0)

    # Prepare data
    data = []
    for test_audio in ["RESPOSTA_AUDIO", "RESPOSTA_TEXTO"]:
        if test_audio in audio_summary_counts.index:
            row = audio_summary_counts.loc[test_audio]
            total = row.sum()
            data.append(
                {
                    "Test A/B": "RESPOSTA LIA AUDIO" if test_audio == "RESPOSTA_AUDIO" else "RESPOSTA LIA TEXTO",
                    "Sem Sumário": row.get(False, 0),  # Use get() with default 0
                    "Com Sumário": row.get(True, 0),  # Use get() with default 0
                    "Total": total,
                }
            )

    df = pd.DataFrame(data)

    # Calculate percentages for labels
    df["Sem Sumário %"] = df.apply(lambda x: f"{int(x['Sem Sumário'])} ({int(x['Sem Sumário']/x['Total']*100)}%)", axis=1)
    df["Com Sumário %"] = df.apply(lambda x: f"{int(x['Com Sumário'])} ({int(x['Com Sumário']/x['Total']*100)}%)", axis=1)

    fig = px.bar(
        df,
        x="Test A/B",
        y=["Sem Sumário", "Com Sumário"],
        title="Primeira mensagem a partir do dia 10 de abril. (Pós Fix Números)",
        labels={"value": "Quantidade de Chats", "variable": "Status"},
        barmode="stack",
    )

    # Add text labels for each bar segment
    fig.update_traces(text=df["Sem Sumário %"].tolist(), textposition="inside", selector=dict(name="Sem Sumário"))
    fig.update_traces(text=df["Com Sumário %"].tolist(), textposition="inside", selector=dict(name="Com Sumário"))

    fig.update_layout(showlegend=True)
    col.plotly_chart(fig, use_container_width=True)

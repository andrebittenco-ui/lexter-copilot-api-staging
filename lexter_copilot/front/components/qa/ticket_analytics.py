import pandas as pd
import plotly.express as px
import streamlit as st

from lexter_copilot.front.components.qa.msgs import TICKET_ANALYTICS_HELP_MSGS
from lexter_copilot.logic.qa import dataset_preparation

# Constants for ticket steps and their colors
TICKET_STEPS = {
    "TICKET_STARTED": "#D3D3D3",  # Light gray - neutral
    "LAWYER_INVOKED_BY_APPLICANT": "#FFB3B3",  # Light red
    "EXCEEDED_PROGRESS_LIMIT": "#FF8080",  # Medium light red
    "TICKET_FAILED": "#FF4D4D",  # Darker light red
    "SUMMARY_GENERATED": "#008000",  # Dark green - success
}


def display_analytics_ui(msgs_df: pd.DataFrame, tickets_df: pd.DataFrame):
    """Display analytics UI with histograms."""
    st.write("### Análise dos Tickets")

    col1, col2 = st.columns(2)
    display_tickets_by_day(tickets_df, col1)
    display_tickets_by_hour(tickets_df, col2)

    col1, col2 = st.columns(2)
    display_applicant_response_time(msgs_df, col1)
    display_messages_per_ticket(msgs_df, tickets_df, col2)

    col1, col2 = st.columns(2)
    display_message_sequence(msgs_df, col1)
    display_consecutive_response_time(msgs_df, col2)

    col1, col2 = st.columns(2)
    display_audio_usage(msgs_df, tickets_df, col1)
    display_audio_details(msgs_df, tickets_df, col2)

    st.divider()


def display_tickets_by_day(tickets_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator) -> None:
    """Display bar chart showing tickets per day."""
    col.write("#### Tickets por Dia")
    with col.expander("ℹ️ Sobre este gráfico"):
        st.write(TICKET_ANALYTICS_HELP_MSGS["tickets_by_day"])
    # Create tabs for status and step views
    step_tab, status_tab = col.tabs(["Por Step", "Por Status"])

    with step_tab:
        # Group by date and step, ensuring consistent step order
        tickets_per_day_step = tickets_df.groupby([tickets_df["createdat"].dt.date, tickets_df["step"]]).size().unstack(fill_value=0)

        # Reorder columns based on TICKET_STEPS order
        ordered_steps = [step for step in TICKET_STEPS.keys() if step in tickets_per_day_step.columns]
        other_steps = [step for step in tickets_per_day_step.columns if step not in TICKET_STEPS]
        ordered_columns = ordered_steps + other_steps
        tickets_per_day_step = tickets_per_day_step[ordered_columns]

        # Create color map including random colors for steps not in TICKET_STEPS
        color_map = TICKET_STEPS.copy()
        import random

        for step in other_steps:
            color = f"#{random.randint(0, 0xFFFFFF):06x}"
            color_map[step] = color

        fig_step = px.bar(
            tickets_per_day_step,
            labels={"x": "Data", "y": "Quantidade de Tickets", "variable": "Step"},
            title="Distribuição de Tickets por Dia e Step",
            barmode="stack",
            color_discrete_map=color_map,
        )

        # Calculate percentages for each day
        daily_totals_step = tickets_per_day_step.sum(axis=1)
        percentages_step = tickets_per_day_step.div(daily_totals_step, axis=0) * 100

        # Add value labels for each segment showing count and percentage
        for i in range(len(tickets_per_day_step.columns)):
            value_labels = [f"{int(val)} ({int(pct)}%)" for val, pct in zip(tickets_per_day_step.iloc[:, i], percentages_step.iloc[:, i])]
            fig_step.update_traces(text=value_labels, textposition="inside", selector=dict(type="bar", name=tickets_per_day_step.columns[i]))

        st.plotly_chart(fig_step, use_container_width=True)

    with status_tab:
        # Group by date and status
        tickets_per_day_status = tickets_df.groupby([tickets_df["createdat"].dt.date, tickets_df["status"]]).size().unstack(fill_value=0)

        fig_status = px.bar(
            tickets_per_day_status,
            labels={"x": "Data", "y": "Quantidade de Tickets", "variable": "Status"},
            title="Distribuição de Tickets por Dia e Status",
            barmode="stack",
        )

        # Calculate percentages for each day
        daily_totals_status = tickets_per_day_status.sum(axis=1)
        percentages_status = tickets_per_day_status.div(daily_totals_status, axis=0) * 100

        # Add value labels for each segment showing count and percentage
        for i in range(len(tickets_per_day_status.columns)):
            value_labels = [f"{int(val)} ({int(pct)}%)" for val, pct in zip(tickets_per_day_status.iloc[:, i], percentages_status.iloc[:, i])]
            fig_status.update_traces(text=value_labels, textposition="inside", selector=dict(type="bar", name=tickets_per_day_status.columns[i]))

        st.plotly_chart(fig_status, use_container_width=True)


def display_tickets_by_hour(tickets_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator) -> None:
    """Display bar chart showing tickets per hour."""
    col.write("#### Tickets por Hora do Dia")
    with col.expander("ℹ️ Sobre este gráfico"):
        st.write(TICKET_ANALYTICS_HELP_MSGS["tickets_by_hour"])

    tickets_per_hour = tickets_df["createdat"].dt.hour.value_counts().sort_index()

    total_tickets = tickets_per_hour.sum()
    percentages = (tickets_per_hour / total_tickets * 100).round(0)
    value_labels = [f"{int(val)} ({int(pct)}%)" for val, pct in zip(tickets_per_hour, percentages)]

    fig = px.bar(
        x=tickets_per_hour.index,
        y=tickets_per_hour.values,
        labels={"x": "Hora do Dia", "y": "Quantidade de Tickets"},
        title="Distribuição de Tickets por Hora",
        text=value_labels,
    )
    fig.update_layout(xaxis=dict(tickmode="linear", tick0=0, dtick=1), showlegend=False)
    fig.update_traces(textposition="inside")
    col.plotly_chart(fig, use_container_width=True)


def display_applicant_response_time(msgs_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator) -> None:
    """Display bar chart showing median response times."""
    col.write("#### Tempo Mediano das Respostas do `Aplicante`")
    with col.expander("ℹ️ Sobre este gráfico"):
        st.write(TICKET_ANALYTICS_HELP_MSGS["applicant_response_time"])

    applicant_df = msgs_df[msgs_df["sender_type"] == dataset_preparation.APPLICANT]
    applicant_times = applicant_df.groupby("ticket_id")["time_since_last"].median()
    applicant_times_groups = applicant_times.apply(dataset_preparation.get_time_group)
    applicant_times_counts = applicant_times_groups.value_counts()

    all_groups = [group for _, group in dataset_preparation.TIME_THRESHOLDS]
    applicant_times_counts = applicant_times_counts.reindex(all_groups, fill_value=0)

    total_tickets = applicant_times_counts.sum()
    percentages = (applicant_times_counts / total_tickets * 100).round(0)
    value_labels = [f"{int(val)} ({int(pct)}%)" for val, pct in zip(applicant_times_counts, percentages)]

    fig = px.bar(
        x=applicant_times_counts.index,
        y=applicant_times_counts.values,
        labels={"x": "Grupo de Tempo", "y": "Quantidade de Tickets"},
        title="Distribuição do Tempo Mediano de Resposta dos `Aplicantes`",
        text=value_labels,
    )
    fig.update_layout(showlegend=False)
    fig.update_traces(textposition="inside")
    col.plotly_chart(fig, use_container_width=True)


def display_messages_per_ticket(msgs_df: pd.DataFrame, tickets_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator) -> None:
    """Display bar chart showing message count distribution per ticket."""
    col.write("#### Distribuição da Quantidade de Mensagens por Ticket")
    with col.expander("ℹ️ Sobre este gráfico"):
        st.write(TICKET_ANALYTICS_HELP_MSGS["messages_per_ticket"])

    # Count messages per ticket
    messages_per_ticket = msgs_df.groupby("ticket_id").size()
    messages_binned = pd.cut(
        messages_per_ticket, bins=dataset_preparation.MESSAGE_COUNT_BINS, labels=dataset_preparation.MESSAGE_COUNT_LABELS, right=False
    )

    # Get ticket steps
    ticket_steps = tickets_df.set_index("id")["step"]

    # Create DataFrame with both counts
    step_df = pd.DataFrame({"message_group": messages_binned, "step": messages_binned.index.map(ticket_steps)})

    step_counts = step_df.groupby(["message_group", "step"], observed=True).size().unstack(fill_value=0)

    # Calculate percentages
    total = step_counts.sum(axis=1)
    percentages = (step_counts.div(total, axis=0) * 100).round(0)

    # Reorder columns based on TICKET_STEPS order
    ordered_steps = [step for step in TICKET_STEPS if step in step_counts.columns]
    step_counts = step_counts[ordered_steps]

    fig = px.bar(
        step_counts,
        labels={"index": "Número de Mensagens", "value": "Quantidade de Tickets", "variable": "Etapa"},
        title="Distribuição do Número de Mensagens por Ticket",
        barmode="stack",
        color_discrete_map=TICKET_STEPS,
    )

    # Add value labels for each segment
    for i, step in enumerate(step_counts.columns):
        value_labels = [
            f"{int(val)} ({int(pct)}%)" if not (pd.isna(val) or pd.isna(pct)) else "" for val, pct in zip(step_counts[step], percentages[step])
        ]
        fig.update_traces(text=value_labels, textposition="inside", selector=dict(type="bar", name=step))

    col.plotly_chart(fig, use_container_width=True)


def display_message_sequence(msgs_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator) -> None:
    """Display bar chart showing message sequence patterns."""
    col.write("#### Mensagens por Sequência e Tipo")
    with col.expander("ℹ️ Sobre este gráfico"):
        st.write(TICKET_ANALYTICS_HELP_MSGS["message_sequence"])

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
        st.write(TICKET_ANALYTICS_HELP_MSGS["consecutive_response_time"])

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


def display_audio_usage(msgs_df: pd.DataFrame, tickets_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator) -> None:
    """Display audio usage metrics."""
    col.write("#### Uso de Áudio pelos `Aplicantes`")
    with col.expander("ℹ️ Sobre estas métricas"):
        st.write(TICKET_ANALYTICS_HELP_MSGS["audio_usage"])

    # Get audio messages per ticket
    applicant_msgs = msgs_df[msgs_df["sender_type"] == dataset_preparation.APPLICANT]
    audio_per_ticket = applicant_msgs[applicant_msgs["type"] == "audio"].groupby("ticket_id").size()

    # Create has_audio series
    tickets_with_audio = pd.Series(False, index=tickets_df["id"])
    tickets_with_audio[audio_per_ticket.index] = True

    # Group by audio usage and ticket step
    audio_step_counts = (
        pd.DataFrame({"has_audio": tickets_with_audio, "step": tickets_df.set_index("id")["step"]})
        .groupby(["has_audio", "step"])
        .size()
        .unstack(fill_value=0)
    )

    # Create tabs
    abs_tab, pct_tab = col.tabs(["Absoluto", "Percentual"])

    with abs_tab:
        # Prepare absolute data
        data = []
        for has_audio in [False, True]:
            if has_audio in audio_step_counts.index:
                row = audio_step_counts.loc[has_audio]
                total = row.sum()
                row_data = {"Audio": "Sem Áudio" if not has_audio else "Com Áudio", "Total": total}
                for step in TICKET_STEPS.keys():
                    row_data[step] = row.get(step, 0)
                data.append(row_data)

        df = pd.DataFrame(data)

        # Calculate percentages for labels
        for step in TICKET_STEPS.keys():
            if step in df.columns:
                df[f"{step} %"] = df.apply(lambda x: f"{int(x[step])} ({int(x[step]/x['Total']*100)}%)", axis=1)

        fig = px.bar(
            df,
            x="Audio",
            y=[step for step in TICKET_STEPS.keys() if step in df.columns],
            title="Distribuição de Tickets por Uso de Áudio e Step (Absoluto)",
            labels={"value": "Quantidade de Tickets", "variable": "Step"},
            barmode="stack",
            color_discrete_map=TICKET_STEPS,
        )

        for step in TICKET_STEPS.keys():
            if step in df.columns:
                fig.update_traces(text=df[f"{step} %"].tolist(), textposition="inside", selector=dict(name=step))

        fig.update_layout(showlegend=True)
        abs_tab.plotly_chart(fig, use_container_width=True)

    with pct_tab:
        # Prepare percentage data
        data_pct = []
        for has_audio in [False, True]:
            if has_audio in audio_step_counts.index:
                row = audio_step_counts.loc[has_audio]
                total = row.sum()
                row_data = {"Audio": "Sem Áudio" if not has_audio else "Com Áudio", "Total": total}
                for step in TICKET_STEPS.keys():
                    row_data[step] = (row.get(step, 0) / total * 100) if total > 0 else 0
                data_pct.append(row_data)

        df_pct = pd.DataFrame(data_pct)

        # Calculate labels with percentages
        for step in TICKET_STEPS.keys():
            if step in df_pct.columns:
                df_pct[f"{step} %"] = df_pct.apply(lambda x: f"{int(x[step])}%", axis=1)

        fig_pct = px.bar(
            df_pct,
            x="Audio",
            y=[step for step in TICKET_STEPS.keys() if step in df_pct.columns],
            title="Distribuição de Tickets por Uso de Áudio e Step (%)",
            labels={"value": "Porcentagem de Tickets", "variable": "Step"},
            barmode="stack",
            color_discrete_map=TICKET_STEPS,
        )

        for step in TICKET_STEPS.keys():
            if step in df_pct.columns:
                fig_pct.update_traces(text=df_pct[f"{step} %"].tolist(), textposition="inside", selector=dict(name=step))

        fig_pct.update_layout(showlegend=True)
        pct_tab.plotly_chart(fig_pct, use_container_width=True)


def display_audio_details(
    msgs_df: pd.DataFrame,
    tickets_df: pd.DataFrame,
    col: st.delta_generator.DeltaGenerator,
) -> None:
    """Display detailed audio message stats."""
    col.write("#### Detalhamento das Mensagens de Áudio dos `Aplicantes`")
    with col.expander("ℹ️ Sobre estas métricas"):
        st.write(TICKET_ANALYTICS_HELP_MSGS["audio_details"])

    applicant_msgs = msgs_df[msgs_df["sender_type"] == dataset_preparation.APPLICANT]
    total_messages = len(applicant_msgs)
    audio_messages = len(applicant_msgs[applicant_msgs["type"] == "audio"])
    messages_audio_percentage = (audio_messages / total_messages * 100) if total_messages > 0 else 0

    forwarded_audio = len(applicant_msgs[(applicant_msgs["type"] == "audio") & (applicant_msgs["isforwarded"] == True)])
    forwarded_percentage = (forwarded_audio / audio_messages * 100) if audio_messages > 0 else 0

    total_tickets = len(tickets_df)
    tickets_with_audio = len(applicant_msgs[applicant_msgs["type"] == "audio"]["ticket_id"].unique())
    audio_percentage = (tickets_with_audio / total_tickets * 100) if total_tickets > 0 else 0

    col.metric("Tickets com Áudio", f"{tickets_with_audio:,} de {total_tickets:,} ({audio_percentage:.1f}%)")
    col.metric("Áudios do Total de Mensagens", f"{audio_messages:,} de {total_messages:,} ({messages_audio_percentage:.1f}%)")
    col.metric("Áudios Encaminhados", f"{forwarded_audio:,} de {audio_messages:,} ({forwarded_percentage:.1f}%)")

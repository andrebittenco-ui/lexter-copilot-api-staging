from textwrap import dedent
from typing import Any, Dict

import numpy as np
import pandas as pd
from langchain.prompts import PromptTemplate
from langchain.schema import HumanMessage, SystemMessage

from lexter_copilot.core.external_services import gpt_4o_model

df = pd.read_csv("/workspaces/lexter-copilot-api/assets/fenalaw-messages.csv")

# Move transcription to body
df["body"] = df["body"].fillna(df["transcription"])
df.dropna(subset=["body"], inplace=True)  # Drop the rows with no body

# Chat Duration
df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
df["duration"] = df.groupby("chatId")["timestamp"].transform(lambda x: x.max() - x.min())
df["duration"].mean(), df["duration"].max(), df["duration"].min()
df["duration"].describe(np.arange(0, 1, 0.05))


def prepare_extra_body(trace_id: str, session_id: str, trace_user_id: str, gen_name: str, trace_name: str) -> Dict[str, Any]:
    metadata_dict = {
        "tags": ["fenalaw-analysis", "lexter-copilot-api"],
        "trace_id": trace_id,
        "session_id": session_id,
        "trace_user_id": trace_user_id,
        "generation_name": gen_name,
        "trace_name": trace_name,
    }
    return {"metadata": metadata_dict}


prompt_template = PromptTemplate(
    template=dedent(
        """
        Você é uma API de assistente jurídico. Seu objetivo é analisar
        mensagens de texto de um chat entre uma IA e um cliente.
        Classifique cada grupo de mensagens com relação ao motivo para o término da conversa.
        Use os seguintes rótulos:

            - ASISTENTE-PAROU
            - CLIENTE-PAROU
            - CONVERSA-SUCESSO
            - PROBLEMA-TECNICO
            - OUTRO-MOTIVO
        ---
        Retorne APENAS o rótulo para o término da conversa.
    """
    )
)

system_message = SystemMessage(content=prompt_template.format())

for chat_id, group in df.sort_values("timestamp").groupby("chatId"):
    messages = [HumanMessage(content=msg) for msg in group["body"]]
    messages.insert(0, system_message)
    response = gpt_4o_model.invoke(
        messages,
        prepare_extra_body(
            trace_id=chat_id,
            session_id=group["lawyerId"].iloc[0],
            trace_user_id="RFFF",
            gen_name="chat_analysis",
            trace_name="chat_termination_reason",
        ),
    )
    # print(f"Chat ID: {chat_id}, Response: {response.content}, Final Message: {messages[-1].content}")
    df.loc[df["chatId"] == chat_id, "classification"] = response.content


df["classification"] = df["classification"].str.replace(r"[-.]", "", regex=True)
df["classification"] = df["classification"].str.replace(
    "\n\nExplicação: A conversa foi concluída com o assistente informando que o caso foi encaminhado para o advogado e que ele entrará em contato em breve",
    "",
)
df["classification"] = df["classification"].str.strip()

df.classification.value_counts()


# df.to_csv("fenalaw-messages-classified.csv")
df = pd.read_csv("fenalaw-messages-classified.csv")

print(df[df.classification == "Houve um problema"].groupby("chatId")["body"].apply(lambda x: " ".join(x)).iloc[0])
print(df[df.classification == "Assistente parou de responder"].groupby("chatId")["body"].apply(lambda x: " ".join(x)).iloc[0])
df.groupby("chatId")["classification"].apply(lambda x: x.value_counts().index[0]).value_counts()

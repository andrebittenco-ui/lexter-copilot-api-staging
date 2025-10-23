import json
import multiprocessing as mp

import pandas as pd

from lexter_copilot.agents.communication.laas_whatsapp_internal.v1 import Agent as WhatsappAgent
from lexter_copilot.schemas.skills import ProcessSkillInput


def predict(payload):
    from tests import samples as smp

    agent = WhatsappAgent()
    header_args = smp.HEADER_ARGS

    input = ProcessSkillInput(
        skill_id="whatsapp_chat",
        payload=payload.model_dump(),
        header_args=header_args,
    )

    predict = agent.skill_predict(input)

    if predict.payload["subagent_name"] == "Question Asker":
        Y_hat_agent = "Question Asker"

        return Y_hat_agent, Y_hat_agent

    elif predict.payload["action"].id == "INVOKE_LAWYER":
        Y_hat_agent = predict.payload["action"].id
        Y_hat_action = predict.payload["action"].reason

        return Y_hat_agent, Y_hat_action

    else:
        Y_hat_agent = predict.payload["action"].id
        return Y_hat_agent, Y_hat_agent


def create_payload(m):
    default_payload = {
        "chat_history": '["{\\"from\\":\\"client\\",\\"isForwarded\\":false,\\"body\\":\\"FIRST_MESSAGE\\",\\"type\\":\\"text\\"}","{\\"from\\":\\"assistant\\",\\"isForwarded\\":false,\\"body\\":\\"Olá, sou o Assistente Digital do escritório de advocacia. Para começar, por favor, me informe seu nome e a cidade onde você está.\\",\\"type\\":\\"text\\"}","{\\"from\\":\\"client\\",\\"isForwarded\\":false,\\"body\\":\\"SECOND_MESSAGE\\",\\"type\\":\\"text\\"}"]',
        "subagent_name": "Triage Agent",
    }

    m = m.split("|")

    default_payload["chat_history"] = default_payload["chat_history"].replace("FIRST_MESSAGE", m[0].strip())
    default_payload["chat_history"] = default_payload["chat_history"].replace("SECOND_MESSAGE", m[1].strip())

    return default_payload


### Administrativo

with open("lexter_copilot/agents/communication/whatsapp/analysis/triage_quality/administrativo.json") as f:
    administrativo = json.load(f)

df_adm = pd.DataFrame(administrativo)

df_adm["payload"] = df_adm["mensagem"].apply(lambda x: create_payload(x))
df_adm["Y_agent"] = "INVOKE_LAWYER"
df_adm["Y_action"] = "TRANSFER_ADMINISTRATIVE_SECTOR"

### financeiro

with open("lexter_copilot/agents/communication/whatsapp/analysis/triage_quality/financeiro.json") as f:
    financeiro = json.load(f)

df_f = pd.DataFrame(financeiro)

df_f["payload"] = df_f["mensagem"].apply(lambda x: create_payload(x))
df_f["Y_agent"] = "INVOKE_LAWYER"
df_f["Y_action"] = "TRANSFER_FINANCIAL_SECTOR"

### Casos em andamento

with open("lexter_copilot/agents/communication/whatsapp/analysis/triage_quality/processos_andamento.json") as f:
    andamento = json.load(f)

df_a = pd.DataFrame(andamento)

df_a["payload"] = df_a["mensagem"].apply(lambda x: create_payload(x))
df_a["Y_agent"] = "INVOKE_LAWYER"
df_a["Y_action"] = "TRANSFER_LEGAL_SECTOR"


### Case

with open("lexter_copilot/agents/communication/whatsapp/analysis/triage_quality/casos_juridicos.json") as f:
    cases = json.load(f)

df = pd.DataFrame(cases)

df["payload"] = df["mensagem"].apply(lambda x: create_payload(x))
df["Y_agent"] = "Question Asker"
df["Y_action"] = "Question Asker"

# Final df

df = pd.concat([df, df_f, df_adm, df_a]).reset_index(drop=True)

if __name__ == "__main__":
    with mp.Pool(processes=8) as pool:
        results = pool.map(predict, df["payload"])

    print("Processamento pronto")
    df["Y_hat_agent"] = [i[0] for i in results]
    df["Y_hat_action"] = [i[1] for i in results]

    print("Salvando")
    df.to_csv("lexter_copilot/agents/communication/whatsapp/analysis/triage_quality/df.csv", index=False)

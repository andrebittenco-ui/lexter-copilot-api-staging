import json
import uuid
from datetime import datetime

import pandas as pd
from joblib import Parallel, delayed

import lexter_copilot.agents.communication.whatsapp.v5 as WhatsAppV5
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.skills import ProcessSkillInput

header_args = HeaderArgs.model_validate(
    {
        "x-user-id": "test-user_id",
        "x-company-id": "6716d7fd0af2dae4d1e60511",
        "x-session-id": "5521979151009",
        "x-request-id": f"test-request_id-{uuid.uuid4().hex}",
        "x-platform": "test-platform",
        "x-company-product": "test-product",
        "x-device": "test-device",
        "x-source": "test-source",
        "x-ticket-id": "placeholder",
    }
)

path = "lexter_copilot/analytics/triage_quality/"
with open(path + "new_cases.json", "r") as file:
    # Write the JSON array to the file
    new_cases_json = json.load(file)

with open(path + "lawyer.json", "r") as file:
    # Write the JSON array to the file
    lawyer_json = json.load(file)

with open(path + "others.json", "r") as file:
    # Write the JSON array to the file
    others_json = json.load(file)

with open(path + "process.json", "r") as file:
    # Write the JSON array to the file
    process_json = json.load(file)


def transform_data(chat_json, y_subagent_name, header_args):
    new_list = []

    header_args.ticket_id = f"test-ticket_id-{uuid.uuid4().hex}"
    for chat in chat_json:
        chat_aux = [json.dumps(i) for i in chat]
        agent_input = {"subagent_name": "Front Desk", "chat_history": json.dumps(chat_aux)}
        output = ProcessSkillInput(
            skill_id="whatsapp_chat",
            payload=agent_input,
            header_args=header_args,
        )

        dataset = {"X": output, "y": y_subagent_name}
        new_list.append(dataset)

    return new_list


new_cases_json = transform_data(new_cases_json, "Question Asker", header_args)
process_json = transform_data(process_json, "Show Cases", header_args)
lawyer_json = transform_data(lawyer_json, "Other Triage", header_args)
others_json = transform_data(others_json, "Other Triage", header_args)

data_list = new_cases_json
data_list.extend(process_json)
data_list.extend(lawyer_json)
data_list.extend(others_json)


def predict_y_hat(data):
    chat = data["X"]
    model = WhatsAppV5.Agent()
    result = model.skill_predict(chat)
    y_hat = result.payload["subagent_name"]
    return y_hat


results = Parallel(n_jobs=8)(delayed(predict_y_hat)(i) for i in data_list)

# Salvar resultado

final_df = pd.DataFrame(data_list)
final_df["y_hat"] = results

final_df.to_csv(f"{path}/results/result_df{str(datetime.now().date())}.csv")

# Calcular métrica

metric = round(pd.crosstab(final_df["y"], final_df["y_hat"], normalize="index"), 3) * 100

# Guarda métrica no markdown

with open(path + "metric.md", "r") as file:
    # Write the JSON array to the file
    lines = file.readlines()

lines.append("\n\n")
lines.append(f"Métrica calculada no dia {str(datetime.now().date())}")
lines.append("\n")
lines.append(metric.to_markdown())

with open(path + "metric.md", "w") as file:
    for line in lines:
        file.write(line)  # Adding blockquote formatting

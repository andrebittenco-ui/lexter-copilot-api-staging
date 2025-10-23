from joblib import Parallel, delayed

# from lexter_copilot.agents.litigation.required_documents.v1 import Agent
from lexter_copilot.agents.litigation.required_documents.v2 import Agent
from lexter_copilot.schemas.skills import ProcessSkillInput
from tests import samples as smp

with open("lexter_copilot/analytics/skill_require_documents/resumo_juridico.txt", "r") as file:
    txt = file.readlines()

df = []
df.extend(txt[:30])
df.extend(txt[-15:])


def predict(case):
    agent = Agent()

    payload = {
        "case_breakdown": case,
    }

    header_args = smp.HEADER_ARGS
    input_ = ProcessSkillInput(
        skill_id="required_documents",
        payload=payload,
        header_args=header_args,
    )

    output = agent.skill_predict(input_)
    return output.payload["list_documents"]


results = Parallel(n_jobs=8)(delayed(predict)(i) for i in df)


with open("lexter_copilot/analytics/skill_require_documents/" + "results.md", "w") as file:
    for resumo, result in zip(df, results):
        file.write("\n\n## Resumo: \n\n")
        file.write(resumo.replace('"', "").replace("\\n", "\n"))
        file.write("\n\n## Resultado do resumo: \n\n")
        file.write(result)

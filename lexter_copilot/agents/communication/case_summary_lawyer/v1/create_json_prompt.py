from lexter_copilot.core.settings import AGENTS_BASE_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = "gpt-4o"

CASE_SUMMARY_AGENT = {
    "name": "case_summary_agent",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt4,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=120,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{summary_text}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                Você é um advogado experiente.
                Você receberá o contexto de um caso de um cliente.
                Seu trabalho é identificar as partes do caso.
                Descrever os fatos.
                Liste as documentações e provas apresentadas. Caso não apresentem nenhuma, falar que não foi apresetando.
                Liste as questões jurídicas que o caso apresenta.
                Se baseie somente na conversa com o usuário.

                O texto deve vir na seguinte formatação:

                **Resumo Jurídico**

                **1. Identificação das Partes**
                - bullet points

                **2. Fatos**
                - Texto corrido

                **3. Documentação e provas**
                - bullet points

                **4. Questões Jurídicas**
                - bullet points

                Não faça preâmbulo.
        """,
        },
        {
            "role": "user",
            "content": """Este é o resumo do caso:```{{summary_text}}```""",
        },
    ],
}

CASE_SUMMARY_EXPERT_AGENT = {
    "name": "case_summary_expert_agent",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt4,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=120,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{case_summary}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                Você é um advogado experiente e está auxiliando outro advogado menos experiente.
                Você receberá o conteúdo de um resumo de um caso Jurídico.
                Seu trabalho para auxilir esse advogado é:

                Recomendar próximos passos para aumentar a chance do advogado ganhar o caso.
                Concluir e fundamentar a sua opinião dos desafios e facilidades desse caso.
                Sua opinião tem que ser extensa e profunda, mas somente baseado nos fatos apresentados.
                Não fale sobre as chances de perder ou ganhar o caso, não faça juizo de valor.

                O texto deve vir na seguinte formatação:

                **5. Recomendações**
                - bullet points

                **6. Conclusão**
                - Texto corrido

                Não faça preâmbulo.
        """,
        },
        {
            "role": "user",
            "content": """Este é o resumo do caso:```{{case_summary}}```""",
        },
    ],
}

final_json = {
    "CASE_SUMMARY_AGENT": CASE_SUMMARY_AGENT,
    "CASE_SUMMARY_EXPERT_AGENT": CASE_SUMMARY_EXPERT_AGENT,
}

AGENT_PROMPTS_FPATH = AGENTS_BASE_DIR / "communication/case_summary_lawyer/v1/prompts.json"
save_json(final_json, AGENT_PROMPTS_FPATH, indent=2)

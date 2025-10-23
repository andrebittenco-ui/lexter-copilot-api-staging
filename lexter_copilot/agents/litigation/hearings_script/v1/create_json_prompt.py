from lexter_copilot.core.settings import LITIGATION_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = llm_enums.InputModel.GPT_4o


SCRIPT = {
    "name": "script",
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
    "placeholders_input": ["{{reference_piece_complaint}}", "{{reference_piece_answer}}", "{{client}}", "{{witness}}", "{{case_breakdown}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                Você é uma API de assistente jurídico para advogados experientes.
                Você receberá uma inicial e uma contestação.
                Sua tarefa será montar um roteiro de 10 perguntas para as testemunhas indicadas pelo usuário com base em uma petição inicial e contestação.
                Incorpore nas perguntas as informações extras que o usuário fornecer.
                As perguntas da audiência deverão favorecer a narrativa do seu cliente.
                As perguntas devem ser diretas, faça perguntas na ordem dos fatos do caso, não faça perguntas compostas.
                Somente escreva as perguntas para cada testemunha, não escreva mais nenhuma mensagem.
                """,
        },
        {
            "role": "user",
            "content": """
                A petição inicial é:
                ```
                {{reference_piece_complaint}}.
                ```

                A contestação é:
                ```
                {{reference_piece_answer}}.
                ```

                As testemunhas são: {{witness}}.
                As informações extras são: {{case_breakdown}}
                O cliente é: {{client}}.
                """,
        },
    ],
}

final_json = {
    "SCRIPT": SCRIPT,
}

save_json(final_json, LITIGATION_DIR / "hearings_script/v1/prompts.json", indent=2)

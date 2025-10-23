from lexter_copilot.core.settings import ADVISORY_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = llm_enums.InputModel.GPT_4o

LIST_SECTIONS = {
    "name": "list_sections",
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
    "placeholders_input": ["{{contract_micro_type}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                Você é uma API de assistente jurídico para advogados experientes.
                Liste somente os nomes das cláusulas para a criação de um contrato que será definido pelo usuário.
                Retorne só a lista que foi pedida, cada linha tem que conter uma cláusula.
                Sempre comece com '1. Qualificação das Partes.""",
        },
        {
            "role": "user",
            "content": """Tipo do contrato: '{{contract_micro_type}}'.""",
        },
    ],
}

STRATEGY = {
    "name": "strategy",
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
    "placeholders_input": ["{{case_breakdown}}", "{{contract_micro_type}}", "{{party_1}}", "{{party_2}}", "{{list_sections}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                Você é uma API de assistente jurídico para advogados experientes.
                Você receberá um tipo de contrato, uma lista de claúsulas de um contrato, uma descrição do caso e quem são as partes envolvidas.
                Sua função é detalhar o que cada cláusula tem que conter.
                Respeite a numeração da lista de claúsulas de contrato.
                Caso existe uma claúsula de Disposições Gerais, ressaltar que ela não deve incluir a claúsula de Foro""",
        },
        {
            "role": "user",
            "content": """O caso fornecido é o seguinte: \n\n'{{case_breakdown}}'.""",
        },
        {
            "role": "assistant",
            "content": """
                    Caso recebido, quem são as partes?
                    """,
        },
        {
            "role": "user",
            "content": """
                    As partes são "{{party_1}}" e "{{party_2}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Partes recebidas, qual é o contrato solicitado?
                    """,
        },
        {
            "role": "user",
            "content": """
                    O contrato solicitado é "{{contract_micro_type}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Qual é a lista das cláusulas?
                    """,
        },
        {
            "role": "user",
            "content": """
                    "{{list_sections}}"
                    """,
        },
    ],
}

RECITALS = {
    "name": "recitals",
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
    "placeholders_input": ["{{case_breakdown}}", "{{contract_micro_type}}", "{{party_1}}", "{{party_2}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                Você é uma API de assistente jurídico para advogados experientes.
                Você irá receber uma solicitação de redigir um contrato.
                Seu objetvivo será escrever um contrato que possua o seguinte capítulo: Qualificação das partes.
                Elabore a cláusula de qualificação de forma a abranger todos as informações necessárias para a qualificação de um contrato.
                Caso não haja o input necessário para elaborar algum desses capítulos, você deverá escrever um texto genérico.
                Respeite todas às formalidades exigidas pelo direito brasileiro.
                Escreva apenas o capítulo requisitado.
                Escreva este capítulo em apenas uma cláusula contratual.
                Escreva o título do contrato.

                Exemplo de resposta esperada:

                "CONTRATO DE PRESTAÇÃO DE SERVIÇO DE CONSULTORIA\n
                EMPRESA AB S.A., com sede na cidade X, Estado Y, endereço, CEP:, inscrita no CNPJ sob o número H, representado neste instrumento na forma de seu estado social, doravante designada simplesmente ("CONTRATANTE");\n
                EMPRESA CD S.A., com sede na cidade XX, Estado YY, endereço, CEP:, inscrita no CNPJ sob o número J, representado neste instrumento na forma de seu estado social, doravante designada simplesmente ("CONTRATADA");""",
        },
        {
            "role": "user",
            "content": """O caso fornecido é o seguinte: \n\n'{{case_breakdown}}'.""",
        },
        {
            "role": "assistant",
            "content": """
                    Caso recebido, quem são as partes?
                    """,
        },
        {
            "role": "user",
            "content": """
                    As partes são "{{party_1}}" e "{{party_2}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Partes recebidas, qual é o contrato solicitado?
                    """,
        },
        {
            "role": "user",
            "content": """
                    O contrato solicitado é "{{contract_micro_type}}"
                    """,
        },
    ],
}

SECTIONS = {
    "name": "sections",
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
    "placeholders_input": [
        "{{contract}}",
        "{{section}}",
        "{{contract_micro_type}}",
        "{{party_1}}",
        "{{party_2}}",
        "{{strategy}}",
    ],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                Você é uma API de assistente jurídico para advogados experientes.
                Você irá receber uma solicitação de redigir um contrato.
                Seu objetvivo será escrever um contrato que possua o seguinte capítulo: {{section}}.
                O título também deve conter numeração e não deve ficar duplicado.
                Elabore a cláusula de forma a abranger todos as informações necessárias.
                Caso não haja o input necessário para elaborar algum desses capítulos, você deverá escrever um texto genérico.
                Respeite todas às formalidades exigidas pelo direito brasileiro.
                Escreva apenas o capítulo requisitado.
                Escreva este capítulo em apenas uma cláusula contratual.
                Não repita cláusulas previamente escritas.
                Não faça assinaturas.""",
        },
        {
            "role": "user",
            "content": """
                    As partes são "{{party_1}}" e "{{party_2}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Partes recebidas, qual é o contrato solicitado?
                    """,
        },
        {
            "role": "user",
            "content": """
                    O contrato solicitado é "{{contract_micro_type}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    O que já foi escrito no contrato?
                    """,
        },
        {
            "role": "user",
            "content": """
                    "{{contract}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Siga essa estratégia para o capítulo que for escrever:
                    """,
        },
        {
            "role": "user",
            "content": """
                    "{{strategy}}"
                    """,
        },
    ],
}

final_json = {
    "LIST_SECTIONS": LIST_SECTIONS,
    "STRATEGY": STRATEGY,
    "RECITALS": RECITALS,
    "SECTIONS": SECTIONS,
}


save_json(final_json, ADVISORY_DIR / "create_contracts/v2/prompts.json", indent=2)

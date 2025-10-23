import json

from lexter_copilot.external_services.clients import load_balancer_stf_cliente
from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

# Novos casos

system_prompt = """Você vai precisar simular 10 conversas entre um advogado e um cliente.
As regras são as seguintes:

O cliente sempre vai começar o conversa, as vezes com uma saudação. As vezes já explicando o motivo do contato.
A primeira mensagem do Advogado ele irá falar o nome dele, do escritório e perguntar como pode ajudar.
Caso o cliente ainda não tenha falado motivo do contato, ele responde com o motivo.
Se o cliente ainda não falou o nome dele, pergunte o nome.
A conversa tem que ser curta.
A última mensagem tem que ser do cliente.
O motivo do contato precisa estar bem detalhado.
Os motivos do contato tem que estar relacionados a problemas jurídicos. Não mencione essa frase.
A conversa de encerra após saber o nome do cliente e o motivo do contato.
Não fale sobre marcar horário

Exemplo de formato em JSON:

{"conversations": [[{"from":"client","body":"Olá, tudo bem?","type":"text"}","{"from":"assistant","body":"Olá! Tudo bem, e com você? Eu sou a Lia e trabalho no escritório de advocacia Lexter e Associados. Como posso ajudar hoje?","type":"text"}], [{"from":"client","body":"Bom dia, bateram no meu carro e fugiram da cena da batida, esotu precisando de ajuda.","type":"text"}","{"from":"assistant","body":"Olá! Tudo bem, eu sou a Lia e trabalho no escritório de advocacia Lexter e Associados. É triste em ouvir isso, poderia me informar seu nome?","type":"text"}]]}

Crie as 10 conversas.
"""

list_content_new_cases = []

for i in range(10):
    chat_parameters = llm.schemas.ChatParameters(
        deploymentName=llm.schemas.enums.InputModel.GPT_4o,
        past_messages_to_include=-1,
        temperature=1,
        max_tokens=8000,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=180,
        response_format={"type": "json_object"},
        dynamic_max_tokens=False,
    )

    if list_content_new_cases:
        llm_msg = [
            llm.schemas.Message(role="system", content=system_prompt),
            llm.schemas.Message(role="user", content=f"Casos já criados: {str(list_content_new_cases)}"),
        ]
    else:
        llm_msg = [
            llm.schemas.Message(role="system", content=system_prompt),
        ]

    llm_input = llm.schemas.Input(
        external_id=get_uuid_str(),
        # **header_args_dict,
        action="Create Dataset",
        messages_list=[llm_msg],
        chat_parameters=chat_parameters,
        max_time=60,
    )

    exec_arn = llm.start_execution(load_balancer_stf_cliente, llm_input, fail_if_exists=False)
    resp = llm.wait_execution(load_balancer_stf_cliente, exec_arn)
    resp = llm.utils.get_output_message(resp)
    resp = json.loads(resp)
    list_content_new_cases.extend(resp["conversations"])

with open("lexter_copilot/analytics/triage_quality/new_cases.json", "w") as file:
    # Write the JSON array to the file
    json.dump(list_content_new_cases, file, indent=4)

# Processos

system_prompt = """Você vai precisar simular 10 conversas entre um advogado e um cliente.
As regras são as seguintes:

O cliente sempre vai começar o conversa, as vezes com uma saudação. As vezes já explicando o motivo do contato.
A primeira mensagem do Advogado ele irá falar o nome dele, do escritório e perguntar como pode ajudar.
Caso o cliente ainda não tenha falado motivo do contato, ele responde com o motivo.
Se o cliente ainda não falou o nome dele, pergunte o nome.
A conversa tem que ser curta.
A última mensagem tem que ser do cliente.
O motivo do contato precisa estar bem detalhado.
Os motivos do contato tem que estar relacionados a acompanhar um processo em andamento.
A conversa de encerra após saber o nome do cliente e o motivo do contato.
Não fale sobre marcar horário

Exemplo de formato em JSON:

{"conversations": [[{"from":"client","body":"Olá, tudo bem?","type":"text"}","{"from":"assistant","body":"Olá! Tudo bem, e com você? Eu sou a Lia e trabalho no escritório de advocacia Lexter e Associados. Como posso ajudar hoje?","type":"text"}], [{"from":"client","body":"Bom dia, bateram no meu carro e fugiram da cena da batida, esotu precisando de ajuda.","type":"text"}","{"from":"assistant","body":"Olá! Tudo bem, eu sou a Lia e trabalho no escritório de advocacia Lexter e Associados. É triste em ouvir isso, poderia me informar seu nome?","type":"text"}]]}

Crie as 10 conversas.
"""

list_content_new_cases = []

for i in range(10):
    chat_parameters = llm.schemas.ChatParameters(
        deploymentName=llm.schemas.enums.InputModel.GPT_4o,
        past_messages_to_include=-1,
        temperature=1,
        max_tokens=8000,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=180,
        response_format={"type": "json_object"},
        dynamic_max_tokens=False,
    )

    if list_content_new_cases:
        llm_msg = [
            llm.schemas.Message(role="system", content=system_prompt),
            llm.schemas.Message(role="user", content=f"Casos já criados: {str(list_content_new_cases)}"),
        ]
    else:
        llm_msg = [
            llm.schemas.Message(role="system", content=system_prompt),
        ]

    llm_input = llm.schemas.Input(
        external_id=get_uuid_str(),
        # **header_args_dict,
        action="Create Dataset",
        messages_list=[llm_msg],
        chat_parameters=chat_parameters,
        max_time=60,
    )

    exec_arn = llm.start_execution(load_balancer_stf_cliente, llm_input, fail_if_exists=False)
    resp = llm.wait_execution(load_balancer_stf_cliente, exec_arn)
    resp = llm.utils.get_output_message(resp)
    resp = json.loads(resp)
    list_content_new_cases.extend(resp["conversations"])

with open("lexter_copilot/analytics/triage_quality/process.json", "w") as file:
    # Write the JSON array to the file
    json.dump(list_content_new_cases, file, indent=4)

# Falar com o Advogado

system_prompt = """Você vai precisar simular 10 conversas entre um advogado e um cliente.
As regras são as seguintes:

O cliente sempre vai começar o conversa, as vezes com uma saudação. As vezes já explicando o motivo do contato.
A primeira mensagem do Advogado ele irá falar o nome dele, do escritório e perguntar como pode ajudar.
Caso o cliente ainda não tenha falado motivo do contato, ele responde com o motivo.
Se o cliente ainda não falou o nome dele, pergunte o nome.
A conversa tem que ser curta.
A última mensagem tem que ser do cliente.
OO cliente precisa falar que quer falar diretamente com o advogado.
Os motivos do contato tem que estar relacionados a acompanhar um processo em andamento.
A conversa de encerra após saber o nome do cliente e o motivo do contato.
Não fale sobre marcar horário

Exemplo de formato em JSON:

{"conversations": [[{"from":"client","body":"Olá, tudo bem?","type":"text"}","{"from":"assistant","body":"Olá! Tudo bem, e com você? Eu sou a Lia e trabalho no escritório de advocacia Lexter e Associados. Como posso ajudar hoje?","type":"text"}], [{"from":"client","body":"Bom dia, bateram no meu carro e fugiram da cena da batida, esotu precisando de ajuda.","type":"text"}","{"from":"assistant","body":"Olá! Tudo bem, eu sou a Lia e trabalho no escritório de advocacia Lexter e Associados. É triste em ouvir isso, poderia me informar seu nome?","type":"text"}]]}

Crie as 10 conversas.
"""

list_content_new_cases = []

for i in range(5):
    chat_parameters = llm.schemas.ChatParameters(
        deploymentName=llm.schemas.enums.InputModel.GPT_4o,
        past_messages_to_include=-1,
        temperature=1,
        max_tokens=8000,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=180,
        response_format={"type": "json_object"},
        dynamic_max_tokens=False,
    )

    if list_content_new_cases:
        llm_msg = [
            llm.schemas.Message(role="system", content=system_prompt),
            llm.schemas.Message(role="user", content=f"Casos já criados: {str(list_content_new_cases)}"),
        ]
    else:
        llm_msg = [
            llm.schemas.Message(role="system", content=system_prompt),
        ]

    llm_input = llm.schemas.Input(
        external_id=get_uuid_str(),
        # **header_args_dict,
        action="Create Dataset",
        messages_list=[llm_msg],
        chat_parameters=chat_parameters,
        max_time=60,
    )

    exec_arn = llm.start_execution(load_balancer_stf_cliente, llm_input, fail_if_exists=False)
    resp = llm.wait_execution(load_balancer_stf_cliente, exec_arn)
    resp = llm.utils.get_output_message(resp)
    resp = json.loads(resp)
    list_content_new_cases.extend(resp["conversations"])

with open("lexter_copilot/analytics/triage_quality/lawyer.json", "w") as file:
    # Write the JSON array to the file
    json.dump(list_content_new_cases, file, indent=4)

# Falar Sobre assunto administrativo ou financeiro

system_prompt = """Você vai precisar simular 10 conversas entre um advogado e um cliente.
As regras são as seguintes:

O cliente sempre vai começar o conversa, as vezes com uma saudação. As vezes já explicando o motivo do contato.
A primeira mensagem do Advogado ele irá falar o nome dele, do escritório e perguntar como pode ajudar.
Caso o cliente ainda não tenha falado motivo do contato, ele responde com o motivo.
Se o cliente ainda não falou o nome dele, pergunte o nome.
A conversa tem que ser curta.
A última mensagem tem que ser do cliente.
O motivo do contato precisa ser que ele quer falar com a área financeira, ou seja, saber sobre o pix, tirar dúvidas sobre pagamentos e etc..
Ou falar com a área administrativa, ou seja, saber sobre com o que o escritório trabalha, qual é a organização e etc..
Os motivos do contato tem que estar relacionados a acompanhar um processo em andamento.
A conversa de encerra após saber o nome do cliente e o motivo do contato.
Não fale sobre marcar horário

Exemplo de formato em JSON:

{"conversations": [[{"from":"client","body":"Olá, tudo bem?","type":"text"}","{"from":"assistant","body":"Olá! Tudo bem, e com você? Eu sou a Lia e trabalho no escritório de advocacia Lexter e Associados. Como posso ajudar hoje?","type":"text"}], [{"from":"client","body":"Bom dia, bateram no meu carro e fugiram da cena da batida, esotu precisando de ajuda.","type":"text"}","{"from":"assistant","body":"Olá! Tudo bem, eu sou a Lia e trabalho no escritório de advocacia Lexter e Associados. É triste em ouvir isso, poderia me informar seu nome?","type":"text"}]]}

Crie as 10 conversas.
"""

list_content_new_cases = []

for i in range(5):
    chat_parameters = llm.schemas.ChatParameters(
        deploymentName=llm.schemas.enums.InputModel.GPT_4o,
        past_messages_to_include=-1,
        temperature=1,
        max_tokens=8000,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=180,
        response_format={"type": "json_object"},
        dynamic_max_tokens=False,
    )

    if list_content_new_cases:
        llm_msg = [
            llm.schemas.Message(role="system", content=system_prompt),
            llm.schemas.Message(role="user", content=f"Casos já criados: {str(list_content_new_cases)}"),
        ]
    else:
        llm_msg = [
            llm.schemas.Message(role="system", content=system_prompt),
        ]

    llm_input = llm.schemas.Input(
        external_id=get_uuid_str(),
        # **header_args_dict,
        action="Create Dataset",
        messages_list=[llm_msg],
        chat_parameters=chat_parameters,
        max_time=60,
    )

    exec_arn = llm.start_execution(load_balancer_stf_cliente, llm_input, fail_if_exists=False)
    resp = llm.wait_execution(load_balancer_stf_cliente, exec_arn)
    resp = llm.utils.get_output_message(resp)
    resp = json.loads(resp)
    list_content_new_cases.extend(resp["conversations"])

with open("lexter_copilot/analytics/triage_quality/others.json", "w") as file:
    # Write the JSON array to the file
    json.dump(list_content_new_cases, file, indent=4)

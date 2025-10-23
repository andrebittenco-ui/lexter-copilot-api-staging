import json
from typing import Union

from lexter_copilot import schemas
from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import load_balancer_stf_cliente
from lexter_copilot.external_services.lexter_nlp_light.utils import get_hash_from_str, get_uuid_str
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm


class ValInput:
    def __init__(self) -> None:
        self.sfn_client = load_balancer_stf_cliente

        self.system_prompt = """Você é um assistente jurídico avançado que irá receber um texto que deveria ser {{input_description}}
Seu trabalho é identificar se esse pedaço de texto é exatamente o que foi pedido.
Retorne em formato de JSON o seguinte output:
- "success": booleano True se o trecho for o que for pedido, False caso contrário.
- "reason": string com um pedido de desculpas ao usuário e, caso seja possível, informando de maneira sucinta, o porquê."""

        self.chat_parameters = llm.schemas.ChatParameters(
            deploymentName=llm.schemas.enums.InputModel.GPT_4o,
            past_messages_to_include=-1,
            temperature=0,
            max_tokens=4096,
            top_p=1,
            frequency_penalty=0,
            presence_penalty=0,
            timeout=30,
            response_format={"type": "json_object"},
        )

    def predict(self, input_description: str, user_input: str, header_args_dict: dict) -> dict:
        prefix = "val_input"
        system_prompt = self.system_prompt.replace("{{input_description}}", input_description)
        user_text = f"{user_input}"

        llm_msg = [
            llm.schemas.Message(role="system", content=system_prompt),
            llm.schemas.Message(role="user", content=user_text),
        ]

        logger.info(f"LLM Message: '{llm_msg}'")

        if header_args_dict.get("request_id"):
            hash_request_id = get_hash_from_str(header_args_dict["request_id"])
        else:
            hash_request_id = get_uuid_str()  # Caso vazio, vai ser um novo cada rodada.

        llm_input = llm.schemas.Input(
            external_id=f"val_input-{hash_request_id}-{str(get_hash_from_str(system_prompt+user_text+str(self.chat_parameters)))}",
            **header_args_dict,
            action=prefix,
            messages_list=[llm_msg],
            chat_parameters=self.chat_parameters,
            max_time=60,
        )

        exec_arn_merito = llm.start_execution(self.sfn_client, llm_input, fail_if_exists=False)
        print("Execution ARN: {}".format(exec_arn_merito))
        resp = llm.wait_execution(self.sfn_client, exec_arn_merito)
        resp = llm.utils.get_output_message(resp)
        logger.info(f"resp before replace: '{resp}'")
        resp = resp.replace("```json", "").replace("```", "")
        logger.info(f"resp after replace: '{resp}'")
        resp = json.loads(resp)

        return resp


def check_val_input(input_description: str, user_input: str, header_args: dict) -> Union[schemas.OutputBody, str]:
    valinput_cls = ValInput()
    check_resp = valinput_cls.predict(input_description, user_input, header_args)

    if check_resp["success"] == False:
        reason = check_resp["reason"]
        disclaimer = "Obs: A validação foi feita por uma IA. Caso não concorde com essa avaliação, pedimos que tente de novo ou acione o suporte."
        reason = reason + " " + disclaimer
        logger.warning(f"The LLM was unable to generate what was requested, message: {reason}")
        resp_msg = schemas.Message(text=reason)
        return schemas.OutputBody(success=False, messages=[resp_msg], error=reason)
    else:
        return user_input


if __name__ == "__main__":
    from tests import samples as smp

    header_args = smp.HEADER_ARGS
    valinput_cls = ValInput()

    caso_erro = "Oi, tudo bem? Quais são suas skills?"
    caso_acerto = """Autora que é influencer, resolveu realizar procedimentos estéticos e como contrapartida iria divulgar a empresa ré. Após a primeira sessão, a autora se queixou de fortes dores na região das pernas, onde logo surgiram algumas bolhas, dando resultado de ferida. \n Ao mesmo dia, a autora retornou à clínica para que os profissionais lá pudessem ficar a par dos ferimentos causados durante a sessão de depilação, porém, estes não souberam o que poderia ter ocorrido para causar tais lesões, somente forneceram uma pomada genérica e um protetor solar, solicitando que retornasse para que pudessem acompanhar uma possível melhora. \n A Autora retornou à clínica em torno de 3 (três) vezes,contudo, não mais assim o fez, visto que, quando atendida, de forma ríspida e sem qualquer tipo de amparo , somente lhe disseram para continuar usando a pomada entregue e tiraram algumas fotos dos ferimentos.\n Não bastasse a dor física intensa sofrida pela autora,esta também sofre psicologicamente, uma vez que contratou os serviços da empresa ré para aperfeiçoamento estético. Ainda, por ser empresária e exercer a função de influenciadora digital, por meio das plataformas digitais de redes sociais, principalmente em sua conta vinculada a plataforma do Instagram, acabou por perder oportunidades e contratos de trabalho, já que seu corpo, em casos como este, é uma ferramenta valiosa para suas atividades laborais.\n Enfim, não vislumbrando outra saída, propõe-se a presente demanda judicial, sendo esta a síntese do necessário."""

    valinput_cls.predict("uma descrição de um caso.", caso_erro, header_args.model_dump())
    valinput_cls.predict("uma descrição de um caso.", caso_acerto, header_args.model_dump())

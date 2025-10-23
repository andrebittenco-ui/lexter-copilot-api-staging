import json
from typing import Union

from lexter_copilot import schemas
from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import load_balancer_stf_cliente
from lexter_copilot.external_services.lexter_nlp_light.utils import get_hash_from_str, get_uuid_str
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm


class SuccessOrNotClassifier:
    def __init__(self) -> None:
        self.sfn_client = load_balancer_stf_cliente

        self.system_prompt = """
            Você é um assistente jurídico avançado que irá receber um texto que deveria ser o pedaço de uma peça do contencioso.
            Seu trabalho é identificar se esse pedaço de texto é uma peça ou se é uma resposta falando que não foi possível criar o que foi pedido.
            Retorne em formato de JSON o seguinte output:

            success sendo a chave que vai receber True para caso da resposta ser realmente uma peça ou False caso o contrário
            reason sendo a chave que vai receber uma string com um pedido desculpa ao usuário e, caso seja possível, informando o porque não foi possível de uma maneira sucinta.
        """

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

    def predict(self, llm_output: str, header_args_dict: dict) -> dict:
        action = "success_or_not_classifier"
        user_text = f"Segue o pedaço de texto que será classificado:\n'{llm_output}'"

        llm_msg = [
            llm.schemas.Message(role="system", content=self.system_prompt),
            llm.schemas.Message(role="user", content=user_text),
        ]

        if header_args_dict.get("request_id"):
            hash_request_id = get_hash_from_str(header_args_dict["request_id"])
        else:
            hash_request_id = get_uuid_str()  # Caso vazio, vai ser um novo cada rodada.

        llm_input = llm.schemas.Input(
            external_id=f"suc_or_not-{hash_request_id}-{str(get_hash_from_str(llm_output))}",
            **header_args_dict,
            action=action,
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


def check_success_or_not_llm_predict(output: str, header_args: dict) -> Union[schemas.OutputBody, str]:
    success_cls = SuccessOrNotClassifier()
    check_resp = success_cls.predict(output, header_args)

    if check_resp["success"] == False:
        reason = check_resp["reason"]
        disclaimer = "Obs: A validação foi feita por uma IA. Caso não concorde com essa avaliação, pedimos que tente de novo ou acione o suporte."
        reason = reason + " " + disclaimer
        logger.warning(f"The LLM was unable to generate what was requested, message: {reason}")
        resp_msg = schemas.Message(text=reason)
        return schemas.OutputBody(success=False, messages=[resp_msg], error=reason)
    else:
        return output


if __name__ == "__main__":
    from tests import samples as smp

    header_args = smp.HEADER_ARGS
    success_cls = SuccessOrNotClassifier()

    caso_erro = "Desculpa, não foi possível responder o que foi pedido por falta de informação do usuário"
    caso_erro_real = """"\n                    Os fatos são\n                    \"Prezado(a) usuário(a), parece que houve um erro de digitação ou uma falha na comunicação. A sequência de caracteres fornecida \"JOIDAWHJ)@#HJ)$!@INR)D_@)K_IFN)@J_(RIN@)IH#_(J$NRI)N@D_(JE_(J$_(DH_(NF((JFN_JF+W)EJIDFJEKLN)))))\" não constitui informações compreensíveis ou relevantes para a elaboração do capítulo dos fatos de uma petição inicial.\n\nPara ajudá-lo adequadamente, preciso que você forneça detalhes reais e específicos sobre o caso em questão. Com essas informações, poderei redigir o capítulo dos fatos de forma adequada e favorável ao autor da ação.\n\nPor favor, forneça os detalhes necessários para prosseguirmos com a elaboração do documento.\"\n  """
    caso_acerto_real = """\n                    Os fatos são\n                    \"DOS FATOS\n\nJoão Paulo, cidadão de ilibada conduta e residente na cidade do Rio de Janeiro, foi vítima de uma situação extremamente constrangedora e prejudicial à sua honra e crédito. Ao tentar adquirir um eletrodoméstico em um estabelecimento comercial local, teve a surpresa desagradável de ser informado que o pagamento financiado não poderia ser processado em razão da existência de uma negativação em seu nome nos cadastros restritivos de crédito. Tal negativação havia sido efetuada pelo Banco XYZ, também sediado no Rio de Janeiro.\n\nO autor ficou perplexo com tal informação, pois jamais havia celebrado qualquer contrato ou mantido relação jurídica com o referido banco. A investigação pessoal conduzida por João Paulo revelou que a dívida que originou a negativação era decorrente de um contrato fraudulento no valor de R$ 10.000,00 (dez mil reais), firmado sem seu conhecimento ou consentimento.\n\nImediatamente após tomar ciência do ocorrido, João Paulo dirigiu-se ao Banco XYZ para esclarecer o equívoco e solicitar a exclusão imediata do seu nome dos registros restritivos. No entanto, para sua consternação e apesar das evidências apresentadas acerca da fraude perpetrada contra si, o banco manteve-se intransigente na recusa em atender ao pleito legítimo do autor.\n\nA manutenção indevida da negativação tem causado danos irreparáveis à reputação creditícia do autor perante toda sociedade econômica local e nacionalmente onde se faz uso desses cadastros restritivos como parâmetro para concessões creditícias. O prejuízo moral sofrido é incontestável diante da angústia gerada pela impossibilidade injusta em realizar transações comerciais básicas sob as quais se funda a dignidade humana no tocante ao consumo.\n\nDiante deste cenário lamentável onde prevalece uma flagrante injustiça perpetrada pelo Banco XYZ contra João Paulo - pessoa honesta que nunca contraiu qualquer dívida junto à instituição financeira -, torna-se imperioso buscar reparação judicial visando não apenas a retirada imediata do nome do autor dos cadastros restritivos mas também justa compensação pelos danos morais suportados estimados no montante equivalente a R$ 30.000,00 (trinta mil reais).\"\n                    """

    success_cls.predict(caso_erro, header_args.model_dump())
    success_cls.predict(caso_erro_real, header_args.model_dump())
    success_cls.predict(caso_acerto_real, header_args.model_dump())

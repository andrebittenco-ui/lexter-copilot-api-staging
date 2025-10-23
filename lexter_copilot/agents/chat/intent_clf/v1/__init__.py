import json
import re
from typing import List, Optional, Tuple

from lexter_copilot import enums, schemas
from lexter_copilot.agents import base
from lexter_copilot.constants import CIVIL_PIECES, LABOR_PIECES
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm
from lexter_copilot.external_services.llm_load_balancer.utils import get_llm_msgs
from lexter_copilot.skills.piece_sections import prepare_llm_input

civil_pieces = ", ".join(CIVIL_PIECES)
labor_pieces = ", ".join([i.replace("Trabalhista", "").strip() for i in LABOR_PIECES])

OTHER_INTENT = schemas.Intent(
    id=enums.Intent.OTHER,
    name="Mensagem relacionada a jurisprudência, petição inicial, contestação ou peças jurídicas no geral",
    description="Usuario enviou uma mensagem ou duvida ou acao relacionada a jurisprudência, petição inicial ou contestação, mas não solicitou iniciar um dos fluxos abaixo",
)
SEND_FAQ_INTENT = schemas.Intent(
    id=enums.Intent.SEND_FAQ,
    name="Iniciar fluxo de perguntas frequentes",
    description="Usuário enviou uma mensagem ou dúvida sobre o funcionamento e precificação dos serviços e produtos da Lexter que podem ser respondidas pelo FAQ. Por exemplo, consumo de créditos, assinatura, funcionamento do assistente, entre outros.",
    default_response="Consulte nossa seção de perguntas frequentes, estamos atualizando constantemente com dúvidas regulares dos usuários.",
    actions=[schemas.SendFAQAction()],
)

LIST_PIECES_INTENT = schemas.Intent(
    id=enums.Intent.LIST_PIECES,
    name="Liste peças disponíveis",
    description="Usuário deseja saber as peças disponíveis na plataforma, mas não solicitou iniciar um dos fluxos abaixo.",
    default_response=f"Atualmente as peças disponíveis para escrita são: \n\nCíveis\n{civil_pieces}\n\nTrabalhistas\n{labor_pieces}",
    actions=[schemas.StartNewDocumentFlow()],
)

INTENTS = [
    OTHER_INTENT,
    SEND_FAQ_INTENT,
    LIST_PIECES_INTENT,
]

NON_BILLABLE_INTENTS = [SEND_FAQ_INTENT, LIST_PIECES_INTENT]

INTENTS_MAP = {i.id: i for i in INTENTS}


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="chat/intent_clf/v1")
        self.intents = INTENTS
        self.intents_map = INTENTS_MAP

    def predict(
        self,
        input_: schemas.PostChatMessageBody,
    ) -> schemas.IntentClfOutput:
        """
        Predicts the intent based on the input message.

        Args:
            input_: The input message to predict the intent for.

        Returns:
            An instance of `schemas.IntentClfOutput` containing the predicted intents.

        Raises:
            Exception: If there is an error predicting the intent.
        """
        try:
            logger.info("Predicting intent")
            sys_prmt_args = {"intents": self.prepare_intents_str()}

            # System Prompt
            system_prompt = llm.utils.fill_system_prompt_args(self.agent_prompts["INTENT_CLF"]["complete_prompt"][0]["content"], sys_prmt_args)

            # User Prompt
            messages_ = input_.messages[-self.agent_prompts["INTENT_CLF"]["chat_parameters"]["past_messages_to_include"] :]
            llm_msgs = get_llm_msgs(system_prompt, messages_, usg_msg_context=False)
            # logger.debug(f"LLM MESSAGES: {llm_msgs}")

            # Prepare LLM
            chat_parameters = llm.schemas.ChatParameters.model_validate(self.agent_prompts["INTENT_CLF"]["chat_parameters"])

            # Try LLM Proxy if fails, try again without proxy
            try:
                llm_response = try_call_load_balancer_proxy(llm_msgs, chat_parameters, self, header_args=input_.header_args)
                llm_output = llm.schemas.CompletionOutput(success=True, data=[llm_response.chat_completion], responses=[llm_response])
            except Exception as e:
                logger.error(f"Error calling Load Balancer Proxy: {e}. Trying again without proxy.")
                name = self.agent_prompts["INTENT_CLF"]["name"]
                llm_input = prepare_llm_input(
                    external_id=f"test_int_clf_{get_uuid_str()}",
                    header_args=input_.header_args,
                    action=name,
                    messages_list=[llm_msgs],
                    chat_parameters=self.agent_prompts["INTENT_CLF"]["chat_parameters"],
                    max_time=30,
                )
                exec_arn = llm.start_execution(
                    self.sfn_client,
                    llm_input,
                    apply_filter_messages_list=False,
                    fail_if_exists=True,
                    use_messages_list_location=True,
                    bucket=cfg.BUCKET_ML_WORKER,
                )
                llm_output = llm.wait_execution(self.sfn_client, exec_arn)  # Devolve um Output que contem um campo data do tipo ChatResponse

            ic_output = self.prepare_ic_output(llm_output, input_.messages[-1].context)
        except Exception as e:
            logger.error("Error predicting intent")
            logger.error(e)
            ic_output = schemas.IntentClfOutput(intents=[], intents_str=[])
        return ic_output

    def prepare_intents_str(self) -> str:
        """
        Prepares and returns a string representation of the intents.

        Returns:
            str: A string representation of the intents, with each intent's ID and description.
        """
        intents_str = ""
        for intent in self.intents:
            intents_str += '"{}": "{}"\n'.format(intent.id, intent.description)
        return intents_str.strip()

    def prepare_ic_output(self, llm_output: llm.schemas.CompletionOutput, last_msg_context: Optional[str] = None) -> schemas.IntentClfOutput:
        """
        Prepares the output from intent classification.

        Args:
            llm_output (llm.schemas.Output): The output from the language model.
            last_msg_context (Optional[str], optional): The context of the last message. Defaults to None.

        Returns:
            schemas.IntentClfOutput: The prepared intent classification output.
        """
        intents_str, intents = self.extract_intents_from_llm_output(llm_output)
        msg = self.prepare_msg_from_intents(intents, last_msg_context)
        return schemas.IntentClfOutput(intents_str=intents_str, intents=intents, message=msg)

    def extract_intents_from_llm_output(self, llm_output: llm.schemas.CompletionOutput) -> Tuple[List[str], List[schemas.Intent]]:
        """
        Extracts intents from the LLM output.

        Args:
            llm_output (llm.schemas.Output): The LLM output.

        Returns:
            Tuple[List[str], List[schemas.Intent]]: A tuple containing the list of intent strings and the list of intent objects.
        """
        resp_str = llm.utils.get_output_message(llm_output)
        # TEMP: Remove this when the LLM response format is fixed
        if resp_str.startswith("```json"):
            resp_str = re.search("```json\n(.*)\n```", resp_str, re.DOTALL).group(1)
        resp_dict = json.loads(resp_str)
        intents_str = resp_dict["intents"]
        intents = []
        for intent_str in intents_str:
            intent = self.intents_map.get(intent_str)
            if intent:
                intents.append(intent)
        return intents_str, intents

    def prepare_msg_from_intents(
        self,
        intents: List[schemas.Intent],
        last_msg_context: Optional[str],
    ) -> Optional[schemas.Message]:
        """
        Prepares a message from a list of intents.

        Args:
            intents (List[schemas.Intent]): The list of intents.
            last_msg_context (Optional[str]): The context of the last message.

        Returns:
            Optional[schemas.Message]: The prepared message, or None if no suitable intent is found.
        """
        for intent in intents:
            if intent.id == enums.Intent.OTHER:
                continue
            return schemas.Message(text=intent.default_response, actions=intent.actions, context=last_msg_context)
        return None


if __name__ == "__main__":
    from lexter_copilot import schemas
    from tests import samples as smp

    # Init agent
    ic_agent = Agent()
    self = ic_agent

    # Predict
    input_ = schemas.PostChatMessageBody(content="", messages=[schemas.Message(text="O que você faz?")], header_args=smp.HEADER_ARGS)
    ic_output = ic_agent.predict(input_)
    ic_output

    # Test FAQ Intent
    logger.setLevel("ERROR")
    for msg in [
        "O que se renova em uma petição inicial",
        # "Preciso pesquisar jurisprudência para meu caso",
        # "Resuma o texto da jurisprudencia",
        # "O que é jurisprudência?",
        # "Qual é a data limite para a contestação?",
        # "Quais peças vocês tem?",
        # "Como faço para acessar o FAQ?",
        # "Como funciona o assistente?",
        # "Como assino o serviço?",
        # "Qual o preço?",
        # "Devolva meus créditos",
    ]:
        input_ = schemas.PostChatMessageBody(content="", messages=[schemas.Message(text=msg)], header_args=smp.HEADER_ARGS)
        ic_output = ic_agent.predict(input_)
        print(f"\nPergunta: {input_.messages[0].text}\nResposta: {ic_output.intents_str}\n")

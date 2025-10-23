from lexter_copilot import schemas
from lexter_copilot.agents import base
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm
from lexter_copilot.skills.piece_sections import prepare_llm_input


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="chat/fallback_default/v1")

    def predict(
        self,
        input_: schemas.PostChatMessageBody,
    ) -> llm.schemas.CompletionOutput:
        logger.debug("Calling fallback default agent")
        chat_default_prompt = self.agent_prompts["CHAT_DEFAULT_CLF"]

        past_msg = chat_default_prompt["chat_parameters"]["past_messages_to_include"]

        if past_msg == -1:
            messages = input_.messages
        else:
            messages = input_.messages[-(past_msg + 1) :]  # Sempre incluir a mensagem dele + as outras
        messages_strs = [prepare_message_str(msg, i) for i, msg in enumerate(messages)]

        llm_msgs = []
        for prompt in chat_default_prompt["complete_prompt"]:
            content = prompt["content"].replace("{{user_message}}", str(messages_strs))
            llm_msgs.append(llm.schemas.Message.model_validate({"role": prompt["role"], "content": content}))

        chat_parameters = llm.schemas.ChatParameters.model_validate(self.agent_prompts["CHAT_DEFAULT_CLF"]["chat_parameters"])
        try:
            llm_response = try_call_load_balancer_proxy(llm_msgs, chat_parameters, self, header_args=input_.header_args)
            llm_output = llm.schemas.CompletionOutput(success=True, data=[llm_response.chat_completion], responses=[llm_response])
        except Exception as e:
            logger.error(f"Error calling Load Balancer Proxy: {e}. Trying again without proxy.")
            llm_input = prepare_llm_input(
                external_id=get_uuid_str(f"chat_def_{input_.id_}"[:60]),
                header_args=input_.header_args,
                action=chat_default_prompt["name"],
                messages_list=[llm_msgs],
                chat_parameters=chat_default_prompt["chat_parameters"],
                max_time=68 + 15,  # Max time + gordura do uso da semana do dia 05/08 até 14/08
            )

            exec_arn = llm.start_execution(
                self.sfn_client,
                llm_input,
                apply_filter_messages_list=False,
                fail_if_exists=True,
                use_messages_list_location=True,
                bucket=cfg.BUCKET_ML_WORKER,
            )
            llm_output = llm.wait_execution(self.sfn_client, exec_arn)
        llm_output = llm.utils.get_output_message(llm_output)

        return llm_output


def prepare_message_str(msg: schemas.Message, i: int) -> str:
    """Prepare message string from message object"""
    num_row = f"Mensagem número {i+1} do {msg.author}."
    txt_row = f"Mensagem enviada pelo {msg.author}: '{msg.text}'"
    cnt_row = f"Texto grifado pelo usuário '{msg.context}'" if msg.context else ""
    act_row = f"Ação realizada pelo {msg.author}: '{msg.actions}'" if msg.actions else ""
    message_str = "\n\n".join(row for row in [num_row, txt_row, cnt_row, act_row] if row)
    return message_str


if __name__ == "__main__":
    import json

    from lexter_copilot import msgs, schemas
    from lexter_copilot.core.settings import PROJ_DIR
    from lexter_copilot.core.step_functions import LambdaContext, init_handler
    from tests import samples as smp

    # Get input_ from event.json
    fpath = PROJ_DIR / "chat_worker_event.json"
    event = json.loads(fpath.read_text())["Payload"]
    context = LambdaContext()
    context._aws_request_id = "test"
    base_payload, _ = init_handler(event, context)  # noqa: F823
    input_ = schemas.PostChatMessageBody.model_validate(base_payload.Body)

    # Prepare input_ manually
    user = "Pedro"
    messages = [
        schemas.Message(text=msgs.LEX_INTROD),
        schemas.Message(text="Resuma este trecho", context=msgs.USR_PETITION_FACTS, author=user),
    ]
    messages = [
        schemas.Message(text="oie"),
    ]
    input_ = schemas.PostChatMessageBody(messages=messages, content="", header_args=smp.HEADER_ARGS)

    # Init agent
    fd_agent = Agent()
    self = fd_agent

    llm_output = fd_agent.predict(input_)
    print(llm_output)

import json
from pathlib import Path
from typing import Optional, Tuple

import boto3
import streamlit as st

from lexter_copilot import schemas
from lexter_copilot.front import auth, page_config, sidebar, utils
from lexter_copilot.front.components import messages as m_comp

sfn_client = boto3.client("stepfunctions")
file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
qp = st.query_params


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


def main(user: dict):
    utils.title_ui(file)

    input_, output = input_output_ui()
    show_input_ui(input_)
    show_output_ui(output)


def input_output_ui() -> Tuple[schemas.PostChatMessageBody, Optional[schemas.OutputBody]]:
    """Interface for loading and displaying the input and output of lexter-copilot."""
    with st.expander("Input", expanded=True):
        st.header("Input do lexter-copilot")
        exec_arn = utils.get_param("exec_arn", qp)
        exec_arn = st.text_input("URL ou ARN da execução", value=exec_arn, placeholder="arn:aws:...", key="exec-arn")
        exec_arn = validate_and_clean_arn(exec_arn)
        if not exec_arn:
            st.stop()
        exec_resp = sfn_client.describe_execution(executionArn=exec_arn)
        st.success("Execução encontrada")
        input_ = schemas.PostChatMessageBody.model_validate_json(exec_resp["input"])

        if exec_resp["status"] == "FAILED":
            output = None
        else:
            output_dict = json.loads(exec_resp["output"])
            output = schemas.OutputBody.model_validate(output_dict["output_chat_worker"]["Payload"])

        st.success("Input carregado com sucesso")
    return input_, output


def validate_and_clean_arn(exec_arn: str) -> Optional[str]:
    EXEC_ARN_START = "arn:aws:states"
    if EXEC_ARN_START not in exec_arn:
        st.error("URL ou ARN inválida")
        st.stop()
    cleaned_exec_arn = EXEC_ARN_START + exec_arn.split(EXEC_ARN_START)[-1]
    return cleaned_exec_arn


def show_input_ui(
    input_: schemas.PostChatMessageBody,
):
    """Interface for modifying the input of lexter-copilot."""
    st.header("Input")

    m_comp.show_session_messages_ui(input_.messages, disabled=True)


def show_output_ui(output: Optional[schemas.OutputBody]):
    """Interface for displaying the output of lexter-copilot."""
    if not output:
        st.warning("Execução sem output")
        return

    st.subheader("Output")
    st.text_input("Success", value=str(output.success), key="output-success")
    last_msg = output.messages[-1]
    m_comp.show_message_ui(last_msg, disabled=False, expanded=True)


auth.auth_wrapper(page)

if __name__ == "__main__":
    exec_arn = "arn:aws:states:us-east-1:216495393214:execution:lexter-copilot-api-staging:af24fd1d-5478-4dd7-a65e-769a5906c6b7"

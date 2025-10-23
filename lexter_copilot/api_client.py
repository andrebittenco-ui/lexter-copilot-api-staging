import json

import boto3

from lexter_copilot.external_services.base import BaseApi
from lexter_copilot.external_services.step_functions_client import wait_execution
from lexter_copilot.schemas import PostChatMessageBody, PostChatMessageResp
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.skills import StartProcessSkillInput, StartProcessSkillOutput


class LexterCopilotApi(BaseApi):
    def __init__(self, api_url: str, auth_token: str, **kwargs):
        super().__init__(api_url, auth_token, **kwargs)
        self.sfn_client = boto3.client("stepfunctions")

    def post_start_process_skill(
        self,
        body: StartProcessSkillInput,
        header_args: HeaderArgs = HeaderArgs.model_validate({}),
    ) -> StartProcessSkillOutput:
        resp = self.request(
            "post",
            "start_process_skill",
            header_args=header_args.model_dump(exclude_none=True, by_alias=True),
            data=body.model_dump_json().encode("utf-8"),
        )
        output = StartProcessSkillOutput.model_validate(resp)
        return output

    def post_chat_message(
        self,
        body: PostChatMessageBody,
    ) -> PostChatMessageResp:
        resp = self.request(
            "post",
            "chat_message",
            header_args=body.header_args.model_dump(exclude_none=True, by_alias=True),
            data=body.model_dump_json().encode("utf-8"),
        )
        output = PostChatMessageResp.model_validate(resp)
        return output

    def wait_execution(self, execution_arn: str) -> dict:
        exec_resp = wait_execution(self.sfn_client, execution_arn)
        exec_output = json.loads(exec_resp["output"])["output_chat_worker"]["Payload"]
        return exec_output

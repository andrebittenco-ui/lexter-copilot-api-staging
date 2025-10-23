from aws_cdk import Stack
from constructs import Construct

from cdk.stacks import shared


class QAStack(Stack):
    def __init__(self, scope: Construct, id_: str, svc_name: str, stage: str, **kwargs) -> None:
        super().__init__(scope, id_, **kwargs)

        is_dev = stage not in ["production", "staging"]
        shared.build_qa_table(self, svc_name, is_dev)

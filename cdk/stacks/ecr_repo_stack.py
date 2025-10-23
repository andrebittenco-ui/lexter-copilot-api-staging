from aws_cdk import RemovalPolicy, Stack, aws_ecr
from constructs import Construct

from lexter_copilot.core.config import cfg


class EcrRepoStack(Stack):
    def __init__(self, scope: Construct, id_: str, svc_name: str, **kwargs) -> None:
        super().__init__(scope, id_, **kwargs)

        aws_ecr.Repository(
            self,
            "ecr-repo",
            repository_name=svc_name,
            removal_policy=RemovalPolicy.DESTROY,
            image_scan_on_push=True,
            lifecycle_rules=[aws_ecr.LifecycleRule(max_image_count=cfg.main.ECR_REPO_MAX_IMAGE_COUNT)],
        )

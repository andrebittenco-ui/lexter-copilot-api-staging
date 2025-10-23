from aws_cdk import Stack
from constructs import Construct

from cdk.stacks import shared
from lexter_copilot.core.config import cfg


class JobsStack(Stack):
    """Stack for deploying jobs that run on a schedule."""

    def __init__(self, scope: Construct, id_: str, unique_id: str, svc_name: str, stage: str, **kwargs) -> None:
        super().__init__(scope, id_, **kwargs)

        # Get existing resources
        vpc, subnet = shared.get_vpc_and_subnet(self, stage)
        ecr_repo = shared.get_ecr_repo(self, svc_name)
        ml_worker_bucket = shared.get_ml_worker_bucket(self, id_, stage)
        preprocess_lambda = shared.get_preprocess_lambda(self, id_, stage)
        table = shared.get_table(self, svc_name)
        qa_table = shared.get_qa_table(self, svc_name)
        assistant_table = shared.get_assistant_table(self, svc_name)

        auth_key_secret = shared.create_auth_key_secret(self, id_)
        api_url = shared.get_api_url(svc_name, stage)

        sg = shared.build_security_group(self, id_, vpc)
        role = shared.build_lambda_role_0(self, id_, ml_worker_bucket, table, qa_table, assistant_table, preprocess_lambda, auth_key_secret, stage)
        front_url = shared.get_front_url(svc_name, stage)
        environment = shared.generate_environment_0(
            api_url,
            auth_key_secret.secret_name,
            ml_worker_bucket.bucket_name,
            table.table_name,
            qa_table.table_name,
            assistant_table.table_name,
            preprocess_lambda.function_arn,
            stage,
            front_url=front_url,
        )

        # Build Lambdas for all jobs using a loop
        handlers_map = {}
        for _, job_config in cfg.jobs.enabled_jobs.items():
            handlers_map[job_config.name] = shared.create_job_lambda(
                self, id_, job_config, unique_id, vpc, subnet, sg, role, environment, stage, ecr_repo
            )

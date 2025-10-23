from aws_cdk import Stack
from constructs import Construct

from cdk.stacks import shared


class FrontStack(Stack):
    def __init__(self, scope: Construct, id_: str, svc_name: str, unique_id: str, stage: str, **kwargs) -> None:
        super().__init__(scope, id_, **kwargs)

        # Get existing resources
        vpc, _ = shared.get_vpc_and_subnet(self, stage)
        ecr_repo = shared.get_ecr_repo(self, svc_name)
        ecs_cluster = shared.get_ecs_cluster(self, id_, vpc)
        ml_worker_bucket = shared.get_ml_worker_bucket(self, id_, stage)
        api_url = shared.get_api_url(svc_name, stage)
        auth_key_secret = shared.get_auth_key_secret(self, svc_name)
        table = shared.get_table(self, svc_name)
        qa_table = shared.get_qa_table(self, svc_name)
        assistant_table = shared.get_assistant_table(self, svc_name)
        front_url = shared.get_front_url(svc_name, stage)
        environment = shared.generate_environment(
            api_url,
            auth_key_secret.secret_name,
            ml_worker_bucket.bucket_name,
            table.table_name,
            stage,
            front_url=front_url,
        )

        image = shared.get_image(ecr_repo, f"{unique_id}-front")
        service = shared.build_fargate_service(self, id_, ecs_cluster, image, environment, stage)
        shared.add_permissions_to_role(
            service.task_definition.task_role,
            ml_worker_bucket,
            table,
            qa_table,
            assistant_table,
            stage,
            auth_key_secret=auth_key_secret,
        )
        shared.build_front_route_53(self, front_url, service)

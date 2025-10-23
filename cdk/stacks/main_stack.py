from aws_cdk import Stack, aws_iam
from constructs import Construct

from cdk import handlers_cfg as hc
from cdk.stacks import shared
from lexter_copilot.core.config import cfg


class MainStack(Stack):
    def __init__(self, scope: Construct, id_: str, unique_id: str, svc_name: str, stage: str, **kwargs) -> None:
        super().__init__(scope, id_, **kwargs)

        # Get existing resources
        vpc, subnet = shared.get_vpc_and_subnet(self, stage)
        ecr_repo = shared.get_ecr_repo(self, id_)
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

        # Build Lambdas
        handlers_map = {}
        for handler_cfg in [
            hc.CHECK_FILES_HANDLER_CFG,
            hc.CHAT_WORKER_HANDLER_CFG,
            hc.ERROR_CALLBACK_HANDLER_CFG,
        ]:
            handlers_map[handler_cfg.name] = shared.create_lambda(
                self, id_, handler_cfg, unique_id, vpc, subnet, sg, role, ecr_repo, environment, stage
            )

        # Build State Machines (one for each Worker)
        state_machine_role = shared.build_state_machine_role(self, id_, handlers_map)
        state_machines_map = {}
        for worker_handler_cfg in [hc.CHAT_WORKER_HANDLER_CFG]:
            state_machine_name = id_ if worker_handler_cfg == hc.CHAT_WORKER_HANDLER_CFG else f"{id_}-{worker_handler_cfg.name}"
            # State machine now includes an initial wait step that can be triggered by initial_wait_seconds input
            state_machine_def = shared.generate_worker_state_machine_definition(worker_handler_cfg, handlers_map, stage)
            state_machine = shared.build_state_machine(self, state_machine_name, state_machine_def, state_machine_role)
            state_machine_role.add_to_policy(
                aws_iam.PolicyStatement(effect=aws_iam.Effect.ALLOW, resources=[state_machine.attr_arn], actions=["states:StartExecution"])
            )
            state_machines_map[worker_handler_cfg.name] = state_machine

        # Build API Lambda and API Gateway
        chat_api_lambda_role = shared.build_lambda_role_0(
            self,
            id_ + "api",
            ml_worker_bucket,
            table,
            qa_table,
            assistant_table,
            preprocess_lambda,
            auth_key_secret,
            stage,
            state_machines_map=state_machines_map,
        )
        chat_api_handler = shared.create_lambda(
            self,
            id_,
            hc.CHAT_API_HANDLER_CFG,
            unique_id,
            vpc,
            subnet,
            sg,
            chat_api_lambda_role,
            ecr_repo,
            environment,
            stage,
            state_machines_map=state_machines_map,
        )
        api, _ = shared.build_api_gateway(self, id_, api_url, chat_api_handler, stage)
        if cfg.main.ENABLE_MONITORING:
            shared.build_monitoring(self, api, stage)

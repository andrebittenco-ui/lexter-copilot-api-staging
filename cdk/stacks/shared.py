from typing import Dict, Optional, Tuple

import aws_cdk
import boto3
from aws_cdk import (
    CfnOutput,
    Duration,
    RemovalPolicy,
    Size,
    aws_apigateway,
    aws_certificatemanager,
    aws_cloudwatch,
    aws_cloudwatch_actions,
    aws_dynamodb,
    aws_ec2,
    aws_ecr,
    aws_ecs,
    aws_ecs_patterns,
    aws_events,
    aws_events_targets,
    aws_iam,
    aws_lambda,
    aws_logs,
    aws_route53,
    aws_route53_targets,
    aws_s3,
    aws_secretsmanager,
    aws_sns,
    aws_stepfunctions,
)

from cdk import handlers_cfg as hc
from lexter_copilot import constants as lc_ct
from lexter_copilot import schemas
from lexter_copilot.core.config import JobConfig, cfg
from lexter_copilot.services.partner_configs.crud import get_partner_configs

sm_client = boto3.client("secretsmanager")


def get_partner_config_secret_arns(stage: str) -> list[str]:
    """Get all partner config secret ARNs for the given stage.

    This function loads partner configurations from the YAML file and extracts
    the AUTENTIQUE_API_SECRET_ARN values for partners active in the specified stage.
    These secrets are used for Autentique API authentication by partner services.

    Args:
        stage: The deployment stage (e.g., 'production', 'staging', 'sandbox')

    Returns:
        List of secret ARNs for partner configurations in the given stage
    """
    try:
        # Set the stage in cfg before loading partner configs
        original_stage = cfg.STAGE
        cfg.STAGE = stage

        partner_configs = get_partner_configs()
        secret_arns = []

        for partner_config in partner_configs:
            if partner_config.AUTENTIQUE_API_SECRET_ARN:
                secret_arns.append(partner_config.AUTENTIQUE_API_SECRET_ARN)

        # Restore original stage
        cfg.STAGE = original_stage

        return secret_arns
    except Exception as e:
        # If there's an error loading partner configs, return empty list
        # This ensures the deployment doesn't fail
        print(f"Warning: Could not load partner config secrets for stage {stage}: {e}")
        return []


def get_vpc_and_subnet(self, stage: str) -> Tuple[aws_ec2.IVpc, aws_ec2.SubnetSelection]:
    vpc_name = stage if stage in ["production", "staging", "sandbox"] else "staging"
    vpc = aws_ec2.Vpc.from_lookup(self, "vpc", vpc_name=vpc_name)
    subnet = aws_ec2.SubnetSelection(subnet_type=aws_ec2.SubnetType.PRIVATE_WITH_EGRESS)
    return vpc, subnet


def get_ecr_repo(self, svc_name: str) -> aws_ecr.Repository:
    repo = aws_ecr.Repository.from_repository_name(self, "ecr-repo", repository_name=svc_name)
    return repo


def get_ecs_cluster(self, id_: str, vpc: aws_ec2.IVpc) -> aws_ecs.ICluster:
    ecs_cluster = aws_ecs.Cluster.from_cluster_attributes(
        self,
        id_ + "-ecs-cluster",
        cluster_name=cfg.main.ECS_CLUSTER_NAME,
        vpc=vpc,
    )
    return ecs_cluster


def get_ml_worker_bucket(self, id_: str, stage: str) -> aws_s3.IBucket:
    stage_str = stage if stage in ["staging", "production", "sandbox"] else "staging"
    bucket = aws_s3.Bucket.from_bucket_name(self, f"{id_}-bucket", bucket_name=f"backoffice-ml-worker-{stage_str}")
    CfnOutput(self, id=cfg.api.ML_WORKER_BUCKET_OUTPUT, value=bucket.bucket_name).override_logical_id(cfg.api.ML_WORKER_BUCKET_OUTPUT)
    return bucket


def get_preprocess_lambda(self, id_: str, stage: str) -> aws_lambda.IFunction:
    preprocess_lambda_arn = cfg.external_services.PREPROCESS_LAMBDA_ARN
    preprocess_lambda = aws_lambda.Function.from_function_arn(self, f"{id_}-preprocess-lambda", preprocess_lambda_arn)
    return preprocess_lambda


def create_auth_key_secret(self, id_: str) -> aws_secretsmanager.Secret:
    auth_key_secret = aws_secretsmanager.Secret(self, id_ + "-internal-ops-auth-secret", secret_name=id_)
    CfnOutput(self, cfg.api.AUTH_KEY_SECRET_ARN_OUTPUT, value=auth_key_secret.secret_arn).override_logical_id(cfg.api.AUTH_KEY_SECRET_ARN_OUTPUT)
    return auth_key_secret


def build_security_group(self, id_: str, vpc: aws_ec2.IVpc) -> aws_ec2.SecurityGroup:
    sg = aws_ec2.SecurityGroup(
        self,
        id_ + "-sg",
        security_group_name=id_,
        description=id_,
        vpc=vpc,
    )
    return sg


def build_lambda_role_0(
    self,
    id_: str,
    ml_worker_bucket: aws_s3.IBucket,
    table: aws_dynamodb.ITable,
    qa_table: aws_dynamodb.ITable,
    assistant_table: aws_dynamodb.ITable,
    preprocess_lambda: aws_lambda.IFunction,
    auth_key_secret: aws_secretsmanager.Secret,
    stage: str,
    state_machines_map: Dict[str, aws_stepfunctions.CfnStateMachine] = {},
) -> aws_iam.Role:
    role = aws_iam.Role(
        self,
        f"{id_}-role",
        assumed_by=aws_iam.ServicePrincipal("lambda.amazonaws.com"),
        inline_policies={},
    )
    role.add_managed_policy(aws_iam.ManagedPolicy.from_aws_managed_policy_name("service-role/AWSLambdaVPCAccessExecutionRole"))
    add_permissions_to_role(
        role, ml_worker_bucket, table, qa_table, assistant_table, stage, auth_key_secret=auth_key_secret, state_machines_map=state_machines_map
    )
    # TODO: Remove or move permissions below to shared.add_permissions_to_role
    role.add_to_policy(
        aws_iam.PolicyStatement(
            effect=aws_iam.Effect.ALLOW,
            resources=[cfg.external_services.EVENTS_DELIVERY_STREAM_ARN],
            actions=["firehose:PutRecord", "firehose:PutRecordBatch"],
        )
    )
    preprocess_lambda.grant_invoke(role)
    return role


def add_permissions_to_role(
    role: aws_iam.Role,
    ml_worker_bucket: aws_s3.IBucket,
    table: aws_dynamodb.ITable,
    qa_table: aws_dynamodb.ITable,
    assistant_table: aws_dynamodb.ITable,
    stage: str,
    auth_key_secret: Optional[aws_secretsmanager.Secret] = None,
    state_machines_map: Dict[str, aws_stepfunctions.CfnStateMachine] = {},
) -> None:
    ml_worker_bucket.grant_read_write(role)
    table.grant_full_access(role)
    role.add_to_policy(aws_iam.PolicyStatement(effect=aws_iam.Effect.ALLOW, resources=[f"{table.table_arn}*"], actions=["*"]))
    qa_table.grant_full_access(role)
    role.add_to_policy(aws_iam.PolicyStatement(effect=aws_iam.Effect.ALLOW, resources=[f"{qa_table.table_arn}*"], actions=["*"]))
    assistant_table.grant_full_access(role)
    role.add_to_policy(aws_iam.PolicyStatement(effect=aws_iam.Effect.ALLOW, resources=[f"{assistant_table.table_arn}*"], actions=["*"]))
    if auth_key_secret:
        auth_key_secret.grant_read(role)

    # Add permissions to get secrets from AppConfigSecrets
    config_secret_arns = [
        getattr(cfg.secrets, f)
        for f in cfg.secrets.__class__.model_fields
        if f.endswith("_ARN") and getattr(cfg.secrets, f) is not None and getattr(cfg.secrets, f).startswith("arn:aws:secretsmanager")
    ]

    # Add permissions to get partner config secrets (e.g., Autentique API secrets)
    # These are loaded dynamically from partner_configs.yml based on the current stage
    partner_secret_arns = get_partner_config_secret_arns(stage)

    # Combine all secret ARNs from both config and partner configs
    all_secret_arns = config_secret_arns + partner_secret_arns

    if all_secret_arns:
        role.add_to_policy(
            aws_iam.PolicyStatement(
                effect=aws_iam.Effect.ALLOW,
                resources=all_secret_arns,
                actions=["secretsmanager:GetSecretValue"],
            )
        )

    role.add_to_policy(aws_iam.PolicyStatement(effect=aws_iam.Effect.ALLOW, resources=["*"], actions=["states:DescribeExecution"]))
    role.add_to_policy(aws_iam.PolicyStatement(effect=aws_iam.Effect.ALLOW, resources=["*"], actions=["textract:*"]))
    if cfg.external_services.LLM_LOAD_BALANCER_ROLE_ARN:
        role.add_to_policy(
            aws_iam.PolicyStatement(
                effect=aws_iam.Effect.ALLOW,
                resources=[cfg.external_services.LLM_LOAD_BALANCER_ROLE_ARN],
                actions=["sts:AssumeRole"],
            )
        )
    else:
        role.add_to_policy(
            aws_iam.PolicyStatement(
                effect=aws_iam.Effect.ALLOW,
                resources=[cfg.external_services.LLM_LOAD_BALANCER_STT_MCH_ARN],
                actions=["*"],
            )
        )
    role.add_to_policy(
        aws_iam.PolicyStatement(effect=aws_iam.Effect.ALLOW, resources=[cfg.external_services.ALERT_SNS_TOPIC_ARN], actions=["sns:Publish"])
    )
    # Add permissions to start and stop state machines (Used primarily in chat_api)
    role.add_to_policy(
        aws_iam.PolicyStatement(
            effect=aws_iam.Effect.ALLOW,
            resources=[cfg.external_services.COPILOT_API_EXECUTION_ARN],
            actions=["states:StopExecution"],
        )
    )
    role.add_to_policy(
        aws_iam.PolicyStatement(
            effect=aws_iam.Effect.ALLOW,
            resources=[cfg.external_services.CHAT_WORKER_STT_MCH_ARN],
            actions=["states:StartExecution"],
        )
    )

    role.add_to_policy(
        aws_iam.PolicyStatement(
            effect=aws_iam.Effect.ALLOW,
            resources=["*"],
            actions=[
                "athena:GetQueryResults",
                "athena:GetWorkGroup",
                "athena:GetQueryExecution",
                "athena:ListWorkGroups",
                "athena:StartQueryExecution",
                "athena:StopQueryExecution",
            ],
        )
    )

    role.add_to_policy(
        aws_iam.PolicyStatement(
            effect=aws_iam.Effect.ALLOW,
            resources=[
                "arn:aws:s3:::aws-athena-query-results-216495393214-us-east-1*",
                "arn:aws:s3:::aws-athena-query-results-216495393214-us-east-1/*",
            ],
            actions=[
                "s3:*",
            ],
        )
    )

    role.add_to_policy(
        aws_iam.PolicyStatement(
            effect=aws_iam.Effect.ALLOW,
            resources=[
                "arn:aws:s3:::lexter.data-lake*",
                "arn:aws:s3:::lexter.data-lake/*",
                "arn:aws:s3:::lexter-documents-staging/*",
                "arn:aws:s3:::lexter-documents/*",
            ],
            actions=[
                "s3:GetBucketLocation",
                "s3:GetObject",
                "s3:ListMultipartUploadParts",
                "s3:ListBucket",
            ],
        )
    )
    role.add_to_policy(
        aws_iam.PolicyStatement(
            effect=aws_iam.Effect.ALLOW,
            resources=[
                "arn:aws:glue:us-east-1:216495393214:catalog",
                "arn:aws:glue:us-east-1:216495393214:database/lexter-events-staging",
                "arn:aws:glue:us-east-1:216495393214:database/lexter-events-production",
                "arn:aws:glue:us-east-1:216495393214:database/mongo_lexter_staging",
                "arn:aws:glue:us-east-1:216495393214:database/mongo_lexter",
                "arn:aws:glue:us-east-1:216495393214:database/silver_lexter_bsp_production",
                "arn:aws:glue:us-east-1:216495393214:database/silver_langfuse",
                "arn:aws:glue:us-east-1:216495393214:table/lexter-events-staging/*",
                "arn:aws:glue:us-east-1:216495393214:table/lexter-events-production/*",
                "arn:aws:glue:us-east-1:216495393214:table/mongo_lexter_staging/*",
                "arn:aws:glue:us-east-1:216495393214:table/mongo_lexter/*",
                "arn:aws:glue:us-east-1:216495393214:table/silver_lexter_bsp_production/*",
                "arn:aws:glue:us-east-1:216495393214:table/silver_langfuse/*",
                "arn:aws:glue:us-east-1:216495393214:database/gold_lexter_events",
                "arn:aws:glue:us-east-1:216495393214:table/gold_lexter_events/*",
                "arn:aws:glue:us-east-1:216495393214:database/silver_lexter_events",
                "arn:aws:glue:us-east-1:216495393214:table/silver_lexter_events/*",
                "arn:aws:glue:us-east-1:216495393214:database/bronze_lexter_events",
                "arn:aws:glue:us-east-1:216495393214:table/bronze_lexter_events/*",
                "arn:aws:glue:us-east-1:216495393214:database/ftran_google_sheets",
                "arn:aws:glue:us-east-1:216495393214:table/ftran_google_sheets/*",
                "arn:aws:glue:us-east-1:216495393214:database/ftran_google_sheets_staging",
                "arn:aws:glue:us-east-1:216495393214:table/ftran_google_sheets_staging/*",
                "arn:aws:glue:us-east-1:216495393214:database/silver_mongo_legal_core_staging",
                "arn:aws:glue:us-east-1:216495393214:table/silver_mongo_legal_core_staging/*",
                "arn:aws:glue:us-east-1:216495393214:database/silver_mongo_legal_core_production",
                "arn:aws:glue:us-east-1:216495393214:table/silver_mongo_legal_core_production/*",
                "arn:aws:glue:us-east-1:216495393214:database/silver_lexter_copilot_assistant_staging",
                "arn:aws:glue:us-east-1:216495393214:table/silver_lexter_copilot_assistant_staging/*",
                "arn:aws:glue:us-east-1:216495393214:database/silver_lexter_copilot_assistant_production",
                "arn:aws:glue:us-east-1:216495393214:table/silver_lexter_copilot_assistant_production/*",
            ],
            actions=[
                "glue:GetTable",
                "glue:GetTables",
                "glue:GetPartition",
                "glue:GetPartitions",
                "glue:GetDatabase",
                "glue:GetDatabases",
            ],
        )
    )

    for state_machine in state_machines_map.values():
        role.add_to_policy(
            aws_iam.PolicyStatement(effect=aws_iam.Effect.ALLOW, resources=[state_machine.attr_arn], actions=["states:StartExecution"])
        )


def add_cron_to_lambda(self, name: str, handler: aws_lambda.Function, cron_expression: str) -> None:
    """Add a cron trigger to a Lambda function."""
    cron_rule = aws_events.Rule(
        self,
        f"CronRule-{name}",
        schedule=aws_events.Schedule.expression(cron_expression),
        description=f"Scheduled trigger for {name}",
    )
    cron_rule.add_target(aws_events_targets.LambdaFunction(handler))


def create_lambda(
    self,
    id_: str,
    handler_cfg: hc.HandlerCfg,
    unique_id: str,
    vpc: aws_ec2.Vpc,
    subnet: aws_ec2.PrivateSubnet,
    sg: aws_ec2.SecurityGroup,
    lambda_role: aws_iam.Role,
    ecr_repo: aws_ecr.Repository,
    environment: dict,
    stage: str,
    state_machines_map: Dict[str, aws_stepfunctions.CfnStateMachine] = {},
) -> aws_lambda.Function:
    name = f"{id_}-{handler_cfg.name}"[:64]
    environment["LAMBDA_NAME"] = f"{id_}-{handler_cfg.name}"[:64]
    for key, val in state_machines_map.items():
        environment[f"{key.upper()}_STT_MCH_ARN"] = val.attr_arn
    handler = aws_lambda.DockerImageFunction(
        self,
        name + "-lambda",
        function_name=name,
        code=aws_lambda.DockerImageCode.from_ecr(repository=ecr_repo, tag_or_digest=f"{unique_id}-{handler_cfg.name}".replace("_", "-")),
        environment=environment,
        vpc=vpc,
        vpc_subnets=subnet,
        security_groups=[sg],
        role=lambda_role,
        memory_size=handler_cfg.memory_size,
        ephemeral_storage_size=Size.gibibytes(handler_cfg.eph_storage) if handler_cfg.eph_storage else None,
        timeout=Duration.seconds(handler_cfg.timeout),
        log_retention=aws_logs.RetentionDays.ONE_MONTH if stage == "production" else aws_logs.RetentionDays.ONE_WEEK,
    )
    add_alarm_to_lambda(self, stage, name, handler)

    # Add cron triggers if configured
    if handler_cfg.cronjob_expressions:
        for i, expression in enumerate(handler_cfg.cronjob_expressions):
            cron_name = f"{name}-{i}" if len(handler_cfg.cronjob_expressions) > 1 else name
            add_cron_to_lambda(self, cron_name, handler, expression)

    CfnOutput(self, id=handler_cfg.output, value=handler.function_name).override_logical_id(handler_cfg.output)
    return handler


def add_alarm_to_lambda(self, stage: str, name: str, handler: aws_lambda.Function) -> None:
    if stage == "production":
        lambda_errors = aws_cloudwatch.Metric(
            namespace="AWS/Lambda",
            metric_name="Errors",
            dimensions_map={
                "FunctionName": handler.function_name,
            },
            statistic="sum",
            period=Duration.minutes(1),
        )

        alarm_lambda_error = aws_cloudwatch.Alarm(
            self,
            f"AlarmLambdaError[{name}]",
            alarm_name=f"[{cfg.main.SERVICE_NAME}] [{stage}] {handler.function_name} Lambda Error",
            alarm_description=f"Erro maior que 1 no lambda {handler.function_name}",
            comparison_operator=aws_cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
            threshold=1,
            evaluation_periods=1,
            metric=lambda_errors,
        )
        topic = aws_sns.Topic.from_topic_arn(self, f"TopicLambdaError[{handler.function_name}]", cfg.external_services.ALERT_SNS_TOPIC_ARN)
        alarm_lambda_error.add_alarm_action(aws_cloudwatch_actions.SnsAction(topic))


def get_state_machine(self, svc_name: str) -> aws_stepfunctions.StateMachine:
    "arn:aws:states:us-east-1:216495393214:stateMachine:question-inference-staging"
    return aws_stepfunctions.StateMachine.from_state_machine_name(self, f"{svc_name}-state-machine", svc_name)


def generate_worker_state_machine_definition(
    worker_handler_cfg: hc.HandlerCfg,
    handlers_map: Dict[str, aws_lambda.Function],
    stage: str,
) -> dict:
    CHECK_FILES = "check_files"
    WAIT_FILES = "wait_files"
    CHECK_FILES_CHOICE = "check_files_choice"
    INITIAL_WAIT = "initial_wait"
    INITIAL_WAIT_CHOICE = "initial_wait_choice"
    WORKER = worker_handler_cfg.name
    ERROR_CALLBACK = "error_callback"
    FAIL = "Fail"
    SUCCESS = "Success"
    DEFAULT_RETRY = [
        {
            "ErrorEquals": [
                "ConnectionError",
                "GeneralLLMError",
                "RateLimitError",
                "Lambda.TooManyRequestsException",
                "Lambda.ResourceNotReadyException",
                "Lambda.ServiceException",
                "Lambda.AWSLambdaException",
                "Lambda.CodeArtifactUserPendingException",
                "Lambda.EC2ThrottledException",
                "ProvisionedThroughputExceededException",
                "LimitExceededException",
                "ServiceUnavailable",
                "TooManyRequestsException",
            ],
            "BackoffRate": 2,
            "IntervalSeconds": 30,
            "MaxAttempts": 5 if stage == "production" else 2,
            "JitterStrategy": "FULL",
        },
        {
            "ErrorEquals": ["RuntimeError"],
            "BackoffRate": 2,
            "IntervalSeconds": 10,
            "MaxAttempts": 6,
            "JitterStrategy": "FULL",
        },
        {
            "ErrorEquals": ["Exception"],
            "BackoffRate": 2,
            "IntervalSeconds": 10,
            "MaxAttempts": 2,
            "JitterStrategy": "FULL",
        },
        {
            "ErrorEquals": ["States.ALL"],
            "BackoffRate": 2,
            "IntervalSeconds": 5,
            "MaxAttempts": 2,
            "JitterStrategy": "FULL",
        },
    ]
    return {
        "Comment": f"{WORKER.title()} State Machine",
        "StartAt": INITIAL_WAIT_CHOICE,
        "States": {
            INITIAL_WAIT_CHOICE: {
                "Type": "Choice",
                "Choices": [{"Variable": "$.initial_wait_seconds", "IsPresent": True, "Next": INITIAL_WAIT}],
                "Default": CHECK_FILES,
            },
            INITIAL_WAIT: {"Type": "Wait", "SecondsPath": "$.initial_wait_seconds", "Next": CHECK_FILES},
            CHECK_FILES: {
                "Type": "Task",
                "Resource": "arn:aws:states:::lambda:invoke",
                "Parameters": {
                    "Payload": {"Body.$": "$", "Context.$": "$$"},
                    "FunctionName": handlers_map[CHECK_FILES].function_arn,
                },
                "TimeoutSeconds": hc.CHECK_FILES_HANDLER_CFG.step_function_timeout,
                "ResultPath": f"$.output_{CHECK_FILES}",
                "ResultSelector": {f"{f}.$": f"$.Payload.{f}" for f in schemas.CheckFilesOutputBody.model_fields},
                "Retry": DEFAULT_RETRY,
                "Catch": [{"ErrorEquals": ["States.ALL"], "Next": ERROR_CALLBACK, "ResultPath": f"$.{CHECK_FILES}_error"}],
                "Next": CHECK_FILES_CHOICE,
            },
            WAIT_FILES: {"Type": "Wait", "Seconds": 5, "Next": CHECK_FILES},
            CHECK_FILES_CHOICE: {
                "Type": "Choice",
                "Choices": [
                    {"Variable": f"$.output_{CHECK_FILES}.status", "StringEquals": "FAILED", "Next": ERROR_CALLBACK},
                    {"Variable": f"$.output_{CHECK_FILES}.status", "StringEquals": "PROCESSED", "Next": WORKER},
                ],
                "Default": WAIT_FILES,
            },
            WORKER: {
                "Type": "Task",
                "Resource": "arn:aws:states:::lambda:invoke",
                "Parameters": {
                    "Payload": {"Body.$": "$", "Context.$": "$$"},
                    "FunctionName": handlers_map[WORKER].function_arn,
                },
                "TimeoutSeconds": worker_handler_cfg.step_function_timeout,
                "ResultPath": f"$.output_{WORKER}",
                "Retry": DEFAULT_RETRY,
                "Catch": [{"ErrorEquals": ["States.ALL"], "Next": ERROR_CALLBACK, "ResultPath": f"$.{WORKER}_error"}],
                "Next": SUCCESS,
            },
            SUCCESS: {"Type": "Succeed"},
            ERROR_CALLBACK: {
                "Type": "Task",
                "Resource": "arn:aws:states:::lambda:invoke",
                "Parameters": {
                    "Payload": {"Body.$": "$", "Context.$": "$$"},
                    "FunctionName": handlers_map[ERROR_CALLBACK].function_arn,
                },
                "TimeoutSeconds": hc.ERROR_CALLBACK_HANDLER_CFG.step_function_timeout,
                "ResultPath": f"$.output_{ERROR_CALLBACK}",
                "Retry": DEFAULT_RETRY,
                "Next": FAIL,
            },
            FAIL: {"Type": "Fail"},
        },
    }


def generate_environment(
    api_url: str,
    auth_key_secret_name: str,
    ml_worker_bucket_name: str,
    table_name: str,
    stage: str,
    front_url: Optional[str] = None,
) -> Dict[str, str]:
    environment = {
        "LOG_LEVEL": "INFO",
        "LOG_FORMAT": "lambda",
        "ENABLE_TRACER_AND_METRICS": "1",
        "STAGE": stage,
        "COPILOT_API_URL": f"https://{api_url}.{cfg.main.DOMAIN_NAME}",
        "COPILOT_AUTH_TOKEN_ARN": auth_key_secret_name,
        "BUCKET_ML_WORKER": ml_worker_bucket_name,
        "LLM_LOAD_BALANCER_STT_MCH_ARN": cfg.external_services.LLM_LOAD_BALANCER_STT_MCH_ARN,
        "ALERT_SNS_TOPIC_ARN": cfg.external_services.ALERT_SNS_TOPIC_ARN,
        "STACK_NAME": cfg.main.STACK_NAME,
    }
    if front_url:
        environment["FRONT_URL"] = f"https://{front_url}.{cfg.main.DOMAIN_NAME}"
    return environment


def generate_environment_0(
    api_url: str,
    auth_key_secret_name: str,
    ml_worker_bucket_name: str,
    table_name: str,
    qa_table_name: str,
    assistant_table_name: str,
    preprocess_lambda_arn: str,
    stage: str,
    front_url: Optional[str] = None,
) -> Dict[str, str]:
    environment = {
        "SERVICE_NAME": cfg.main.SERVICE_NAME,
        "LOG_LEVEL": "INFO" if stage == "production" else "DEBUG",
        "LOG_FORMAT": "lambda",
        "ENABLE_TRACER_AND_METRICS": "1",
        "STAGE": stage,
        "HOST": f"https://{api_url}.{cfg.main.DOMAIN_NAME}",
        "AUTH_KEY_SECRET_NAME": auth_key_secret_name,
        "BUCKET_ML_WORKER": ml_worker_bucket_name,
        "TABLE_NAME": table_name,
        "QA_TABLE_NAME": qa_table_name,
        "ASSISTANT_TABLE_NAME": assistant_table_name,
        "LLM_LOAD_BALANCER_STT_MCH_ARN": cfg.external_services.LLM_LOAD_BALANCER_STT_MCH_ARN,
        "PREPROCESS_LAMBDA_ARN": preprocess_lambda_arn,
        "ALERT_SNS_TOPIC_ARN": cfg.external_services.ALERT_SNS_TOPIC_ARN,
        "EVENTS_DELIVERY_STREAM_NAME": cfg.external_services.EVENTS_DELIVERY_STREAM_ARN,
    }
    if front_url:
        environment["FRONT_URL"] = f"https://{front_url}.{cfg.main.DOMAIN_NAME}"
    return environment


def build_state_machine_role(self, id_: str, handlers_map: Dict[str, aws_lambda.Function]) -> aws_iam.Role:
    # Create a role for the state machine
    role = aws_iam.Role(
        self,
        f"{id_}-state-machine-role",
        assumed_by=aws_iam.ServicePrincipal("states.amazonaws.com"),
        description=f"Role for {id_.title()} State Machine",
    )
    role.add_to_policy(
        aws_iam.PolicyStatement(
            effect=aws_iam.Effect.ALLOW,
            resources=["*"],
            actions=[
                "logs:CreateLogDelivery",
                "logs:GetLogDelivery",
                "logs:UpdateLogDelivery",
                "logs:DeleteLogDelivery",
                "logs:ListLogDeliveries",
                "logs:PutResourcePolicy",
                "logs:DescribeResourcePolicies",
                "logs:DescribeLogGroups",
                "states:DescribeExecution",
                "states:StopExecution",
                "states:CreateManagedRule",
                "xray:PutTraceSegments",
                "xray:PutTelemetryRecords",
                "xray:GetSamplingRules",
                "xray:GetSamplingTargets",
                "sqs:SendMessage",
            ],
        )
    )

    # Grant the state machine role permissions to invoke state machines
    role.add_to_policy(
        aws_iam.PolicyStatement(
            effect=aws_iam.Effect.ALLOW,
            resources=["arn:aws:events:us-east-1:216495393214:rule/StepFunctionsGetEventsForStepFunctionsExecutionRule"],
            actions=[
                "events:PutTargets",
                "events:PutRule",
                "events:DescribeRule",
            ],
        )
    )

    # Grant the state machine role permissions to invoke the lambda functions
    for handler in handlers_map.values():
        handler.grant_invoke(role)

    return role


def build_state_machine(
    self,
    state_machine_name: str,
    definition: dict,
    state_machine_role: aws_iam.Role,
) -> aws_stepfunctions.CfnStateMachine:
    state_machine = aws_stepfunctions.CfnStateMachine(
        self,
        f"{state_machine_name}-state-machine",
        state_machine_name=state_machine_name,
        definition=definition,
        role_arn=state_machine_role.role_arn,
        tracing_configuration=aws_stepfunctions.CfnStateMachine.TracingConfigurationProperty(enabled=True),
    )
    return state_machine


def build_api_gateway(self, id_: str, api_url: str, handler: aws_lambda.Function, stage: str) -> aws_apigateway.RestApi:
    certificate = aws_certificatemanager.Certificate.from_certificate_arn(self, "certificate", cfg.main.CERTIFICATE_ARN)
    api = aws_apigateway.RestApi(
        self,
        f"{id_}-api-gateway",
        rest_api_name=id_,
        description="{} methods.".format(id_.title()),
        deploy_options={"stage_name": "v1", "tracing_enabled": True},
        domain_name={
            "domain_name": f"{api_url}.{cfg.main.DOMAIN_NAME}",
            "certificate": certificate,
        },
    )

    resource = api.root.add_resource("{proxy+}")
    resource.add_method("ANY", aws_apigateway.LambdaIntegration(handler))

    hosted_zone = aws_route53.HostedZone.from_lookup(self, "hosted-zone", domain_name=cfg.main.DOMAIN_NAME)
    target = aws_route53.RecordTarget.from_alias(aws_route53_targets.ApiGateway(api))
    route_53 = aws_route53.ARecord(self, "route53-alias", zone=hosted_zone, record_name=api_url, target=target)

    CfnOutput(self, id=cfg.api.API_URL_OUTPUT, value=f"https://{api_url}.{cfg.main.DOMAIN_NAME}").override_logical_id(cfg.api.API_URL_OUTPUT)
    return api, route_53


def build_monitoring(self, api: aws_apigateway.RestApi, stage: str) -> Tuple[aws_apigateway.RestApi, aws_route53.ARecord]:
    # TopicApiGateway5xxError
    metric_500_errors = aws_cloudwatch.Metric(
        namespace="AWS/ApiGateway",
        metric_name="5XXError",
        dimensions_map={
            "ApiName": api.rest_api_name,
        },
        statistic="sum",
        period=Duration.minutes(1),
    )
    alarm_5xx = aws_cloudwatch.Alarm(
        self,
        "AlarmApiGateway5xx",
        alarm_name=f"[{cfg.main.SERVICE_NAME}] [{stage}] HTTP 5xx Errors",
        alarm_description="Erros HTTP 5xx maior/igual a 1",
        comparison_operator=aws_cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
        threshold=1,
        evaluation_periods=1,
        metric=metric_500_errors,
    )
    topic = aws_sns.Topic.from_topic_arn(self, "TopicApiGateway5xxError", cfg.external_services.ALERT_SNS_TOPIC_ARN)
    alarm_5xx.add_alarm_action(aws_cloudwatch_actions.SnsAction(topic))

    # MaxLatency>10secs
    max_latency_errors = aws_cloudwatch.Metric(
        namespace="AWS/ApiGateway",
        metric_name="Latency",
        dimensions_map={
            "ApiName": api.rest_api_name,
        },
        statistic="max",
        period=Duration.minutes(1),
    )
    alarm_max_latency = aws_cloudwatch.Alarm(
        self,
        "AlarmApiGatewayMaxLatency",
        alarm_name=f"[{cfg.main.SERVICE_NAME}] [{stage}] Max Latency Error",
        alarm_description="Latencia maxima > 20 segundos" if stage == "production" else "Latencia maxima > 30 segundos",
        comparison_operator=aws_cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
        threshold=20 * 1000 if stage == "production" else 30 * 1000,  # 10 seconds
        evaluation_periods=1,
        metric=max_latency_errors,
    )
    topic = aws_sns.Topic.from_topic_arn(self, "TopicApiGatewayMaxLatencyError", cfg.external_services.ALERT_SNS_TOPIC_ARN)
    alarm_max_latency.add_alarm_action(aws_cloudwatch_actions.SnsAction(topic))


def build_front_route_53(self, front_url: str, service: aws_ecs_patterns.ApplicationLoadBalancedFargateService) -> aws_route53.ARecord:
    hosted_zone = aws_route53.HostedZone.from_lookup(self, "hosted-zone-front", domain_name=cfg.main.DOMAIN_NAME)
    target = aws_route53.RecordTarget.from_alias(aws_route53_targets.LoadBalancerTarget(service.load_balancer))
    route_53 = aws_route53.ARecord(self, "route53-alias-front", zone=hosted_zone, record_name=front_url, target=target)

    CfnOutput(self, id=cfg.front.FRONT_URL_OUTPUT, value=f"https://{front_url}.{cfg.main.DOMAIN_NAME}").override_logical_id(
        cfg.front.FRONT_URL_OUTPUT
    )
    return route_53


def get_auth_key_secret(self, svc_name: str) -> aws_secretsmanager.Secret:
    auth_key_secret = aws_secretsmanager.Secret.from_secret_name_v2(self, svc_name + "-internal-ops-auth-secret", secret_name=svc_name)
    return auth_key_secret


def get_api_url(svc_name: str, stage: str) -> str:
    url = cfg.main.SERVICE_NAME if stage == "production" else svc_name
    return url


def get_front_url(svc_name: str, stage: str) -> str:
    url = cfg.main.SERVICE_NAME if stage == "production" else svc_name
    return url.replace("-api", "")


def get_image(ecr_repo: aws_ecr.Repository, tag: str) -> aws_ecs.ContainerImage:
    image = aws_ecs.ContainerImage.from_ecr_repository(repository=ecr_repo, tag=tag)
    return image


def build_fargate_service(
    self,
    id_: str,
    cluster: aws_ecs.Cluster,
    image: aws_ecs.ContainerImage,
    environment: Dict[str, str],
    stage: str,
) -> aws_ecs_patterns.ApplicationLoadBalancedFargateService:
    certificate = aws_certificatemanager.Certificate.from_certificate_arn(self, "certificate", cfg.main.CERTIFICATE_ARN)
    fargate_service = aws_ecs_patterns.ApplicationLoadBalancedFargateService(
        self,
        id_ + "-service",
        cluster=cluster,
        service_name=cfg.front.SERVICE_NAME,
        cpu=cfg.front.DEFAULT_FARGATE_CPU,
        desired_count=cfg.front.DEFAULT_FARGATE_DESIRED_COUNT,  # Default is 1
        task_image_options=aws_ecs_patterns.ApplicationLoadBalancedTaskImageOptions(
            image=image,
            container_name=id_,
            container_port=cfg.front.DEFAULT_FARGATE_CONTAINER_PORT,
            environment=environment,
        ),
        memory_limit_mib=cfg.front.DEFAULT_FARGATE_MEMORY_LIMIT_MIB,
        public_load_balancer=True,
        certificate=certificate,
        circuit_breaker=aws_ecs.DeploymentCircuitBreaker(rollback=True),
        propagate_tags=aws_ecs.PropagatedTagSource.TASK_DEFINITION,
        # protocol= aws_elbv2.ApplicationProtocol.HTTPS  # Changed to use protocol HTTPS
    )
    return fargate_service


def get_table(self, svc_name: str) -> aws_dynamodb.ITable:
    table = aws_dynamodb.Table.from_table_name(
        self,
        svc_name + "-ddb",
        table_name=cfg.table.NAME,
    )
    return table


def get_qa_table(self, svc_name: str) -> aws_dynamodb.ITable:
    table = aws_dynamodb.Table.from_table_name(
        self,
        svc_name + "-qa-ddb",
        table_name=cfg.qa_table.NAME,
    )
    return table


def get_assistant_table(self, svc_name: str) -> aws_dynamodb.ITable:
    table = aws_dynamodb.Table.from_table_name(
        self,
        svc_name + "-assistant-ddb",
        table_name=cfg.assistant_table.NAME,
    )
    return table


def build_table(self, svc_name: str, is_dev: bool) -> aws_dynamodb.Table:
    table = aws_dynamodb.Table(
        self,
        svc_name + "-ddb",
        table_name=cfg.table.NAME,
        partition_key=aws_dynamodb.Attribute(name=lc_ct.PK, type=aws_dynamodb.AttributeType.STRING),
        sort_key=aws_dynamodb.Attribute(name=lc_ct.SK, type=aws_dynamodb.AttributeType.STRING),
        billing_mode=aws_dynamodb.BillingMode.PAY_PER_REQUEST,
        point_in_time_recovery_specification=aws_dynamodb.PointInTimeRecoverySpecification(point_in_time_recovery_enabled=True),
        deletion_protection=False if is_dev else True,
        removal_policy=RemovalPolicy.DESTROY if is_dev else RemovalPolicy.RETAIN,
    )

    table.add_global_secondary_index(
        index_name=lc_ct.GSI1,
        partition_key=aws_dynamodb.Attribute(name=lc_ct.GSI1_PK, type=aws_dynamodb.AttributeType.STRING),
        sort_key=aws_dynamodb.Attribute(name=lc_ct.GSI1_SK, type=aws_dynamodb.AttributeType.STRING),
        projection_type=aws_dynamodb.ProjectionType.ALL,
    )

    return table


def build_qa_table(self, svc_name: str, is_dev: bool) -> aws_dynamodb.Table:
    table = aws_dynamodb.Table(
        self,
        svc_name + "-qa-ddb",
        table_name=cfg.qa_table.NAME,
        partition_key=aws_dynamodb.Attribute(name=lc_ct.PK, type=aws_dynamodb.AttributeType.STRING),
        sort_key=aws_dynamodb.Attribute(name=lc_ct.SK, type=aws_dynamodb.AttributeType.STRING),
        billing_mode=aws_dynamodb.BillingMode.PAY_PER_REQUEST,
        point_in_time_recovery_specification=aws_dynamodb.PointInTimeRecoverySpecification(point_in_time_recovery_enabled=True),
        deletion_protection=False if is_dev else True,
        removal_policy=RemovalPolicy.DESTROY if is_dev else RemovalPolicy.RETAIN,
    )

    table.add_global_secondary_index(
        index_name=lc_ct.GSI1,
        partition_key=aws_dynamodb.Attribute(name=lc_ct.GSI1_PK, type=aws_dynamodb.AttributeType.STRING),
        sort_key=aws_dynamodb.Attribute(name=lc_ct.GSI1_SK, type=aws_dynamodb.AttributeType.STRING),
        projection_type=aws_dynamodb.ProjectionType.ALL,
    )

    return table


def build_assistant_table(self, svc_name: str, is_dev: bool) -> aws_dynamodb.Table:
    table = aws_dynamodb.Table(
        self,
        svc_name + "-assistant-ddb",
        table_name=cfg.assistant_table.NAME,
        partition_key=aws_dynamodb.Attribute(name=lc_ct.PK, type=aws_dynamodb.AttributeType.STRING),
        sort_key=aws_dynamodb.Attribute(name=lc_ct.SK, type=aws_dynamodb.AttributeType.STRING),
        billing_mode=aws_dynamodb.BillingMode.PAY_PER_REQUEST,
        point_in_time_recovery_specification=aws_dynamodb.PointInTimeRecoverySpecification(point_in_time_recovery_enabled=True),
        deletion_protection=False if is_dev else True,
        removal_policy=RemovalPolicy.DESTROY if is_dev else RemovalPolicy.RETAIN,
    )

    table.add_global_secondary_index(
        index_name=lc_ct.GSI1,
        partition_key=aws_dynamodb.Attribute(name=lc_ct.GSI1_PK, type=aws_dynamodb.AttributeType.STRING),
        sort_key=aws_dynamodb.Attribute(name=lc_ct.GSI1_SK, type=aws_dynamodb.AttributeType.STRING),
        projection_type=aws_dynamodb.ProjectionType.ALL,
    )

    return table


def create_job_lambda(
    self,
    id_: str,
    job_config: JobConfig,
    unique_id: str,
    vpc: aws_ec2.Vpc,
    subnet: aws_ec2.SubnetSelection,
    sg: aws_ec2.SecurityGroup,
    role: aws_iam.Role,
    environment: dict,
    stage: str,
    ecr_repo: aws_ecr.Repository,
) -> aws_lambda.Function:
    """Create a Lambda function for a job using JobConfig."""
    # Convert job name for ECR tag (underscores to hyphens)
    tag_name = job_config.name.replace("_", "-")
    name = f"{id_}-{job_config.name}"[:64]
    environment["LAMBDA_NAME"] = name

    # Create from ECR repo
    handler = aws_lambda.DockerImageFunction(
        self,
        f"{name}-lambda",
        function_name=name,
        code=aws_lambda.DockerImageCode.from_ecr(repository=ecr_repo, tag_or_digest=f"{unique_id}-{tag_name}"),
        environment=environment,
        vpc=vpc,
        vpc_subnets=subnet,
        security_groups=[sg],
        role=role,
        memory_size=job_config.memory_size,
        ephemeral_storage_size=Size.gibibytes(job_config.eph_storage) if job_config.eph_storage else None,
        timeout=Duration.seconds(job_config.timeout),
        log_retention=aws_logs.RetentionDays.ONE_MONTH if stage == "production" else aws_logs.RetentionDays.ONE_WEEK,
    )

    # Add access to shared resources from JobConfigSharedResources
    shared_resources = cfg.jobs.shared_resources

    # Add S3 access for job shared resources
    bucket_resources = []
    for field_name, field_val in shared_resources.__dict__.items():
        if field_name.endswith("_BUCKET_NAME") and field_val:
            bucket_resources.extend(
                [
                    f"arn:aws:s3:::{field_val}",
                    f"arn:aws:s3:::{field_val}/*",
                ]
            )

    if bucket_resources:
        handler.add_to_role_policy(
            aws_iam.PolicyStatement(
                effect=aws_iam.Effect.ALLOW,
                resources=bucket_resources,
                actions=[
                    "s3:AbortMultipartUpload",
                    "s3:GetBucketLocation",
                    "s3:GetObject",
                    "s3:ListBucket",
                    "s3:ListMultipartUploadParts",
                    "s3:PutObject",
                ],
            )
        )

    # Add DynamoDB access for shared tables
    for field_name, field_val in shared_resources.__dict__.items():
        if field_name.endswith("_TABLE_NAME") and field_val:
            handler.add_to_role_policy(
                aws_iam.PolicyStatement(
                    effect=aws_iam.Effect.ALLOW,
                    resources=[f"arn:aws:dynamodb:*:*:table/{field_val}"],
                    actions=[
                        "dynamodb:List*",
                        "dynamodb:DescribeReservedCapacity*",
                        "dynamodb:DescribeLimits",
                        "dynamodb:DescribeTimeToLive",
                        "dynamodb:BatchGet*",
                        "dynamodb:DescribeStream",
                        "dynamodb:DescribeTable",
                        "dynamodb:Get*",
                        "dynamodb:Query",
                        "dynamodb:Scan",
                        "dynamodb:UpdateItem",
                        "dynamodb:PutItem",
                    ],
                )
            )

    # Add CloudWatch alarm
    add_alarm_to_lambda(self, stage, name, handler)

    # Add cron trigger if configured
    if job_config.cronjob_expressions:
        for i, expression in enumerate(job_config.cronjob_expressions):
            cron_name = f"{name}-{i}" if len(job_config.cronjob_expressions) > 1 else name
            add_cron_to_lambda(self, cron_name, handler, expression)

    aws_cdk.CfnOutput(self, id=job_config.output, value=handler.function_name).override_logical_id(job_config.output)

    return handler

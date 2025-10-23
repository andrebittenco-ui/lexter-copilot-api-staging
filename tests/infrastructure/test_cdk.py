import os

from aws_cdk import App, Environment
from aws_cdk.assertions import Template
from boto3 import client, session

from cdk.stacks import db_stack, ecr_repo_stack, front_stack, jobs_stack, main_stack, qa_stack
from lexter_copilot.core.config import cfg

account = client("sts").get_caller_identity()["Account"]
region = session.Session().region_name
env = Environment(
    account=os.environ.get("AWS_DEFAULT_ACCOUNT", account),
    region=os.environ.get("AWS_DEFAULT_REGION", region),
)


def test_ecr_repo_stack():
    """Test ECR repository stack synthesis."""
    app = App()
    svc_name = "service-test"

    ecr_repo_stack_ = ecr_repo_stack.EcrRepoStack(app, svc_name + "-ecr", svc_name, env=env)
    template = Template.from_stack(ecr_repo_stack_)

    expected_resources = {
        "AWS::ECR::Repository": 1,
    }
    for resource_type, count in expected_resources.items():
        template.resource_count_is(resource_type, count)


def test_main_stack():
    """Test main API stack synthesis."""
    app = App()
    svc_name = "service-test"
    stage = "sandbox"
    github_sha = "github_sha"

    main_stack_ = main_stack.MainStack(app, svc_name, github_sha, svc_name, stage, env=env)
    template = Template.from_stack(main_stack_)

    expected_resources = {
        "AWS::SecretsManager::Secret": 1,
        "AWS::EC2::SecurityGroup": 1,
        "AWS::IAM::Role": 5,
        "AWS::Lambda::Function": 5,
        "AWS::StepFunctions::StateMachine": 1,
        "AWS::ApiGateway::RestApi": 1,
        "AWS::Route53::RecordSet": 1,
    }
    for resource_type, count in expected_resources.items():
        template.resource_count_is(resource_type, count)


def test_front_stack():
    """Test frontend stack synthesis."""
    app = App()
    svc_name = "service-test"
    stage = "sandbox"
    github_sha = "github_sha"

    front_stack_ = front_stack.FrontStack(app, f"{svc_name}-front", svc_name, github_sha, stage, env=env)
    template = Template.from_stack(front_stack_)

    expected_resources = {
        "AWS::ECS::Cluster": 0,
        "AWS::ECS::Service": 1,
        "AWS::ECS::TaskDefinition": 1,
        "AWS::ElasticLoadBalancingV2::LoadBalancer": 1,
        "AWS::IAM::Role": 2,
        "AWS::Route53::RecordSet": 1,
    }
    for resource_type, count in expected_resources.items():
        template.resource_count_is(resource_type, count)


def test_db_stack():
    """Test database stack synthesis."""
    app = App()
    svc_name = "service-test"
    stage = "sandbox"

    db_stack_ = db_stack.DBStack(app, f"{svc_name}-db", svc_name, stage, env=env)
    template = Template.from_stack(db_stack_)

    expected_resources = {
        "AWS::DynamoDB::Table": 2,
    }
    for resource_type, count in expected_resources.items():
        template.resource_count_is(resource_type, count)


def test_qa_stack():
    """Test QA stack synthesis."""
    app = App()
    svc_name = "service-test"
    stage = "sandbox"

    qa_stack_ = qa_stack.QAStack(app, f"{svc_name}-qa-db", svc_name, stage, env=env)
    template = Template.from_stack(qa_stack_)

    expected_resources = {
        "AWS::DynamoDB::Table": 1,
    }
    for resource_type, count in expected_resources.items():
        template.resource_count_is(resource_type, count)


def test_jobs_stack():
    """Test jobs stack synthesis if enabled."""
    if not cfg.jobs:
        return

    app = App()
    svc_name = "service-test"
    stage = "sandbox"
    github_sha = "github_sha"

    jobs_stack_ = jobs_stack.JobsStack(app, f"{svc_name}-jobs", github_sha, svc_name, stage, env=env)
    template = Template.from_stack(jobs_stack_)

    has_jobs = len(cfg.jobs.enabled_jobs) > 0
    expected_resources = {
        "AWS::IAM::Role": 1 + (1 if has_jobs else 0),
        "AWS::Lambda::Function": len(cfg.jobs.enabled_jobs) + (1 if has_jobs else 0),
        "AWS::EC2::SecurityGroup": 1,
    }
    for resource_type, count in expected_resources.items():
        template.resource_count_is(resource_type, count)

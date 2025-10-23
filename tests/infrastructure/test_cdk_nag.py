import os

from aws_cdk import App, Aspects, Environment
from boto3 import client, session
from cdk_nag import AwsSolutionsChecks, HIPAASecurityChecks

from cdk.stacks import db_stack, ecr_repo_stack, front_stack, jobs_stack, main_stack, qa_stack
from lexter_copilot.core.config import cfg

account = client("sts").get_caller_identity()["Account"]
region = session.Session().region_name
env = Environment(
    account=os.environ.get("AWS_DEFAULT_ACCOUNT", account),
    region=os.environ.get("AWS_DEFAULT_REGION", region),
)


def test_ecr_repo_stack_aws_solutions():
    """Test ECR repository stack with AWS Solutions checks."""
    app = App()
    svc_name = "service-test"

    ecr_repo_stack_ = ecr_repo_stack.EcrRepoStack(app, svc_name + "-ecr", svc_name, env=env)
    Aspects.of(ecr_repo_stack_).add(AwsSolutionsChecks(verbose=True))


def test_main_stack_aws_solutions():
    """Test main API stack with AWS Solutions checks."""
    app = App()
    svc_name = "service-test"
    stage = "sandbox"

    main_stack_ = main_stack.MainStack(app, svc_name, "github_sha", svc_name, stage, env=env)
    Aspects.of(main_stack_).add(AwsSolutionsChecks(verbose=True))


def test_front_stack_aws_solutions():
    """Test frontend stack with AWS Solutions checks."""
    app = App()
    svc_name = "service-test"
    stage = "sandbox"

    front_stack_ = front_stack.FrontStack(app, f"{svc_name}-front", svc_name, "github_sha", stage, env=env)
    Aspects.of(front_stack_).add(AwsSolutionsChecks(verbose=True))


def test_db_stack_aws_solutions():
    """Test database stack with AWS Solutions checks."""
    app = App()
    svc_name = "service-test"
    stage = "sandbox"

    db_stack_ = db_stack.DBStack(app, f"{svc_name}-db", svc_name, stage, env=env)
    Aspects.of(db_stack_).add(AwsSolutionsChecks(verbose=True))


def test_qa_stack_aws_solutions():
    """Test QA stack with AWS Solutions checks."""
    app = App()
    svc_name = "service-test"
    stage = "sandbox"

    qa_stack_ = qa_stack.QAStack(app, f"{svc_name}-qa-db", svc_name, stage, env=env)
    Aspects.of(qa_stack_).add(AwsSolutionsChecks(verbose=True))


def test_jobs_stack_aws_solutions():
    """Test jobs stack with AWS Solutions checks if enabled."""
    if not cfg.jobs:
        return

    app = App()
    svc_name = "service-test"
    stage = "sandbox"

    jobs_stack_ = jobs_stack.JobsStack(app, f"{svc_name}-jobs", "github_sha", svc_name, stage, env=env)
    Aspects.of(jobs_stack_).add(AwsSolutionsChecks(verbose=True))


def test_ecr_repo_stack_hipaa():
    """Test ECR repository stack with HIPAA Security checks."""
    app = App()
    svc_name = "service-test"

    ecr_repo_stack_ = ecr_repo_stack.EcrRepoStack(app, svc_name + "-ecr", svc_name, env=env)
    Aspects.of(ecr_repo_stack_).add(HIPAASecurityChecks(verbose=True))


def test_main_stack_hipaa():
    """Test main API stack with HIPAA Security checks."""
    app = App()
    svc_name = "service-test"
    stage = "sandbox"

    main_stack_ = main_stack.MainStack(app, svc_name, "github_sha", svc_name, stage, env=env)
    Aspects.of(main_stack_).add(HIPAASecurityChecks(verbose=True))


def test_front_stack_hipaa():
    """Test frontend stack with HIPAA Security checks."""
    app = App()
    svc_name = "service-test"
    stage = "sandbox"

    front_stack_ = front_stack.FrontStack(app, f"{svc_name}-front", svc_name, "github_sha", stage, env=env)
    Aspects.of(front_stack_).add(HIPAASecurityChecks(verbose=True))


def test_db_stack_hipaa():
    """Test database stack with HIPAA Security checks."""
    app = App()
    svc_name = "service-test"
    stage = "sandbox"

    db_stack_ = db_stack.DBStack(app, f"{svc_name}-db", svc_name, stage, env=env)
    Aspects.of(db_stack_).add(HIPAASecurityChecks(verbose=True))


def test_qa_stack_hipaa():
    """Test QA stack with HIPAA Security checks."""
    app = App()
    svc_name = "service-test"
    stage = "sandbox"

    qa_stack_ = qa_stack.QAStack(app, f"{svc_name}-qa-db", svc_name, stage, env=env)
    Aspects.of(qa_stack_).add(HIPAASecurityChecks(verbose=True))


def test_jobs_stack_hipaa():
    """Test jobs stack with HIPAA Security checks if enabled."""
    if not cfg.jobs:
        return

    app = App()
    svc_name = "service-test"
    stage = "sandbox"

    jobs_stack_ = jobs_stack.JobsStack(app, f"{svc_name}-jobs", "github_sha", svc_name, stage, env=env)
    Aspects.of(jobs_stack_).add(HIPAASecurityChecks(verbose=True))

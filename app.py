#!/usr/bin/env python3
import os
import uuid

from aws_cdk import App, Environment, Tags
from boto3 import client, session

from cdk.stacks import db_stack, ecr_repo_stack, front_stack, jobs_stack, main_stack, qa_stack
from lexter_copilot.core.config import cfg

stage = os.environ.get("STAGE", "sandbox")
ENV = Environment(
    account=os.environ.get("AWS_DEFAULT_ACCOUNT", client("sts").get_caller_identity()["Account"]),
    region=os.environ.get("AWS_DEFAULT_REGION", session.Session().region_name),
)
app = App()
unique_id = os.environ.get("GITHUB_SHA", uuid.uuid4().hex[:8])
svc_name = cfg.main.STACK_NAME

ecr_repo_stack_ = ecr_repo_stack.EcrRepoStack(app, svc_name + "-ecr", svc_name, env=ENV)
main_stack_ = main_stack.MainStack(app, svc_name, unique_id, svc_name, stage, env=ENV)
front_stack_ = front_stack.FrontStack(app, svc_name + "-front", svc_name, unique_id, stage, env=ENV)
db_stack_ = db_stack.DBStack(app, svc_name + "-db", svc_name, stage, env=ENV)
qa_stack_ = qa_stack.QAStack(app, svc_name + "-qa", svc_name, stage, env=ENV)

stacks = [ecr_repo_stack_, main_stack_, front_stack_, db_stack_, qa_stack_]

if cfg.jobs:
    jobs_stack_ = jobs_stack.JobsStack(app, svc_name + "-jobs", unique_id, svc_name, stage, env=ENV)
    stacks.append(jobs_stack_)

for stack_ in stacks:
    Tags.of(stack_).add("lexter:area", "nlp")
    Tags.of(stack_).add("lexter:project", cfg.main.SERVICE_NAME)
    Tags.of(stack_).add("lexter:environment", stage.lower())

app.synth()

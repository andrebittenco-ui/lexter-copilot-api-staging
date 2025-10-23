#!/usr/bin/env python3
"""
Script to update ECS service desired count.
Used for cost optimization after deployment.
"""
import argparse
import sys

import boto3
from botocore.exceptions import ClientError

from lexter_copilot.core.config import cfg


def update_service_count(
    cluster_name: str,
    service_name: str,
    desired_count: int,
    region: str = "us-east-1",
) -> bool:
    """
    Update ECS service desired count.

    Args:
        cluster_name: Name of the ECS cluster
        service_name: Name of the ECS service
        desired_count: Desired number of tasks
        region: AWS region

    Returns:
        bool: True if successful, False otherwise
    """
    try:
        client = boto3.client("ecs", region_name=region)

        # Get current service status
        response = client.describe_services(cluster=cluster_name, services=[service_name])

        if not response["services"]:
            print(f"ERROR: Service {service_name} not found in cluster {cluster_name}")
            return False

        service = response["services"][0]
        current_count = service["desiredCount"]

        print(f"Current desired count: {current_count}")
        print(f"Updating to desired count: {desired_count}")

        # Update service desired count
        client.update_service(cluster=cluster_name, service=service_name, desiredCount=desired_count)

        print(f"✅ Successfully updated service {service_name} desired count to {desired_count}")
        return True

    except ClientError as e:
        print(f"ERROR: AWS API error: {e}")
        return False
    except Exception as e:
        print(f"ERROR: Unexpected error: {e}")
        return False


def update_service_count_for_cfg(desired_count: int) -> bool:
    """
    Update ECS service desired count for a given stage using configuration.

    Args:
        desired_count: Desired number of tasks

    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Check if cost optimization is enabled for this stage
        if not cfg.front.COST_OPTIMIZATION_ENABLED:
            print(f"Cost optimization disabled for stage '{cfg.STAGE}'. Skipping service scaling.")
            return True

        cluster_name = cfg.main.ECS_CLUSTER_NAME
        service_name = cfg.front.SERVICE_NAME
        region = cfg.main.AWS_DEFAULT_REGION
        # Update service count
        return update_service_count(cluster_name, service_name, desired_count, region)

    except Exception as e:
        print(f"ERROR: Could not update service count for stage '{cfg.STAGE}': {e}")
        return False


def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(description="Update ECS service desired count")
    parser.add_argument(
        "--desired-count",
        type=int,
        required=True,
        help="Desired number of tasks (0 for cost optimization)",
    )
    parser.add_argument("--stage", type=str, default="staging", help="Environment stage (default: staging)")
    parser.add_argument("--cluster", type=str, help="ECS cluster name (optional, auto-detected if not provided)")
    parser.add_argument("--service", type=str, help="ECS service name (optional, auto-detected if not provided)")
    parser.add_argument("--region", type=str, default="us-east-1", help="AWS region (default: us-east-1)")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be done without making changes")
    parser.add_argument("--use-config", action="store_true", help="Use configuration-based approach (simplified)")

    args = parser.parse_args()

    # Validate desired count
    if args.desired_count < 0:
        print("ERROR: desired-count must be non-negative")
        sys.exit(1)

    return args


def run_with_config(args):
    """Run service update using configuration-based approach"""
    if args.dry_run:
        print(f"DRY RUN: Would update service for stage '{args.stage}' to desired count {args.desired_count}")
        return

    success = update_service_count_for_cfg(args.desired_count)
    if not success:
        sys.exit(1)
    print("✅ Operation completed successfully")


def run_with_args(args):
    """Run service update using command line arguments"""
    # Check if cost optimization is enabled for this stage
    try:
        if not cfg.front.COST_OPTIMIZATION_ENABLED:
            print(f"Cost optimization disabled for stage '{args.stage}'. Skipping service scaling.")
            return
    except Exception as e:
        print(f"WARNING: Could not check cost optimization setting: {e}")
        print("Proceeding with service scaling...")

    # Get cluster and service names
    if args.cluster and args.service:
        cluster_name = args.cluster
        service_name = args.service
    else:
        cluster_name = cfg.main.ECS_CLUSTER_NAME
        service_name = cfg.front.SERVICE_NAME

    print(f"Stage: {args.stage}")
    print(f"Cluster: {cluster_name}")
    print(f"Service: {service_name}")
    print(f"Region: {args.region}")

    if args.dry_run:
        print(f"DRY RUN: Would update service {service_name} to desired count {args.desired_count}")
        return

    # Update service count
    success = update_service_count(cluster_name, service_name, args.desired_count, args.region)

    if not success:
        sys.exit(1)

    print("✅ Operation completed successfully")


def main():
    args = parse_args()

    if args.use_config:
        run_with_config(args)
    else:
        run_with_args(args)


if __name__ == "__main__":
    main()

import asyncio
from concurrent.futures import ThreadPoolExecutor

import boto3


async def increase_ecs_tasks(cluster_name: str, service_name: str, desired_count: int = 10):
    """
    Updates an ECS service to increase the number of running tasks.

    Args:
        cluster_name: Name of the ECS cluster
        service_name: Name of the ECS service to update
        desired_count: Desired number of tasks to run (default 10)
    """
    print(f"Starting to update service {service_name} in cluster {cluster_name}")
    try:
        # Create ECS client
        ecs_client = boto3.client("ecs")

        # Run sync operations in thread pool
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as pool:
            # Update the service
            response = await loop.run_in_executor(
                pool, lambda: ecs_client.update_service(cluster=cluster_name, service=service_name, desiredCount=desired_count)
            )

            print(f"Updating service {service_name} in cluster {cluster_name}")
            print(f"Setting desired task count to {desired_count}")

            # Wait for service to stabilize
            waiter = ecs_client.get_waiter("services_stable")
            await loop.run_in_executor(
                pool, lambda: waiter.wait(cluster=cluster_name, services=[service_name], WaiterConfig={"Delay": 15, "MaxAttempts": 40})
            )

        print(f"Service {service_name} successfully updated")
        return response

    except Exception as e:
        print(f"Error updating ECS service: {str(e)}")
        raise


async def update_litellm_to_10():
    """Updates the litellm staging service to 10 tasks"""
    cluster = "ecs-infra-ecs-cluster-staging"
    service = "lite_llm_api_staging"
    await increase_ecs_tasks(cluster, service, 10)


async def update_langfuse_to_5():
    """Updates the langfuse production service to 5 tasks"""
    cluster = "ecs-infra-ecs-cluster-production"
    service = "langfuse-server-production"
    await increase_ecs_tasks(cluster, service, 5)


if __name__ == "__main__":
    # Run both updates concurrently
    async def main():
        await asyncio.gather(update_litellm_to_10(), update_langfuse_to_5())

    asyncio.run(main())

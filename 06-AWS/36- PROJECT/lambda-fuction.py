import logging
import boto3
import json

logger = logging.getLogger()
logger.setLevel(logging.INFO)

asg_client = boto3.client("autoscaling")

original_desired_capacity = 1


def lambda_handler(event, context):
    logger.info("Received event:")
    logger.info(json.dumps(event))

    # Check if event has detail section
    if "detail" not in event:
        logger.error("Missing 'detail' in event.")
        return {
            "statusCode": 400,
            "body": "Missing 'detail' in event. This Lambda expects an EventBridge Auto Scaling event."
        }

    detail = event["detail"]

    # Check if AutoScalingGroupName exists
    if "AutoScalingGroupName" not in detail:
        logger.error("Missing AutoScalingGroupName in event detail.")
        return {
            "statusCode": 400,
            "body": "Missing AutoScalingGroupName in event detail."
        }

    autoscaling_group_name = detail["AutoScalingGroupName"]
    event_description = event.get("detail-type", "Unknown Event")

    logger.info(
        f"Received {event_description} event for Auto Scaling Group: {autoscaling_group_name}"
    )

    # Get ASG details
    response = asg_client.describe_auto_scaling_groups(
        AutoScalingGroupNames=[autoscaling_group_name]
    )

    if not response["AutoScalingGroups"]:
        logger.error(f"Auto Scaling Group not found: {autoscaling_group_name}")
        return {
            "statusCode": 404,
            "body": f"Auto Scaling Group not found: {autoscaling_group_name}"
        }

    asg = response["AutoScalingGroups"][0]

    new_min_size = asg["MinSize"]
    new_max_size = asg["MaxSize"]
    new_desired_size = asg["DesiredCapacity"]

    logger.info(f"Current Desired Capacity: {new_desired_size}")
    logger.info(f"Current Min Size: {new_min_size}")
    logger.info(f"Current Max Size: {new_max_size}")

    # Get ASG tags
    tags_response = asg_client.describe_tags(
        Filters=[
            {
                "Name": "auto-scaling-group",
                "Values": [autoscaling_group_name]
            }
        ]
    )

    env_value = None

    for tag in tags_response["Tags"]:
        if tag["Key"] == "env":
            env_value = tag["Value"]
            break

    if env_value == "prd":
        logger.info("Production Auto Scaling Group detected.")

        if new_desired_size != original_desired_capacity:
            logger.info(
                f"Resetting {autoscaling_group_name} desired capacity from {new_desired_size} to {original_desired_capacity}."
            )

            asg_client.set_desired_capacity(
                AutoScalingGroupName=autoscaling_group_name,
                DesiredCapacity=original_desired_capacity,
                HonorCooldown=False
            )

            return {
                "statusCode": 200,
                "body": f"Production ASG reset to desired capacity {original_desired_capacity}."
            }

        else:
            logger.info("Desired capacity is already correct. No action needed.")
            return {
                "statusCode": 200,
                "body": "Desired capacity is already correct. No action needed."
            }

    elif env_value == "dev":
        logger.info("Development Auto Scaling Group detected. No action taken.")
        return {
            "statusCode": 200,
            "body": "Development ASG detected. No action taken."
        }

    else:
        logger.warning(
            f"Required env tag not found or invalid for ASG: {autoscaling_group_name}"
        )
        return {
            "statusCode": 200,
            "body": "No valid env tag found. No action taken."
        }
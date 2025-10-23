import json
from typing import Optional, Union

import boto3

from lexter_copilot import enums
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.lexter_events.schemas import Event
from lexter_copilot.external_services.sns_alerts import publish_alert
from lexter_copilot.schemas.base import HeaderArgs


# TODO: Move to external_services.lexter_events
def send_event(
    header_args: HeaderArgs,
    action: Union[enums.Action, str],
    sub_action: Union[enums.SubAction, str],
    external_id: Optional[str] = None,
    payload: Optional[dict] = None,
) -> None:
    try:
        firehose_client = boto3.client("firehose")
        l_event = Event(
            **{
                **header_args.model_dump(),
                "action": action,
                "sub_action": sub_action,
                "source": cfg.LAMBDA_NAME,
                "payload": payload,
                "external_id": external_id,
            }
        )
        l_event.product = l_event.product or "unknown"
        l_event.user_id = l_event.user_id or "unknown"
        stream_name = cfg.external_services.EVENTS_DELIVERY_STREAM_ARN.split(":deliverystream/")[1]
        response = firehose_client.put_record(
            DeliveryStreamName=stream_name,
            Record={"Data": l_event.model_dump_json(exclude_none=True)},
        )
        logger.info(f"Event sent to firehose: {response}")
    except Exception as e:
        logger.warning(f"Error sending event to firehose: {e}")
        sns_client = boto3.client("sns")
        input_str = json.dumps(
            {
                "header_args": header_args.model_dump(),
                "action": action,
                "sub_action": sub_action,
                "external_id": external_id,
            }
        )
        msg_dict = {
            "service": cfg.SERVICE_NAME,
            "message": f"Error sending event to firehose: {e}",
            "input": f"```{input_str}```",
        }
        channel_name = cfg.external_services.ALERT_SNS_TOPIC_ARN.split(":")[-1]
        if channel_name.startswith("aws-alerts-"):
            channel_name = channel_name.replace("aws-alerts-", "")
        publish_alert(
            sns_client,
            msg_dict,
            channel_name=channel_name,
        )


if __name__ == "__main__":
    header_args = HeaderArgs.model_validate({})
    action = enums.Action.CREATE_APPEAL
    sub_action = enums.SubAction.START
    external_id = "123"
    payload = {"name": "John Doe" * 10000}
    e = "My error"

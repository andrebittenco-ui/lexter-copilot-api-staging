from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.lexter_events import schemas


def send_event(firehose_client, event: schemas.Event) -> dict:
    response = firehose_client.put_record(
        DeliveryStreamName=cfg.EVENTS_DELIVERY_STREAM_NAME,
        Record={"Data": event.model_dump_json(exclude_none=True)},
    )
    return response

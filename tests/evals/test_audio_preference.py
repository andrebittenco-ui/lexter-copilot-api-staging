import datetime
import uuid

from langfuse import Langfuse

from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.google_auth import analyze_audio_preference

langfuse = Langfuse(
    host=cfg.langfuse.base_url,
    public_key=cfg.secrets.LANGFUSE_PUBLIC_KEY_SECRET_KEY.get_secret_value(),
    secret_key=cfg.secrets.LANGFUSE_SECRET_KEY_SECRET_KEY.get_secret_value(),
)

DATASET_NAME = "audio_preference_eval"


class MockHeaderArgs:
    def __init__(self):
        self.request_id = "request-id-audio-preference-" + str(uuid.uuid4())
        self.session_id = "session-id-audio-preference-" + str(uuid.uuid4())


def call_audio_preference(messages_str: str) -> bool:
    header_args = MockHeaderArgs()
    return analyze_audio_preference(messages_str, header_args)


def run_evaluation():
    """The datasets must be created in Langfuse before running this."""
    experiment_name = f"{DATASET_NAME}_{datetime.date.today()}"
    try:
        dataset = langfuse.get_dataset(DATASET_NAME)
    except Exception as e:
        raise ValueError(f"Dataset '{DATASET_NAME}' not found in Langfuse. Error: {e}")
    results = []
    for item in dataset.items:
        with item.observe(run_name=experiment_name) as trace_id:
            messages = item.input["messages"]
            expected = item.expected_output["content"]["audio"]

            actual = call_audio_preference(messages)
            is_correct = actual == expected

            langfuse.score(trace_id=trace_id, name="accuracy", value=int(is_correct))
            results.append(is_correct)

    if len(results) == 0:
        print("No results available to calculate accuracy. Setting accuracy to 0.0.")
        accuracy = 0.0
    else:
        accuracy = sum(results) / len(results)
    print(f"Accuracy: {accuracy:.2%}")
    langfuse.flush()


if __name__ == "__main__":
    run_evaluation()

# Initial Wait Feature

## Overview
The Lexter Copilot API now supports an optional initial wait period before step function execution begins. This feature allows you to delay the actual processing of a request, which can be useful for various scenarios such as:

- Rate limiting
- Scheduled processing
- Testing and debugging state machine flows
- Allowing time for resources to become available

## How to Use

### With Chat API
When making a request to the `/chat_message` or `/executions` endpoints, you can include the `initial_wait_seconds` parameter in your JSON payload:

```json
{
  "id_": "your-id",
  "messages": [...],
  "content": "document content",
  "initial_wait_seconds": 30  // Will wait 30 seconds before starting execution
}
```

### With Skill API
Similarly, when using the `/start_process_skill` endpoint, you can include the same parameter:

```json
{
  "skill_id": "your-skill-id",
  "payload": {...},
  "initial_wait_seconds": 10  // Will wait 10 seconds before starting skill execution
}
```

## Limitations
- The maximum allowed wait time may be limited by AWS Step Functions (currently 1 year)
- Wait times are approximate and may have slight variations
- Executions that are waiting can still be stopped using the stop_execution endpoint

## Implementation Details
This feature is implemented using AWS Step Functions' Wait state with the SecondsPath parameter, which references the initial_wait_seconds field from the input payload.

# Assistant Platform

## Scope
- Threads are user-specific - users can only see their own threads
- Actions can impact 0, 1 or more cases
- Partner mentions can occur in individual messages, not at thread level
- Time-based access patterns are prioritized for efficient retrieval

## ID Strategy
- All internal entity IDs use standard UUIDs
- `user_id` is an external entity ID used for thread ownership

## Schema

| Entity | PK | SK | GSI1 PK | GSI1 SK |
|--------|----|----|---------|---------|
| Thread | "USER#{user_id}" | "THREAD#{thread_id}" | "USER#{user_id}" | "#{timestamp}" |
| ThreadMessage | "THREAD#{thread_id}" | "MESSAGE#{message_id}" | "USER#{user_id}#{thread_id}" | "#{timestamp}" |

## Entities

### Thread
Base record for an assistant interaction thread:
- `thread_id`: Unique thread identifier (UUID)
- `user_id`: User who owns the thread (external ID)
- `created_at`: Creation timestamp
- `updated_at`: Last activity timestamp
- `status`: Thread status (enum: "active", "archived", "deleted")
- `title`: Optional thread title

### ThreadMessage
Individual messages in a thread:
- `message_id`: Unique message identifier (UUID)
- `thread_id`: Parent thread (UUID)
- `user_id`: User who created the message (external ID)
- `timestamp`: When the message was sent
- `role`: Message source (enum: "user" or "assistant")
- `content`: Message content
- `document_ids`: Array of associated document IDs (optional)
- `metadata`: Additional metadata (optional)
- `execution_status`: Execution status (enum: "QUEUED", "IN_PROGRESS", "COMPLETED", "FAILED", "CANCELED")
- `result`: Object containing result data (for messages with role="assistant")
  - `markdown_content`: Markdown content (required)
  - `actions`: List of suggested actions (optional)
  - `files`: List of files for frontend download (optional)
- `feedback`: Object containing feedback data (optional)
  - `type`: Feedback value (positive/negative)
  - `timestamp`: When feedback was given
  - `comment`: Optional feedback comment
  - `user_id`: User providing feedback (external ID)

## Access Patterns

### Thread Access
- Get all threads for a user:
  ```
  PK="USER#{user_id}"
  ```
- Get specific thread:
  ```
  PK="USER#{user_id}" AND SK="THREAD#{thread_id}"
  ```
- Get recent threads for a user:
  ```
  GSI1_PK="USER#{user_id}" ORDER BY GSI1_SK DESC
  ```

### Message Access
- Get all messages for a thread:
  ```
  PK="THREAD#{thread_id}"
  ```
- Get specific message:
  ```
  PK="THREAD#{thread_id}" AND SK="MESSAGE#{message_id}"
  ```
- Get thread messages chronologically:
  ```
  GSI1_PK="USER#{user_id}#{thread_id}" ORDER BY GSI1_SK
  ```

## Business Rules
- Users can only access threads they own
- A ThreadMessage will have `result` only when `execution_status` is COMPLETED or contains partial results
- `feedback` can be added to any message with `execution_status` COMPLETED
- Messages with `execution_status` as FAILED don't need to contain `result`
- Partner mentions are tracked at the message level, not thread level

## Pagination Strategy
- Thread listing: maximum 100 per page
- Thread messages: maximum 100 per page
- Default order: most recent first
- Support for cursor-based pagination via timestamp

## Future Considerations
- Thread sharing mechanism can be added by introducing a `shared_with` field in Thread entity

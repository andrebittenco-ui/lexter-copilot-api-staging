# QA DATABASE

This database enables quality assurance of chat classifications, analysis, and tagging by the data team.

## Chat Classification and Tagging Storage

Stores chat classifications, tags, and their associated field values in a single-table DynamoDB design.

### Schema

| Entity | PK | SK | GSI PK | GSI SK |
|--------|----|----|---------|---------|
| ChatClassification | "CHAT_CLASS#{chat_id}" | "CHAT_CLASS" | "CHAT_CLASS" | "{company_id}#{timestamp}#{chat_id}" |
| ClassificationField | "CLASS_FIELD#{field_id}" | "CLASS_FIELD" | "CLASS_FIELD" | "{company_id}#{field_id}" |
| ChatFieldValue | "CHAT_CLASS#{chat_id}" | "FIELD#{field_id}" | "FIELD_VALUE#{field_id}" | "{company_id}#{timestamp}" |
| TagDefinition | "TAG_DEF_NAME#{company_id}" | "{tag_name}" | "TAG_DEF" | "{tag_id}" |
| ChatTag | "CHAT_TAG#{chat_id}" | "TAG_DEF#{tag_id}" | "TAG_DEF#{tag_id}" | "{company_id}#{timestamp}" |
| TicketTag | "TICKET_TAG#{ticket_id}" | "TAG_DEF#{tag_id}" | "TICKET_TAG_DEF#{tag_id}" | "{company_id}#{timestamp}" |
| AbandonClassification | "ABANDON#{company_id}" | "ABANDON#{applicant_phone_number}" | "ABANDON_CLASS" | "{reason}#{timestamp}" |
| ApprovalRequest | "APPROVAL_REQ#{company_id}" | "APPROVAL_REQ#{request_id}" | "APPROVAL_REQ_STATUS" | "{status}#{timestamp}" |

### Entities

#### ChatClassification
Base record for a classified chat:
- `chat_id`: Chat identifier
- `timestamp`: Classification timestamp
- `company_id`: Company identifier

#### ClassificationField
Defines classification fields:
- `field_id`: Field identifier (e.g. "subject", "status")
- `name`: Display name
- `description`: Purpose
- `company_id`: Associated company
- `created_at`: Creation timestamp
- `active`: Active status

#### ChatFieldValue
Individual field classifications:
- `chat_id`: Target chat
- `field_id`: Field being classified
- `value`: Classification value
- `timestamp`: When classified
- `classifier_id`: Classifier identifier

#### TagDefinition (New)
Tag definition:
- `tag_id`: Unique identifier for the tag
- `tag_name`: Display name (can be updated)
- `company_id`: Associated company
- `description`: Tag description
- `color`: Optional color code for UI
- `category`: Optional tag category for grouping
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp

#### ChatTag (New)
Links between chats and tags:
- `chat_id`: Target chat
- `tag_id`: Reference to tag
- `company_id`: Associated company
- `timestamp`: When tagged
- `tagger_id`: User who added the tag
- `value`: Optional boolean value (defaults to True)
- `reason`: Optional reason for tagging

#### TicketTag (New)
Links between tickets and tags:
- `ticket_id`: Target ticket
- `tag_id`: Reference to tag
- `company_id`: Associated company
- `timestamp`: When tagged
- `tagger_id`: User who added the tag
- `value`: Optional boolean value (defaults to True)
- `reason`: Optional reason for tagging

### Access Patterns

#### By Chat
- Get chat classification:
  ```
  PK="CHAT_CLASS#{chat_id}" AND SK="CHAT_CLASS"
  ```
- Get all field values:
  ```
  PK="CHAT_CLASS#{chat_id}" AND begins_with(SK, "FIELD#")
  ```
- Get specific field:
  ```
  PK="CHAT_CLASS#{chat_id}" AND SK="FIELD#{field_id}"
  ```
- Get chat tags (New):
  ```
  PK="CHAT_TAG#{chat_id}" AND begins_with(SK, "TAG_DEF#")
  ```

#### By Ticket
- Get ticket tags:
  ```
  PK="TICKET_TAG#{ticket_id}" AND begins_with(SK, "TAG_DEF#")
  ```

#### By Company
- Get all chats:
  ```
  GSI_PK="CHAT_CLASS" AND begins_with(GSI_SK, "{company_id}")
  ```
- Get company fields:
  ```
  GSI_PK="CLASS_FIELD" AND begins_with(GSI_SK, "{company_id}")
  ```
- Get all tags:
  ```
  GSI_PK="TAG_DEF"
  ```
- Get tag by name:
  ```
  PK="TAG_DEF_NAME#{company_id}" AND SK="{tag_name}"
  ```
- Get tag by id:
  ```
  GSI_PK="TAG_DEF" AND GSI_SK="{tag_id}"
  ```
- Get company tag definitions:
  ```
  PK="TAG_DEF_NAME#{company_id}"
  ```

#### By Field/Tag
- Get field definition:
  ```
  PK="CLASS_FIELD#{field_id}" AND SK="CLASS_FIELD"
  ```
- Get all values for field:
  ```
  GSI_PK="FIELD_VALUE#{field_id}"
  ```
- Get chats by value:
  ```
  GSI_PK="FIELD_VALUE#{field_id}" AND begins_with(GSI_SK, "{company_id}")
  ```
- Get all chats for a tag:
  ```
  GSI_PK="TAG_DEF#{tag_id}"
  ```
- Get all tickets for a tag:
  ```
  GSI_PK="TICKET_TAG_DEF#{tag_id}"
  ```

### Classification and Tagging Process

1. Setup
- Create classification fields and tags
- Fields can be company-specific or global
- Tags are always company-specific

2. Classification
- Create base chat record
- Add field values and tags
- Support automated and manual input

3. Analysis
- Compare classifiers
- Track changes
- Analyze distributions and tag usage

### Standard Fields

Common fields include:
- `subject`: Legal area/topic
- `status`: Case stage
- `blockers`: Blocking factors
- `priority`: Case priority
- `quality`: Response quality
- `sentiment`: Chat sentiment
- `resolution`: Resolution status
- `complexity`: Case complexity

Note: All queries support pagination. Consider rate limits for large result sets.


## Overall Classification Process:

1. Create Classification Fields and Tags
- Define new classification fields in DynamoDB
- Create tags with unique IDs
- Set field/tag properties
- Specify if field is company-specific or global
- Store field definition with PK="CLASS_FIELD#{field_id}"

2. Trigger Classification
- Step Function initiates classification workflow
- Lambda function processes chat/case data
- Applies classification rules and models
- Generates field values and suggested tags

3. Store Results
- Write classification results to DynamoDB
- Store field values with GSI_PK="FIELD_VALUE#{field_id}"
- Store chat-tag associations
- Enable querying by field values and tags

## Approval Requests

Stores chat approval requests and their status for human-in-the-loop review process.

### Schema

| Entity | PK | SK | GSI1 PK | GSI1 SK |
|--------|----|----|---------|---------|
| ApprovalRequest | "AR#{company_id}" | "AR#{applicant_phone_number}#{id}" | "AR#{status}" | "AR#{company_id}#{id}" |

### Entities

#### ApprovalRequest
See full schema details in [HUMAN_IN_THE_LOOP.md](HUMAN_IN_THE_LOOP.md)

### Access Patterns

#### List All Approval Requests
- Get all approval requests for a company:
  ```
  PK="AR#{company_id}"
  ```
- Get all approval requests with status filter:
  ```
  GSI1_PK="AR#{status}" AND begins_with(GSI1_SK, "AR#{company_id}")
  ```
- Get all approval requests within date range:
  ```
  GSI1_PK begins_with "AR_STATUS#" AND GSI1_SK BETWEEN {start_date} AND {end_date}
  ```

#### By Phone Number
- Get all approval requests for a phone number in a company:
  ```
  PK="AR#{company_id}" AND begins_with(SK, "AR#{applicant_phone_number}")
  ```
- Get specific approval request:
  ```
  PK="AR#{company_id}" AND SK="AR#{applicant_phone_number}#{id}"
  ```

#### By Status
- Get all pending approvals across companies:
  ```
  GSI1_PK="AR#PENDING"
  ```
- Get all pending approvals for a company:
  ```
  GSI1_PK="AR#PENDING" AND begins_with(GSI1_SK, "AR#{company_id}")
  ```

### Common Query Scenarios

1. List Pending Approvals Page
- Get all pending approvals for company sorted by id:
  ```
  GSI1_PK="AR#PENDING" AND begins_with(GSI1_SK, "AR#{company_id}")
  ```

2. Search by Phone Number
- Get all requests for a specific phone number:
  ```
  PK="AR#{company_id}" AND begins_with(SK, "AR#{applicant_phone_number}")
  ```

3. Latest Request for Phone Number
- Get most recent approval request for a phone number:
  ```
  PK="AR#{company_id}" AND begins_with(SK, "AR#{applicant_phone_number}") AND Limit 1 AND ScanIndexForward=False
  ```

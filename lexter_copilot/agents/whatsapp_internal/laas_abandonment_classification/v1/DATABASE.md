## Abandonment Classification Storage

Stores information about abandoned chats and their classification for analytics purposes. Uses the QA database table documented at [assistant_table.md](../../../../../docs/assistant_table.md).

### Schema

| Entity | PK | SK | GSI PK | GSI SK |
|--------|----|----|---------|---------|
| AbandonClassification | "ABANDON#{partner_id}" | "ABANDON#{claim_id}" | "ABANDON_CLASS" | "{reason}#{timestamp}" |

### Entities

#### AbandonClassification
Classification record for an abandoned chat:
- `partner_id`: Partner identifier
- `claim_id`: Claim identifier
- `reason`: Classification code for abandonment (e.g. "DOES_NOT_MEET_INCOME_CRITERIA", "OUT_OF_INTEREST")
- `reason_details`: Additional details about abandonment reason (optional)
- `abandonment_timestamp`: Timestamp of abandonment event (optional)
- `previous_lead_stage`: Lead stage before abandonment (optional)
- `last_applicant_event_timestamp`: Timestamp of the last event from the applicant (optional)
- `timestamp`: Classification timestamp
- `is_abandoned`: Boolean flag indicating if the chat is abandoned (default: true)

### Access Patterns

#### By Partner
- Get all abandonment classifications for a partner:
  ```
  PK="ABANDON#{partner_id}"
  ```

#### By Claim
- Get abandonment classification for specific claim:
  ```
  PK="ABANDON#{partner_id}" AND SK="ABANDON#{claim_id}"
  ```

#### By Reason
- Get all abandonment classifications by reason:
  ```
  GSI_PK="ABANDON_CLASS" AND begins_with(GSI_SK, "DOES_NOT_MEET_INCOME_CRITERIA")
  ```

#### By Reason and Time Period
- Get abandonment classifications for a reason within date range:
  ```
  GSI_PK="ABANDON_CLASS" AND GSI_SK BETWEEN "ABANDONED_AFTER_FEW_APPLICANT_MESSAGES#{start_date}" AND "ABANDONED_AFTER_FEW_APPLICANT_MESSAGES#{end_date}"
  ```

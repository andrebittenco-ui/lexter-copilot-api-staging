## Social Security Classification Storage

Stores information about social security classifications for analytics purposes. Uses the QA database table documented at [ASSISTANT_DATABASE.md](../../../../../docs/ASSISTANT_DATABASE/ASSISTANT_DATABASE.md).

### Schema

| Entity | PK | SK | GSI PK | GSI SK |
|--------|----|----|---------|---------|
| SocialSecurityClassification | "SOCIAL_SECURITY#{partner_id}" | "SOCIAL_SECURITY#{claim_id}" | "SOCIAL_SECURITY_CLASS" | "{legal_matter_type}#{timestamp}" |

### Entities

#### SocialSecurityClassification
Classification record for a social security classification chat:
- `partner_id`: Company identifier
- `claim_id`: User's phone number
- `legal_matter_type`: Classification code for the type of social security (e.g. "BPC Loas", "Auxílio Maternidade")
- `legal_matter_category`: Category of social security (e.g. "Idade", "Deficiência") (optional)
- `justification`: Justification for the classification (optional)
- `timestamp`: Classification timestamp

### Access Patterns

#### By Company
- Get all social security classifications for a company:
  ```
  PK="SOCIAL_SECURITY#{partner_id}"
  ```

#### By Phone Number
- Get social security classification for specific user:
  ```
  PK="SOCIAL_SECURITY#{partner_id}" AND SK="SOCIAL_SECURITY#{claim_id}"
  ```

#### By Legal Matter Type
- Get all social security classifications by legal matter type:
  ```
  GSI1_PK="SOCIAL_SECURITY_CLASS" AND begins_with(GSI1_SK, "{legal_matter_type}#")
  ```

#### By Legal Matter Type and Time Period
- Get social security classifications for a legal matter type within date range:
  ```
  GSI1_PK="SOCIAL_SECURITY_CLASS" AND GSI1_SK BETWEEN "{legal_matter_type}#{start_timestamp}" AND "{legal_matter_type}#{end_timestamp}"
  ```

# Claims Table

**Full Table Name**: `silver_mongo_legal_core_production.claims`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 7,802
- **Earliest Record**: 2025-02-24 16:42:35.125000
- **Latest Record**: 2025-07-15 21:00:57.906000
- **Last Updated**: 2025-07-15 21:00:58.123000

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_id` | varchar | ✓ | - | - |
| `ai_enabled` | varchar | ✓ | - | - |
| `assignee` | varchar | ✓ | - | - |
| `created_at` | timestamp(3) | ✓ | - | - |
| `partner_id` | varchar | ✓ | - | - |
| `requester` | varchar | ✓ | - | - |
| `stage` | varchar | ✓ | - | - |
| `status` | varchar | ✓ | - | - |
| `tags` | varchar | ✓ | - | - |
| `unread_count` | varchar | ✓ | - | - |
| `unread_messages` | varchar | ✓ | - | - |
| `unresponded_messages` | varchar | ✓ | - | - |
| `updated_at` | timestamp(3) | ✓ | - | - |
| `first_contact` | varchar | ✓ | - | - |
| `last_contact` | varchar | ✓ | - | - |
| `last_message` | varchar | ✓ | - | - |
| `last_sent_message_at` | timestamp(3) | ✓ | - | - |
| `benefit` | varchar | ✓ | - | - |
| `abandonment` | varchar | ✓ | - | - |
| `current_agent` | varchar | ✓ | - | - |
| `last_received_message_at` | timestamp(3) | ✓ | - | - |
| `lead_source` | varchar | ✓ | - | - |
| `last_note_content` | varchar | ✓ | - | - |
| `last_note_content_updated_at` | timestamp(3) | ✓ | - | - |
| `assignees` | varchar | ✓ | - | - |
| `stage_updated_at` | timestamp(3) | ✓ | - | - |
| `type` | varchar | ✓ | - | - |
| `signed_documents` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM silver_mongo_legal_core_production.claims LIMIT 5;
```

| _id | ai_enabled | assignee | created_at | partner_id | requester | stage | status | tags | unread_count | unread_messages | unresponded_messages | updated_at | first_contact | last_contact | last_message | last_sent_message_at | benefit | abandonment | current_agent | last_received_message_at | lead_source | last_note_content | last_note_content_updated_at | assignees | stage_updated_at | type | signed_documents |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6849a58b74ee334b8f741f9d | False | null | 2025-05-01 12:19:02.922000 | 68499de774ee334b8f741f98 | {"name": "447710173736", "phone_number": "44771... | ABANDONED | ACTIVE | [] | 0 | False | False | 2025-06-23 15:02:31.366000 | 2025-05-01 12:19:04.387000 | 2025-05-01 12:19:04.387000 | {"id": "6849a58c74ee334b8f741fbb", "whatsappMes... | 2025-05-01 12:19:04.387000 | BPC_LOAS | {"date": "2025-06-23 15:02:30.044000", "reason"... | nan | NULL | NULL | nan | NULL | NULL | NULL | nan | NULL |
| 6849a58b74ee334b8f741fa0 | True | null | 2025-05-29 13:26:20.227000 | 68499de774ee334b8f741f98 | {"name": "Luiza", "phone_number": "5511911827497"} | ABANDONED | ACTIVE | [] | 0 | False | False | 2025-06-23 15:02:33.112000 | 2025-05-29 13:26:33.214000 | 2025-05-29 14:26:01.183000 | {"id": "6849a58e74ee334b8f742061", "whatsappMes... | 2025-05-29 14:26:01.183000 | BPC_LOAS | {"date": "2025-06-23 15:02:31.878000", "reason"... | Front Desk | 2025-05-29 14:24:52.451000 | {"platform": "meta", "conversion_id": "AffLUMz0... | nan | NULL | NULL | NULL | nan | NULL |
| 6849a58b74ee334b8f741f9c | False | null | 2025-05-06 01:46:21.311000 | 68499de774ee334b8f741f98 | {"name": "Alex", "phone_number": "5511912074179"} | ABANDONED | ACTIVE | [] | 0 | False | False | 2025-06-23 15:02:33.436000 | 2025-05-06 01:46:33.736000 | 2025-05-06 14:36:01.519000 | {"id": "6849a94474ee334b8f74220e", "whatsappMes... | 2025-05-06 14:36:01.519000 | BPC_LOAS | {"date": "2025-06-23 15:02:32.210000", "reason"... | Social Security Checklist Triage | 2025-05-06 14:34:50.177000 | {"platform": "meta", "conversion_id": "AfcxocH2... | nan | NULL | NULL | NULL | nan | NULL |
| 6849a58b74ee334b8f741f9f | False | {"id": "6849940b74ee334b8f741f77", "name": "684... | 2025-03-14 16:07:50.215000 | 68499de774ee334b8f741f98 | {"name": "Simone", "phone_number": "55119119633... | SCREENING | ARCHIVED | [] | 0 | False | False | 2025-06-23 15:02:33.221000 | 2025-03-14 16:07:59.903000 | 2025-03-27 17:39:27.928000 | {"id": "6849d49aa532450c5ee7c515", "whatsappMes... | 2025-03-27 17:39:27.928000 | BPC_LOAS | NULL | Social Security Triage | 2025-03-25 15:33:12.797000 | {"platform": "meta", "conversion_id": "ARB-cZYO... | nan | NULL | NULL | NULL | nan | NULL |
| 6849a58b74ee334b8f741fa3 | False | null | 2025-05-05 17:16:09.749000 | 68499de774ee334b8f741f98 | {"name": "Leo Gomes", "phone_number": "55119116... | ABANDONED | ACTIVE | [] | 0 | False | True | 2025-06-23 15:02:32.857000 | 2025-05-05 17:16:20.662000 | 2025-05-05 17:35:01.096000 | {"id": "6849d3f4a532450c5ee7c001", "whatsappMes... | 2025-05-05 17:33:44.692000 | BPC_LOAS | {"date": "2025-06-23 15:02:31.622000", "reason"... | Social Security Checklist Triage | 2025-05-05 17:35:01.096000 | {"platform": "meta", "conversion_id": "AfcsuKGj... | nan | NULL | NULL | NULL | nan | NULL |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_mongo_legal_core_production.claims;
```

### Recent Data
```sql
SELECT *
FROM silver_mongo_legal_core_production.claims
WHERE created_at >= current_date - interval '7 days'
ORDER BY created_at DESC;
```


---

*Documentation generated on 2025-07-15 21:23:06 UTC*
*Source: silver_mongo_legal_core_production.claims*

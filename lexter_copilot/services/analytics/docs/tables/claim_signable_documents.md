# Claim Signable Documents Table

**Full Table Name**: `silver_mongo_legal_core_production.claim_signable_documents`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 2
- **Earliest Record**: 2025-07-15 12:56:58.223000
- **Latest Record**: 2025-07-15 13:29:40.958000
- **Last Updated**: 2025-07-15 13:56:24.635000

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_id` | varchar | ✓ | - | - |
| `claim_id` | varchar | ✓ | - | - |
| `created_at` | timestamp(3) | ✓ | - | - |
| `external_id` | varchar | ✓ | - | - |
| `name` | varchar | ✓ | - | - |
| `partner_id` | varchar | ✓ | - | - |
| `signature` | varchar | ✓ | - | - |
| `type` | varchar | ✓ | - | - |
| `updated_at` | timestamp(3) | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM silver_mongo_legal_core_production.claim_signable_documents LIMIT 5;
```

| _id | claim_id | created_at | external_id | name | partner_id | signature | type | updated_at |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6876501ac665b2ba382fe1bc | 687510e1787a322a982bdca1 | 2025-07-15 12:56:58.223000 | 42f31ce3b10854939c5447993649d914c28fc805a62baf1bd | Contrato de Prestação de Serviços e Procuração | 686d85acd315263efd54bc8e | {"external_id": "30a80f7f617b11f0bf9a42010a2b60... | CONTRACT | 2025-07-15 13:27:58.957000 |
| 687657c4ca356bf4645d4994 | 6875b21d5cf0e02fd108174d | 2025-07-15 13:29:40.958000 | 9d1cc96504914c8f75a6c8e621c5ee12550f3e0a0a9d779bd | Contrato de Prestação de Serviços e Procuração | 68499de774ee334b8f741f98 | {"external_id": "c293ef80617f11f0bf9a42010a2b60... | CONTRACT | 2025-07-15 13:56:24.635000 |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_mongo_legal_core_production.claim_signable_documents;
```

### Recent Data
```sql
SELECT *
FROM silver_mongo_legal_core_production.claim_signable_documents
WHERE created_at >= current_date - interval '7 days'
ORDER BY created_at DESC;
```


---

*Documentation generated on 2025-07-15 21:22:45 UTC*
*Source: silver_mongo_legal_core_production.claim_signable_documents*

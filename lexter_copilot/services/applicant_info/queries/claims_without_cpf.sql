SELECT
    c._id,
    c.created_at,
    c.requester
FROM {{CLAIMS_TABLE}} AS c
WHERE c.stage IN ('IN_JUDICIAL_PROCESS', 'ADMINISTRATIVE_CASE_INSTRUCTION', 'IN_ADMINISTRATIVE_PROCESS', 'ADMINISTRATIVE_FILING')
    AND json_extract_scalar(c.requester, '$.cpf') IS null
ORDER BY c.created_at DESC
LIMIT {{QUERY_LIMIT}}

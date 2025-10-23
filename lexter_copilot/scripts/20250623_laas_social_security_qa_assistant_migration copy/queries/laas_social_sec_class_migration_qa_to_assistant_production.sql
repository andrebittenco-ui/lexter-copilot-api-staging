SELECT
    c.partner_id,
    c._id AS claim_id,
    a.legal_matter_type,
    a.legal_matter_category,
    a.justification,
    a.timestamp
FROM silver_lexter_copilot_qa_production.lexter_copilot_qa_social_security_classification AS a
LEFT JOIN (
    SELECT *
    FROM silver_mongo_legal_core_production.claims
    WHERE partner_id = '68499de774ee334b8f741f98' -- Laas Carreira
) AS c
    ON JSON_EXTRACT_SCALAR(c.requester, '$.phone_number') = a.applicant_phone_number
WHERE c._id IS NOT NULL
AND c._id NOT IN (
    SELECT claim_id
    FROM silver_lexter_copilot_assistant_production.lexter_copilot_assistant_social_security_classification
)

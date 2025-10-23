SELECT
    c.partner_id,
    c._id AS claim_id,
    a.reason,
    a.reason_details,
    a.previous_lead_stage,
    a.last_applicant_event_timestamp,
    a.timestamp,
    a.is_abandoned
FROM silver_lexter_copilot_qa_production.lexter_copilot_qa_abandonment AS a
LEFT JOIN (
    SELECT *
    FROM silver_mongo_legal_core_production.claims
    WHERE partner_id = '68499de774ee334b8f741f98' -- Laas Carreira
) AS c
    ON JSON_EXTRACT_SCALAR(c.requester, '$.phone_number') = a.applicant_phone_number
WHERE c._id IS NOT NULL
AND c._id NOT IN (
    SELECT claim_id
    FROM silver_lexter_copilot_assistant_production.lexter_copilot_assistant_abandonment
)

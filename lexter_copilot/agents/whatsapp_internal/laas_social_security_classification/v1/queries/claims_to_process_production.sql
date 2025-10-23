WITH events AS (
    SELECT
        e.target_id as claim_id,
        JSON_EXTRACT_SCALAR(e.new_values, '$.stage') as currentstage,
        JSON_EXTRACT_SCALAR(e.new_values, '$.abandonment.previousStage') as previousstage,
        JSON_EXTRACT_SCALAR(e.new_values, '$.abandonment.reason') as reasontype,
        ROW_NUMBER() OVER (PARTITION BY e.target_id ORDER BY e.created_at DESC) AS row_num
    FROM "silver_mongo_legal_core_production"."events" AS e
    WHERE e.event in ( 'CLAIM_STAGE_CHANGED')
        AND JSON_EXTRACT_SCALAR(e.new_values, '$.abandonment.previousStage')='SCREENING'
        AND target_name='claim'
    ORDER BY e.created_at DESC
)
SELECT
    c.partner_id,
    e.claim_id
FROM events AS e
INNER JOIN "silver_mongo_legal_core_production"."claims" AS c ON c._id = e.claim_id
INNER JOIN "ftran_google_sheets"."partner" AS p ON p.partner_id = c.partner_id
LEFT JOIN "ftran_google_sheets"."test_applicant_phone_numbers" AS ta
    ON ta.applicant_phone_number = JSON_EXTRACT_SCALAR(c.requester, '$.phone_number')
LEFT JOIN silver_lexter_copilot_assistant_production.lexter_copilot_assistant_social_security_classification as sc
    ON sc.claim_id=c._id
WHERE ta.applicant_phone_number IS NULL
    AND sc.claim_id IS NULL

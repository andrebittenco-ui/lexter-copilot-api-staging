WITH claims AS (
    SELECT
        partner_id,
        _id AS claim_id,
        JSON_EXTRACT_SCALAR(requester, '$.phone_number') AS requester_phone_number,
        stage as claim_stage
    FROM "silver_mongo_legal_core_staging"."claims" AS c
),
events AS (
    SELECT
        e.target_id as claim_id,
        JSON_EXTRACT_SCALAR(e.new_values, '$.stage') as currentstage,
        JSON_EXTRACT_SCALAR(e.new_values, '$.abandonment.previousStage') as previousstage,
        JSON_EXTRACT_SCALAR(e.new_values, '$.abandonment.reason') as reasontype,
        e.created_at as createdat,
        ROW_NUMBER() OVER (PARTITION BY e.target_id ORDER BY e.created_at DESC) AS row_num
    FROM "silver_mongo_legal_core_staging"."events" AS e
    WHERE e.event in ( 'CLAIM_STAGE_CHANGED', 'CLAIM_ABANDONED', 'CLAIM_ARCHIVED')
        AND JSON_EXTRACT_SCALAR(new_values, '$.stage') = 'ABANDONED'
        AND target_name='claim'
    ORDER BY e.created_at DESC
)
SELECT
    c.partner_id,
    e.claim_id,
    c.claim_stage,
    e.createdat AS abandonment_timestamp,
    e.createdat AS last_applicant_event_timestamp,
    e.previousstage AS previous_lead_stage
FROM events AS e
INNER JOIN claims AS c ON c.claim_id = e.claim_id AND c.claim_stage = 'ABANDONED'
INNER JOIN "ftran_google_sheets"."partner" AS p ON p.partner_id = c.partner_id
LEFT JOIN "ftran_google_sheets"."test_applicant_phone_numbers" AS ta
    ON ta.applicant_phone_number = c.requester_phone_number
LEFT JOIN silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_abandonment as ab
    ON ab.partner_id=c.partner_id AND ab.claim_id=c.claim_id
WHERE e.row_num = 1
    AND ta.applicant_phone_number IS NULL
    AND (ab.claim_id IS NULL
        OR (ab.last_applicant_event_timestamp<e.createdAt)
        )
ORDER BY e.createdat DESC, e.claim_id

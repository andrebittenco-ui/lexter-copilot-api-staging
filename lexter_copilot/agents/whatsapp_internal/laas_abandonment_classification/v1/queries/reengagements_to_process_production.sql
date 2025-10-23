WITH claims AS (
    SELECT
        partner_id,
        _id AS claim_id,
        JSON_EXTRACT_SCALAR(requester, '$.phone_number') AS requester_phone_number,
        stage as claim_stage
    FROM "silver_mongo_legal_core_production"."claims" AS c
),
events AS (
    SELECT
        e.target_id as claim_id,
        JSON_EXTRACT_SCALAR(e.new_values, '$.stage') as currentstage,
        JSON_EXTRACT_SCALAR(e.new_values, '$.abandonment.previousStage') as previousstage,
        JSON_EXTRACT_SCALAR(e.new_values, '$.abandonment.reason') as reasontype,
        e.created_at as createdat,
        ROW_NUMBER() OVER (PARTITION BY e.target_id ORDER BY e.created_at DESC) AS row_num
    FROM "silver_mongo_legal_core_production"."events" AS e
    WHERE e.event in ('CLAIM_STAGE_CHANGED')
        AND target_name='claim'
    ORDER BY e.created_at DESC
)
SELECT
    ab.partner_id,
    ab.claim_id,
    c.claim_stage,
    e.previousstage AS previous_lead_stage,
    e.createdat AS last_applicant_event_timestamp
FROM silver_lexter_copilot_assistant_production.lexter_copilot_assistant_abandonment as ab
INNER JOIN claims AS c ON c.partner_id = ab.partner_id AND c.claim_id = ab.claim_id AND c.claim_stage <> 'ABANDONED'
LEFT JOIN events AS e ON e.claim_id = ab.claim_id AND e.row_num = 1
WHERE e.createdat > ab.last_applicant_event_timestamp

--CLASS GROUP 1
-- SELECT
--     ab.partner_id,
--     ab.claim_id,
--     ab.previous_lead_stage,
--     ab.last_applicant_event_timestamp,
--     last_applicant_event_timestamp as abandonment_timestamp
-- FROM silver_lexter_copilot_assistant_production.lexter_copilot_assistant_abandonment as ab
-- WHERE abandonment_timestamp IS NULL
-- AND last_applicant_event_timestamp IS NOT NULL
-- AND is_abandoned = TRUE
--CLASS GROUP 2
-- WITH claims AS (
--     SELECT
--         partner_id,
--         _id AS claim_id,
--         JSON_EXTRACT_SCALAR(requester, '$.phone_number') AS requester_phone_number,
--         stage as claim_stage
--     FROM "silver_mongo_legal_core_production"."claims" AS c
--     WHERE partner_id='68499de774ee334b8f741f98'
-- ),
-- events AS (
--     SELECT
--         e.*,
--         e.details.currentstage,
--         e.details.previousstage,
--         e.details.reason as reasontype,
--         ROW_NUMBER() OVER (PARTITION BY e.companyid, e.applicantphonenumber ORDER BY e.createdat DESC) AS row_num
--     FROM "silver_lexter_bsp_production"."lexter_bsp_companies_applicantevent" AS e
--     WHERE e.category = 'stage_change'
--         AND e.eventName = 'to_Abandonado'
--         AND companyid='67bc9f8b38430bcc74d5b31d'
--     ORDER BY e.createdAt DESC
-- )
-- SELECT
--     ab.partner_id,
--     ab.claim_id,
--     ab.previous_lead_stage,
--     ab.last_applicant_event_timestamp,
--     e.createdat as abandonment_timestamp
-- FROM silver_lexter_copilot_assistant_production.lexter_copilot_assistant_abandonment as ab
-- LEFT JOIN claims as c ON ab.claim_id=c.claim_id
-- LEFT JOIN events as e ON c.requester_phone_number = e.applicantphonenumber AND e.row_num = 1
-- WHERE abandonment_timestamp IS NULL
-- AND last_applicant_event_timestamp IS NULL
-- AND is_abandoned = TRUE
--CLASS GROUP 3
WITH claims AS (
    SELECT
        partner_id,
        _id AS claim_id,
        JSON_EXTRACT_SCALAR(requester, '$.phone_number') AS requester_phone_number,
        stage as claim_stage
    FROM "silver_mongo_legal_core_production"."claims" AS c
    WHERE partner_id='68499de774ee334b8f741f98'
),
events AS (
    SELECT
        e.*,
        e.details.currentstage,
        e.details.previousstage,
        e.details.reason as reasontype,
        ROW_NUMBER() OVER (PARTITION BY e.companyid, e.applicantphonenumber ORDER BY e.createdat DESC) AS row_num
    FROM "silver_lexter_bsp_production"."lexter_bsp_companies_applicantevent" AS e
    WHERE e.category = 'stage_change'
        AND e.eventName = 'to_Abandonado'
        AND companyid='67bc9f8b38430bcc74d5b31d'
    ORDER BY e.createdAt DESC
)
SELECT
    ab.partner_id,
    ab.claim_id,
    ab.previous_lead_stage,
    ab.last_applicant_event_timestamp,
    e.createdat as abandonment_timestamp
FROM silver_lexter_copilot_assistant_production.lexter_copilot_assistant_abandonment as ab
LEFT JOIN claims as c ON ab.claim_id=c.claim_id
LEFT JOIN events as e ON c.requester_phone_number = e.applicantphonenumber AND e.row_num = 1
WHERE 1=1
AND abandonment_timestamp IS NULL
AND is_abandoned = FALSE

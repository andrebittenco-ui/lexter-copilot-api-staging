-- Unified query for unanswered claims monitoring
-- Uses configuration parameters to support both staging and production environments

WITH active_claims AS (
    SELECT
        c.partner_id,
        c._id as claim_id,
        c.stage,
        c.ai_enabled,
        c.last_contact,
        c.status,
        c.created_at,
        c.requester,
        c.last_message
    FROM {{CLAIMS_TABLE}} c
    INNER JOIN {{PARTNER_TABLE}} p ON p.partner_id = c.partner_id
    WHERE c.status = 'ACTIVE'
        AND c.ai_enabled = 'True'
        AND c.last_contact IS NOT NULL
        AND c.last_contact != 'NaT'
        -- Claims with activity between min_hours and max_days ago
        AND TRY_CAST(c.last_contact AS TIMESTAMP) >= CURRENT_TIMESTAMP - INTERVAL '{{MAX_DAYS_SINCE_LAST_CONTACT}}' DAY
        AND TRY_CAST(c.last_contact AS TIMESTAMP) <= CURRENT_TIMESTAMP - INTERVAL '{{MIN_HOURS_SINCE_LAST_CONTACT}}' HOUR
),
filtered_claims AS (
    SELECT
        ac.partner_id,
        ac.claim_id,
        ac.stage,
        ac.ai_enabled,
        ac.last_contact,
        ac.status
    FROM active_claims ac
    -- Exclude test phone numbers if the table exists
    LEFT JOIN {{TEST_APPLICANTS_TABLE}} ta
        ON ta.applicant_phone_number = JSON_EXTRACT_SCALAR(ac.requester, '$.phone_number')
    WHERE ta.applicant_phone_number IS NULL
        -- Filter for claims where the last message sender is APPLICANT
        AND JSON_EXTRACT_SCALAR(ac.last_message, '$.sender') = 'APPLICANT'
)
SELECT
    partner_id,
    claim_id,
    stage,
    ai_enabled,
    last_contact,
    status
FROM filtered_claims
ORDER BY TRY_CAST(last_contact AS TIMESTAMP) ASC
LIMIT {{QUERY_LIMIT}};

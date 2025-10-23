-- Query for identifying claims that are candidates for automatic abandonment
-- Claims that haven't received applicant response for stage-specific threshold days after last agent message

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
        c.last_message,
        JSON_EXTRACT_SCALAR(c.requester, '$.phone_number') as requester_phone_number
    FROM {{CLAIMS_TABLE}} c
    INNER JOIN {{PARTNER_TABLE}} p ON p.partner_id = c.partner_id
    WHERE c.status = 'ACTIVE'
        AND c.stage != 'ABANDONED'  -- Exclude already abandoned claims
        AND c.last_contact IS NOT NULL
        AND c.last_contact != 'NaT'
        -- Claims created at least 1 day ago to avoid abandoning fresh claims
        AND TRY_CAST(c.created_at AS TIMESTAMP) <= CURRENT_TIMESTAMP - INTERVAL '1' DAY
),

-- Get last messages for each claim to validate agent interaction
claims_with_messages AS (
    SELECT
        ac.partner_id,
        ac.claim_id,
        ac.stage,
        ac.status,
        ac.ai_enabled,
        ac.last_contact,
        ac.requester_phone_number,
        m.created_at as last_message_timestamp,
        m.sender as last_message_sender,
        -- Use stage-specific threshold if available, otherwise default
        CASE ac.stage
            WHEN 'SCREENING' THEN {{SCREENING_THRESHOLD}}
            ELSE {{DEFAULT_THRESHOLD}}
        END as stage_threshold,
        -- Calculate days since last contact
        DATE_DIFF('day',
            CAST(TRY_CAST(ac.last_contact AS TIMESTAMP) AS DATE),
            CURRENT_DATE
        ) as days_since_last_contact
    FROM active_claims ac
    LEFT JOIN (
        -- Get the most recent message for each claim
        SELECT
            claim_id,
            created_at,
            sender,
            ROW_NUMBER() OVER (PARTITION BY claim_id ORDER BY created_at DESC) as rn
        FROM {{MESSAGES_TABLE}}
        WHERE sender IN ('USER', 'AI', 'APPLICANT')
    ) m ON ac.claim_id = m.claim_id AND m.rn = 1
),

-- Filter for claims where last message was from agent and it's been more than stage-specific threshold days
abandonment_candidates AS (
    SELECT
        cwm.partner_id,
        cwm.claim_id,
        cwm.stage,
        cwm.status,
        cwm.ai_enabled,
        cwm.last_contact,
        cwm.last_message_timestamp,
        cwm.days_since_last_contact,
        cwm.stage_threshold
    FROM claims_with_messages cwm
    -- Exclude test phone numbers if the table exists
    LEFT JOIN {{TEST_APPLICANTS_TABLE}} ta
        ON ta.applicant_phone_number = cwm.requester_phone_number
    WHERE ta.applicant_phone_number IS NULL
        -- Last message must be from agent (USER or AI)
        AND cwm.last_message_sender IN ('USER', 'AI')
        -- Must be more than the stage-specific threshold days without response
        AND cwm.days_since_last_contact >= cwm.stage_threshold
        -- Additional safety: last message timestamp should be at least threshold days ago
        AND cwm.last_message_timestamp <= DATE_ADD('day', -cwm.stage_threshold, CURRENT_TIMESTAMP)
)

SELECT
    partner_id,
    claim_id,
    stage,
    status,
    ai_enabled,
    last_contact,
    last_message_timestamp,
    days_since_last_contact as days_since_last_agent_message
FROM abandonment_candidates
ORDER BY days_since_last_contact DESC, last_message_timestamp ASC
LIMIT {{QUERY_LIMIT}};

-- Find active claims with overdue tasks and message threshold filter

WITH overdue_tasks AS (
    SELECT
        t.claim_id,
        COUNT(*) as overdue_tasks_count
    FROM {{TASKS_TABLE}} t
    WHERE t.due_date IS NOT NULL
        AND t.due_date != 'NaT'
        AND TRY_CAST(t.due_date AS TIMESTAMP) <= CURRENT_TIMESTAMP
        AND t.stage NOT IN ('Feito', 'Cancelada')  -- Active tasks only
    GROUP BY t.claim_id
),

last_message_per_claim AS (
    -- Get the most recent message timestamp for each claim
    SELECT
        m.claim_id,
        MAX(m.created_at) as last_message_timestamp
    FROM {{MESSAGES_TABLE}} m
    WHERE m.sender IN ('USER', 'AI', 'APPLICANT', 'OFFICE')
    GROUP BY m.claim_id
)

SELECT
    c.partner_id,
    c._id as claim_id,
    c.stage,
    c.status,
    c.ai_enabled,
    ot.overdue_tasks_count
FROM {{CLAIMS_TABLE}} c
INNER JOIN {{PARTNER_TABLE}} p ON p.partner_id = c.partner_id
INNER JOIN overdue_tasks ot ON c._id = ot.claim_id
LEFT JOIN {{TEST_APPLICANTS_TABLE}} ta
    ON ta.applicant_phone_number = JSON_EXTRACT_SCALAR(c.requester, '$.phone_number')
INNER JOIN last_message_per_claim lm ON c._id = lm.claim_id
WHERE c.status = 'ACTIVE'
    AND c.ai_enabled = 'True'
    AND c.stage != 'ABANDONED'  -- Exclude abandoned claims
    -- Claims created at least 1 day ago to avoid processing fresh claims
    AND TRY_CAST(c.created_at AS TIMESTAMP) <= CURRENT_TIMESTAMP - INTERVAL '1' DAY
    -- Exclude test phone numbers if the table exists
    AND ta.applicant_phone_number IS NULL
    -- Must have overdue tasks (ensured by INNER JOIN with overdue_tasks)
    AND ot.overdue_tasks_count > 0
    -- Remove claims with messages more recent than MESSAGE_THRESHOLD_HOURS
    AND lm.last_message_timestamp <= CURRENT_TIMESTAMP - INTERVAL '{{MESSAGE_THRESHOLD_HOURS}}' HOUR
ORDER BY ot.overdue_tasks_count DESC
LIMIT {{QUERY_LIMIT}};

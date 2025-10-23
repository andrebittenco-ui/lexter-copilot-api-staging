WITH claim_activity AS (
    SELECT DISTINCT
        c.id as claim_id,
        c.partner_id,
        c.stage,
        c.last_contact,
        c.last_received_message_at,
        c.last_sent_message_at,
        -- Get the most recent activity timestamp
        GREATEST(
            COALESCE(c.last_contact, 0),
            COALESCE(c.last_received_message_at, 0),
            COALESCE(c.last_sent_message_at, 0)
        ) as last_activity_timestamp,
        -- Estimate message count (may be outdated)
        COALESCE(m.message_count, 0) as message_count_estimate
    FROM {{CLAIMS_TABLE}} c
    LEFT JOIN (
        SELECT
            claim_id,
            COUNT(*) as message_count
        FROM {{MESSAGES_TABLE}}
        WHERE created_at >= FROM_UNIXTIME(%(start_timestamp)s / 1000.0)
            AND created_at <= FROM_UNIXTIME(%(end_timestamp)s / 1000.0)
        GROUP BY claim_id
    ) m ON c.id = m.claim_id
    WHERE c.partner_id = %(partner_id)s
        AND c.status = 'ACTIVE'
        AND c.ai_enabled = true
        -- Filter by activity in the target period
        AND (
            c.last_contact >= %(start_timestamp)s
            OR c.last_received_message_at >= %(start_timestamp)s
            OR c.last_sent_message_at >= %(start_timestamp)s
        )
        AND (
            c.last_contact <= %(end_timestamp)s
            OR c.last_received_message_at <= %(end_timestamp)s
            OR c.last_sent_message_at <= %(end_timestamp)s
        )
)
SELECT
    claim_id,
    partner_id,
    stage,
    last_activity_timestamp,
    message_count_estimate
FROM claim_activity
ORDER BY last_activity_timestamp DESC
LIMIT %(limit)s

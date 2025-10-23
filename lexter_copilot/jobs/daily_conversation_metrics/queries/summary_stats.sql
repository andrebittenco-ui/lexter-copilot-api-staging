WITH daily_stats AS (
    SELECT
        COUNT(DISTINCT c.id) as total_claims,
        COUNT(DISTINCT m.id) as total_messages,
        COUNT(DISTINCT CASE WHEN m.sender = 'AI' THEN m.id END) as ai_messages,
        COUNT(DISTINCT CASE WHEN m.sender = 'APPLICANT' THEN m.id END) as user_messages,
        COUNT(DISTINCT CASE WHEN m.sender = 'USER' THEN m.id END) as lawyer_messages,
        COUNT(DISTINCT CASE WHEN m.type = 'TEXT' THEN m.id END) as text_messages,
        COUNT(DISTINCT CASE WHEN m.type = 'IMAGE' THEN m.id END) as image_messages,
        COUNT(DISTINCT CASE WHEN m.type = 'DOCUMENT' THEN m.id END) as document_messages
    FROM {{CLAIMS_TABLE}} c
    LEFT JOIN {{MESSAGES_TABLE}} m ON c.id = m.claim_id
    WHERE c.partner_id = %(partner_id)s
        AND c.status = 'ACTIVE'
        AND m.created_at >= FROM_UNIXTIME(%(start_timestamp)s / 1000.0)
        AND m.created_at <= FROM_UNIXTIME(%(end_timestamp)s / 1000.0)
)
SELECT * FROM daily_stats

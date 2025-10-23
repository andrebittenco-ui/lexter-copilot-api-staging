SELECT
    ab.partner_id,
    ab.claim_id,
    ab.previous_lead_stage,
    ab.last_applicant_event_timestamp,
    last_applicant_event_timestamp as abandonment_timestamp
FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_abandonment as ab
WHERE abandonment_timestamp IS NULL
AND last_applicant_event_timestamp IS NOT NULL
AND is_abandoned = TRUE

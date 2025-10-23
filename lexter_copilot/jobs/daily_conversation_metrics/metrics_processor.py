import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

import pytz

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim
from lexter_copilot.external_services.laas_core.schemas.conversations import Message
from lexter_copilot.jobs.daily_conversation_metrics.schemas import DailyReport, DataLakeQueryResult, DataLakeStats, ProcessingStats, ValidatedClaim
from lexter_copilot.services.data_lake import DataLakeClient
from lexter_copilot.services.data_lake.helpers import get_environment_specific_query


class MetricsProcessor:
    """Processes daily conversation metrics using two-stage approach."""

    def __init__(self, partner_id: str):
        self.partner_id = partner_id
        self.brazil_tz = pytz.timezone("America/Sao_Paulo")
        self.data_lake_client = DataLakeClient()
        self.job_config = cfg.jobs.daily_conversation_metrics if cfg.jobs else None
        self.queries_dir = Path(__file__).parent / "queries"

    def process_daily_metrics(self, target_date: str) -> DailyReport:
        """Process metrics for a specific date using two-stage approach."""
        logger.info(f"Processing metrics for {target_date} using two-stage approach")

        processing_start_time = time.time()

        # Stage 1: Query data lake for candidate claims
        logger.info("STAGE 1: Querying data lake for candidate claims")
        data_lake_start_time = time.time()

        candidate_claims = self._get_candidate_claims(target_date)
        data_lake_stats = self._get_conversation_summary_stats(target_date)

        data_lake_time = time.time() - data_lake_start_time
        logger.info(f"Data lake query completed in {data_lake_time:.2f}s - Found {len(candidate_claims)} candidates")

        # Stage 2: Validate candidates via API
        logger.info("STAGE 2: Validating candidates via API")
        api_start_time = time.time()

        validated_claims = self._validate_claims_via_api(candidate_claims, target_date)

        api_time = time.time() - api_start_time
        total_time = time.time() - processing_start_time

        logger.info(f"API validation completed in {api_time:.2f}s - {len(validated_claims)} valid claims")

        # Generate processing statistics
        processing_stats = ProcessingStats(
            data_lake_candidates=len(candidate_claims),
            api_validated_claims=len([c for c in validated_claims if c.validation_status == "validated"]),
            filtered_out_claims=len([c for c in validated_claims if c.validation_status == "filtered_out"]),
            not_found_claims=len([c for c in validated_claims if c.validation_status == "not_found"]),
            processing_time_data_lake=data_lake_time,
            processing_time_api=api_time,
            processing_time_total=total_time,
        )

        # Generate consolidated report
        daily_report = self._generate_daily_report(target_date, validated_claims, processing_stats)

        if data_lake_stats:
            daily_report.data_lake_stats = DataLakeStats(**data_lake_stats)

        return daily_report

    def _validate_claims_via_api(self, candidates: List[DataLakeQueryResult], target_date: str) -> List[ValidatedClaim]:
        """Validate candidate claims via API and get real-time data."""
        logger.info(f"Validating {len(candidates)} candidates via API")

        start_timestamp, end_timestamp = self._get_timestamp_range(target_date)
        validated_claims = []

        # Process in batches to avoid memory issues
        batch_size = self.job_config.batch_size if self.job_config and self.job_config.batch_size else 50
        for i in range(0, len(candidates), batch_size):
            batch = candidates[i : i + batch_size]
            logger.info(f"Processing batch {i//batch_size + 1}/{(len(candidates)-1)//batch_size + 1}")

            for candidate in batch:
                try:
                    # Get claim via API
                    claim = laas_client.get_claim(candidate.claim_id)

                    # Validate if claim had activity in the target period
                    if not self._has_activity_in_period(claim, start_timestamp, end_timestamp):
                        validated_claims.append(
                            ValidatedClaim(
                                claim_id=candidate.claim_id,
                                partner_id=candidate.partner_id,
                                stage=claim.stage,
                                total_messages=0,
                                messages_by_type={},
                                ai_messages=0,
                                user_messages=0,
                                lawyer_messages=0,
                                average_response_time=0,
                                first_message_time=0,
                                last_message_time=0,
                                validation_status="filtered_out",
                            )
                        )
                        continue

                    # Get messages for the period
                    messages = self._get_messages_in_period(claim.id, start_timestamp, end_timestamp)

                    if not messages:
                        validated_claims.append(
                            ValidatedClaim(
                                claim_id=candidate.claim_id,
                                partner_id=candidate.partner_id,
                                stage=claim.stage,
                                total_messages=0,
                                messages_by_type={},
                                ai_messages=0,
                                user_messages=0,
                                lawyer_messages=0,
                                average_response_time=0,
                                first_message_time=0,
                                last_message_time=0,
                                validation_status="filtered_out",
                            )
                        )
                        continue

                    # Calculate metrics for this claim
                    metrics = self._calculate_claim_metrics(claim, messages)
                    metrics.validation_status = "validated"
                    validated_claims.append(metrics)

                except Exception as e:
                    logger.error(f"Error validating claim {candidate.claim_id}: {str(e)}")
                    validated_claims.append(
                        ValidatedClaim(
                            claim_id=candidate.claim_id,
                            partner_id=candidate.partner_id,
                            stage=candidate.stage or "UNKNOWN",
                            total_messages=0,
                            messages_by_type={},
                            ai_messages=0,
                            user_messages=0,
                            lawyer_messages=0,
                            average_response_time=0,
                            first_message_time=0,
                            last_message_time=0,
                            validation_status="not_found",
                        )
                    )

        logger.info(
            f"Validation completed: {len(validated_claims)} total, "
            f"{len([c for c in validated_claims if c.validation_status == 'validated'])} validated"
        )

        return validated_claims

    def _has_activity_in_period(self, claim: Claim, start_ts: int, end_ts: int) -> bool:
        """Check if claim had activity in the target period."""
        if not claim.last_message:
            return False

        return start_ts <= claim.last_message.timestamp <= end_ts

    def _get_messages_in_period(self, claim_id: str, start_ts: int, end_ts: int) -> List[Message]:
        """Get messages for a claim in the target period."""
        try:
            # Get all messages for the claim
            message_limit = str(self.job_config.message_limit_per_claim if self.job_config and self.job_config.message_limit_per_claim else 100)
            all_messages = laas_client.get_all_messages(claim_id, limit=message_limit)

            # Filter by period
            period_messages = [msg for msg in all_messages if start_ts <= msg.timestamp <= end_ts]

            return period_messages

        except Exception as e:
            logger.error(f"Error getting messages for claim {claim_id}: {str(e)}")
            return []

    def _calculate_claim_metrics(self, claim: Claim, messages: List[Message]) -> ValidatedClaim:
        """Calculate metrics for a specific claim."""
        # Count messages by type
        messages_by_type = Counter(str(msg.type) for msg in messages)

        # Count messages by sender
        ai_messages = sum(1 for msg in messages if msg.sender == "AI")
        user_messages = sum(1 for msg in messages if msg.sender == "APPLICANT")
        lawyer_messages = sum(1 for msg in messages if msg.sender == "USER")

        # Calculate response times
        response_times = self._calculate_response_times(messages)
        avg_response_time = sum(response_times) / len(response_times) if response_times else 0

        # Get time range
        timestamps = [msg.timestamp for msg in messages]
        first_message_time = min(timestamps) if timestamps else 0
        last_message_time = max(timestamps) if timestamps else 0

        return ValidatedClaim(
            claim_id=claim.id,
            partner_id=claim.partner_id,
            stage=claim.stage,
            total_messages=len(messages),
            messages_by_type=dict(messages_by_type),
            ai_messages=ai_messages,
            user_messages=user_messages,
            lawyer_messages=lawyer_messages,
            average_response_time=round(avg_response_time, 2),
            first_message_time=first_message_time,
            last_message_time=last_message_time,
            validation_status="validated",
        )

    def _calculate_response_times(self, messages: List[Message]) -> List[float]:
        """Calculate response times between messages."""
        response_times = []

        for i in range(1, len(messages)):
            prev_msg = messages[i - 1]
            curr_msg = messages[i]

            # Calculate response time only between user/assistant
            if (prev_msg.role == "user" and curr_msg.role == "assistant") or (prev_msg.role == "assistant" and curr_msg.role == "user"):
                time_diff = (curr_msg.timestamp - prev_msg.timestamp) / 1000 / 60  # em minutos
                response_times.append(time_diff)

        return response_times

    def _generate_daily_report(self, date: str, validated_claims: List[ValidatedClaim], processing_stats: ProcessingStats) -> DailyReport:
        """Generate consolidated daily report."""
        # Filter only successfully validated claims
        valid_claims = [c for c in validated_claims if c.validation_status == "validated"]

        if not valid_claims:
            return DailyReport(
                date=date,
                partner_id=self.partner_id,
                total_active_conversations=0,
                total_messages_exchanged=0,
                messages_by_type={},
                average_response_time=0,
                conversations_by_stage={},
                ai_vs_human_messages={},
                hourly_distribution={},
                response_time_distribution={},
                top_active_conversations=[],
                processing_stats=processing_stats,
            )

        # Consolidate metrics
        total_messages = sum(claim.total_messages for claim in valid_claims)

        # Aggregate message types
        all_message_types = defaultdict(int)
        for claim in valid_claims:
            for msg_type, count in claim.messages_by_type.items():
                all_message_types[msg_type] += count

        # Aggregate by stage
        stages = Counter(claim.stage for claim in valid_claims)

        # Calculate average response time
        response_times = [claim.average_response_time for claim in valid_claims if claim.average_response_time > 0]
        avg_response_time = sum(response_times) / len(response_times) if response_times else 0

        # AI vs Human messages
        total_ai = sum(claim.ai_messages for claim in valid_claims)
        total_user = sum(claim.user_messages for claim in valid_claims)
        total_lawyer = sum(claim.lawyer_messages for claim in valid_claims)

        # Top active conversations
        top_conversations = sorted(valid_claims, key=lambda x: x.total_messages, reverse=True)[:10]

        return DailyReport(
            date=date,
            partner_id=self.partner_id,
            total_active_conversations=len(valid_claims),
            total_messages_exchanged=total_messages,
            messages_by_type=dict(all_message_types),
            average_response_time=round(avg_response_time, 2),
            conversations_by_stage=dict(stages),
            ai_vs_human_messages={"AI": total_ai, "USER": total_user, "LAWYER": total_lawyer},
            hourly_distribution=self._calculate_hourly_distribution(valid_claims),
            response_time_distribution=self._calculate_response_time_distribution(response_times),
            top_active_conversations=[claim.claim_id for claim in top_conversations],
            processing_stats=processing_stats,
        )

    def _calculate_hourly_distribution(self, claims: List[ValidatedClaim]) -> Dict[str, int]:
        """Calculate hourly distribution of messages."""
        # TODO: Implement hourly distribution logic
        return {}

    def _calculate_response_time_distribution(self, response_times: List[float]) -> Dict[str, int]:
        """Calculate response time distribution."""
        if not response_times:
            return {}

        # Categorize response times
        distribution = {"0-5min": 0, "5-15min": 0, "15-30min": 0, "30-60min": 0, "60min+": 0}

        for response_time in response_times:
            if response_time <= 5:
                distribution["0-5min"] += 1
            elif response_time <= 15:
                distribution["5-15min"] += 1
            elif response_time <= 30:
                distribution["15-30min"] += 1
            elif response_time <= 60:
                distribution["30-60min"] += 1
            else:
                distribution["60min+"] += 1

        return distribution

    def _get_candidate_claims(self, target_date: str) -> List[DataLakeQueryResult]:
        """Get claims that potentially had activity on target date from data lake."""
        logger.info(f"Querying data lake for claims with activity on {target_date}")

        # Get query file based on environment
        query_path = get_environment_specific_query(self.queries_dir, "candidate_claims")
        if not query_path:
            logger.error("Candidate claims query file not found")
            return []

        # Convert target date to timestamp range
        start_timestamp, end_timestamp = self._get_timestamp_range(target_date)

        # Get limit from config or use default
        limit = self.job_config.candidate_claims_limit if self.job_config and self.job_config.candidate_claims_limit else 2000

        # Query parameters
        params = {"partner_id": self.partner_id, "start_timestamp": start_timestamp, "end_timestamp": end_timestamp, "limit": limit}

        try:
            df = self.data_lake_client.execute_query(query_path, params=params)
            logger.info(f"Found {len(df)} candidate claims from data lake")

            # Convert to DataLakeQueryResult objects
            results = []
            for _, row in df.iterrows():
                results.append(
                    DataLakeQueryResult(
                        claim_id=str(row["claim_id"]),
                        partner_id=str(row["partner_id"]),
                        last_activity_timestamp=int(row["last_activity_timestamp"]),
                        message_count_estimate=int(row["message_count_estimate"]),
                        stage=str(row.get("stage")) if row.get("stage") is not None else None,
                    )
                )

            return results

        except Exception as e:
            logger.error(f"Error querying data lake: {str(e)}")
            # Fallback to empty list - will be handled by API validation
            return []

    def _get_conversation_summary_stats(self, target_date: str) -> Dict:
        """Get summary statistics for the target date from data lake."""
        logger.info(f"Getting summary stats for {target_date}")

        # Get query file based on environment
        query_path = get_environment_specific_query(self.queries_dir, "summary_stats")
        if not query_path:
            logger.error("Summary stats query file not found")
            return {}

        # Convert target date to timestamp range
        start_timestamp, end_timestamp = self._get_timestamp_range(target_date)

        # Query parameters
        params = {"partner_id": self.partner_id, "start_timestamp": start_timestamp, "end_timestamp": end_timestamp}

        try:
            df = self.data_lake_client.execute_query(query_path, params=params)

            if df.empty:
                return {}

            return df.iloc[0].to_dict()

        except Exception as e:
            logger.error(f"Error getting summary stats: {str(e)}")
            return {}

    def _get_timestamp_range(self, date_str: str) -> Tuple[int, int]:
        """Convert date string to timestamp range."""
        target_date = datetime.strptime(date_str, "%Y-%m-%d")
        brazil_date = self.brazil_tz.localize(target_date)

        start_utc = brazil_date.astimezone(pytz.UTC)
        end_utc = start_utc + timedelta(days=1)

        return int(start_utc.timestamp() * 1000), int(end_utc.timestamp() * 1000)

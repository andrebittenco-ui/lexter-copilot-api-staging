"""CRUD operations for WhatsApp Crew QA analysis."""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union
from uuid import UUID

from boto3.dynamodb.conditions import Key

from lexter_copilot.constants import GSI1, GSI1_PK, PK, SK
from lexter_copilot.core.app_logger import logger
from lexter_copilot.crud import base
from lexter_copilot.schemas.base import DynamoDBResponse
from lexter_copilot.services.whatsapp_crew_qa import keys
from lexter_copilot.services.whatsapp_crew_qa.functions.detect_inappropriate_tone import ToneAnalysisResult
from lexter_copilot.services.whatsapp_crew_qa.functions.detect_repetitive_responses import RepetitiveAnalysisResult
from lexter_copilot.services.whatsapp_crew_qa.functions.detect_unavailable_services import UnavailableServicesAnalysisResult
from lexter_copilot.services.whatsapp_crew_qa.schemas import (
    QAAnalysisFilter,
    QAAnalysisSummary,
    RepetitiveAnalysisDB,
    ToneAnalysisDB,
    UnavailableServicesAnalysisDB,
)


def insert_qa_analysis(table, qa_analysis) -> None:
    """Insert a new QA analysis result into the database."""
    try:
        table.put_item(Item=qa_analysis.model_dump(by_alias=True))
        logger.info(f"Successfully inserted QA analysis for claim {qa_analysis.claim_id}")
    except Exception as e:
        logger.error(f"Error inserting QA analysis for claim {qa_analysis.claim_id}: {str(e)}")
        raise


def get_qa_analysis(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    timestamp: datetime,
):
    """Get a specific QA analysis result."""
    try:
        qa_key = keys.qa_analysis_key(partner_id, claim_id, timestamp)
        response = table.get_item(Key=qa_key)

        if "Item" not in response:
            return None

        return response["Item"]
    except Exception as e:
        logger.error(f"Error getting QA analysis for claim {claim_id}: {str(e)}")
        raise


def get_latest_qa_analysis(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
):
    """Get the most recent QA analysis for a claim."""
    try:
        query_key = keys.qa_analyses_by_claim_key(partner_id, claim_id)

        response = table.query(
            KeyConditionExpression=Key(PK).eq(query_key[PK]) & Key(SK).begins_with(query_key[SK]),
            ScanIndexForward=False,  # Most recent first
            Limit=1,
        )

        items = response.get("Items", [])
        if not items:
            return None

        return items[0]
    except Exception as e:
        logger.error(f"Error getting latest QA analysis for claim {claim_id}: {str(e)}")
        raise


def get_qa_analyses_by_claim(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    limit: int = 10,
) -> List[dict]:
    """Get all QA analyses for a specific claim."""
    try:
        query_key = keys.qa_analyses_by_claim_key(partner_id, claim_id)

        response = table.query(
            KeyConditionExpression=Key(PK).eq(query_key[PK]) & Key(SK).begins_with(query_key[SK]),
            ScanIndexForward=False,  # Most recent first
            Limit=limit,
        )

        items = response.get("Items", [])
        return items
    except Exception as e:
        logger.error(f"Error getting QA analyses for claim {claim_id}: {str(e)}")
        raise


def get_all_qa_analyses(
    table,
    limit: int = 100,
    last_evaluated_key: Optional[Dict] = None,
) -> DynamoDBResponse:
    """Get all QA analyses ordered chronologically."""
    try:
        query_params = {
            "IndexName": GSI1,
            "KeyConditionExpression": Key(GSI1_PK).eq(keys.qa_analysis_gsi1_pk()),
            "ScanIndexForward": False,  # Most recent first
            "Limit": limit,
        }

        if last_evaluated_key:
            query_params["ExclusiveStartKey"] = last_evaluated_key

        response = table.query(**query_params)

        items = response.get("Items", [])

        return DynamoDBResponse(
            Items=items,
            LastEvaluatedKey=response.get("LastEvaluatedKey"),
            Count=response.get("Count", 0),
            ScannedCount=response.get("ScannedCount", 0),
        )
    except Exception as e:
        logger.error(f"Error getting all QA analyses: {str(e)}")
        raise


def delete_qa_analysis(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    timestamp: datetime,
) -> bool:
    """Delete a specific QA analysis."""
    try:
        qa_key = keys.qa_analysis_key(partner_id, claim_id, timestamp)

        response = table.delete_item(
            Key=qa_key,
            ReturnValues="ALL_OLD",
        )

        deleted = "Attributes" in response
        if deleted:
            logger.info(f"Successfully deleted QA analysis for claim {claim_id}")
        else:
            logger.warning(f"QA analysis for claim {claim_id} not found for deletion")

        return deleted
    except Exception as e:
        logger.error(f"Error deleting QA analysis for claim {claim_id}: {str(e)}")
        raise


def get_qa_analyses_by_filter(
    table,
    filter_params: QAAnalysisFilter,
    limit: int = 100,
    last_evaluated_key: Optional[Dict] = None,
) -> DynamoDBResponse:
    """Get QA analyses based on filter parameters."""
    try:
        if filter_params.claim_id and filter_params.partner_id:
            # Use specific claim query if both are provided
            analyses = get_qa_analyses_by_claim(
                table,
                filter_params.partner_id,
                filter_params.claim_id,
                limit,
            )
            return DynamoDBResponse(Items=analyses, Count=len(analyses))

        # Use GSI for general queries
        query_params = {
            "IndexName": GSI1,
            "KeyConditionExpression": Key(GSI1_PK).eq(keys.qa_analysis_gsi1_pk()),
            "ScanIndexForward": False,
            "Limit": limit,
        }

        if last_evaluated_key:
            query_params["ExclusiveStartKey"] = last_evaluated_key

        # Add date filters if provided
        if filter_params.date_start or filter_params.date_end:
            from boto3.dynamodb.conditions import Attr

            if filter_params.date_start and filter_params.date_end:
                start_ts = filter_params.date_start.timestamp()
                end_ts = filter_params.date_end.timestamp()
                query_params["FilterExpression"] = Attr("timestamp").between(start_ts, end_ts)
            elif filter_params.date_start:
                start_ts = filter_params.date_start.timestamp()
                query_params["FilterExpression"] = Attr("timestamp").gte(start_ts)
            elif filter_params.date_end:
                end_ts = filter_params.date_end.timestamp()
                query_params["FilterExpression"] = Attr("timestamp").lte(end_ts)

        response = table.query(**query_params)

        items = response.get("Items", [])

        # Apply additional filters in memory (could be optimized with proper GSI design)
        filtered_items = _apply_memory_filters(items, filter_params)

        return DynamoDBResponse(
            Items=filtered_items,
            LastEvaluatedKey=response.get("LastEvaluatedKey"),
            Count=len(filtered_items),
            ScannedCount=response.get("ScannedCount", 0),
        )
    except Exception as e:
        logger.error(f"Error getting filtered QA analyses: {str(e)}")
        raise


def _apply_memory_filters(
    items: List[dict],
    filter_params: QAAnalysisFilter,
) -> List[dict]:
    """Apply filters that can't be done at the database level."""
    filtered = items

    if filter_params.min_quality_score is not None:
        filtered = [item for item in filtered if item.get("overall_quality_score", 0) >= filter_params.min_quality_score]

    if filter_params.max_quality_score is not None:
        filtered = [item for item in filtered if item.get("overall_quality_score", 0) <= filter_params.max_quality_score]

    if filter_params.issue_types:
        filtered = [item for item in filtered if any(issue.get("issue_type") in filter_params.issue_types for issue in item.get("issues_found", []))]

    if filter_params.severity_levels:
        filtered = [
            item for item in filtered if any(issue.get("severity") in filter_params.severity_levels for issue in item.get("issues_found", []))
        ]

    if filter_params.agent_names:
        filtered = [item for item in filtered if any(issue.get("agent_name") in filter_params.agent_names for issue in item.get("issues_found", []))]

    return filtered


def get_qa_summary(
    table,
    partner_id: Optional[str] = None,
    days_back: int = 30,
) -> QAAnalysisSummary:
    """Generate summary statistics for QA analyses."""
    try:
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)

        # Get analyses in the date range
        filter_params = QAAnalysisFilter(
            partner_id=partner_id,
            date_start=start_date,
            date_end=end_date,
        )

        response = get_qa_analyses_by_filter(table, filter_params, limit=1000)
        analyses = response.Items

        if not analyses:
            return _create_empty_summary()

        # Calculate basic metrics
        total_analyses = len(analyses)
        total_issues = sum(len(analysis.get("issues_found", [])) for analysis in analyses)
        avg_quality_score = sum(analysis.get("overall_quality_score", 0.5) for analysis in analyses) / total_analyses

        # Calculate distributions and performance metrics
        issue_type_counts = _calculate_issue_type_distribution(analyses)
        severity_counts = _calculate_severity_distribution(analyses)
        agent_performance = _calculate_agent_performance(analyses)
        trend_data = _calculate_trend_data(analyses)

        return QAAnalysisSummary(
            total_analyses=total_analyses,
            total_issues=total_issues,
            avg_quality_score=avg_quality_score,
            issue_type_distribution=issue_type_counts,
            severity_distribution=severity_counts,
            agent_performance=agent_performance,
            trend_data=trend_data,
        )
    except Exception as e:
        logger.error(f"Error generating QA summary: {str(e)}")
        raise


def _create_empty_summary() -> QAAnalysisSummary:
    """Create an empty summary for when no analyses are found."""
    return QAAnalysisSummary(
        total_analyses=0,
        total_issues=0,
        avg_quality_score=0.0,
        issue_type_distribution={},
        severity_distribution={},
        agent_performance={},
        trend_data={},
    )


def _calculate_issue_type_distribution(analyses: List[dict]) -> Dict:
    """Calculate issue type distribution from analyses."""
    issue_type_counts = {}
    for analysis in analyses:
        for issue in analysis.get("issues_found", []):
            issue_type = issue.get("issue_type")
            if issue_type:
                issue_type_counts[issue_type] = issue_type_counts.get(issue_type, 0) + 1
    return issue_type_counts


def _calculate_severity_distribution(analyses: List[dict]) -> Dict:
    """Calculate severity distribution from analyses."""
    severity_counts = {}
    for analysis in analyses:
        for issue in analysis.get("issues_found", []):
            severity = issue.get("severity")
            if severity:
                severity_counts[severity] = severity_counts.get(severity, 0) + 1
    return severity_counts


def _calculate_agent_performance(analyses: List[dict]) -> Dict:
    """Calculate agent performance metrics from analyses."""
    agent_stats = {}
    for analysis in analyses:
        for issue in analysis.get("issues_found", []):
            agent_name = issue.get("agent_name")
            if agent_name:
                if agent_name not in agent_stats:
                    agent_stats[agent_name] = {"issues": 0, "quality_scores": []}
                agent_stats[agent_name]["issues"] += 1

        # Collect quality scores by agent (simplified - would need more detailed tracking)
        for issue in analysis.get("issues_found", []):
            agent_name = issue.get("agent_name")
            if agent_name and agent_name in agent_stats:
                agent_stats[agent_name]["quality_scores"].append(analysis.get("overall_quality_score", 0.5))

    # Convert agent stats to final format
    agent_performance = {}
    for agent_name, stats in agent_stats.items():
        avg_score = sum(stats["quality_scores"]) / len(stats["quality_scores"]) if stats["quality_scores"] else 0.5
        agent_performance[agent_name] = {
            "avg_quality_score": avg_score,
            "total_issues": stats["issues"],
            "issues_per_analysis": stats["issues"] / max(1, len(stats["quality_scores"])),
        }
    return agent_performance


def _calculate_trend_data(analyses: List[dict]) -> Dict:
    """Calculate trend data from analyses."""
    trend_data = {}
    for analysis in analyses:
        timestamp = analysis.get("timestamp")
        if timestamp:
            if isinstance(timestamp, str):
                date_str = timestamp[:10]  # Extract date part
            else:
                date_str = timestamp.strftime("%Y-%m-%d")

            if date_str not in trend_data:
                trend_data[date_str] = []
            trend_data[date_str].append(analysis.get("overall_quality_score", 0.5))

    # Convert to daily averages
    for date_str in trend_data:
        scores = trend_data[date_str]
        trend_data[date_str] = [sum(scores) / len(scores)]

    return trend_data


# Individual analysis update functions following claim_configs pattern


def update_tone_analysis(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    tone_analysis: "ToneAnalysisResult",
) -> bool:
    """Update the tone analysis for a claim."""
    try:
        # Create DB model for tone analysis
        tone_db = ToneAnalysisDB(
            claim_id=claim_id,
            partner_id=partner_id,
            overall_tone_quality=tone_analysis.overall_tone_quality,
            empathy_level=tone_analysis.empathy_level,
            professionalism_level=tone_analysis.professionalism_level,
            tone_insights=tone_analysis.tone_insights,
            analysis_summary=tone_analysis.analysis_summary,
        )

        # Insert the tone analysis
        base.insert_item(table, tone_db)
        logger.info(f"Successfully updated tone analysis for claim {claim_id}")
        return True

    except Exception as e:
        logger.error(f"Error updating tone analysis for claim {claim_id}: {str(e)}")
        raise


def update_repetitive_analysis(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    repetitive_analysis: "RepetitiveAnalysisResult",
) -> bool:
    """Update the repetitive analysis for a claim."""
    try:
        # Create DB model for repetitive analysis
        repetitive_db = RepetitiveAnalysisDB(
            claim_id=claim_id,
            partner_id=partner_id,
            repetition_level=repetitive_analysis.repetition_level,
            similarity_assessment=repetitive_analysis.similarity_assessment,
            repetitive_pairs_found=repetitive_analysis.repetitive_pairs_found,
            patterns_detected=repetitive_analysis.patterns_detected,
            analysis_summary=repetitive_analysis.analysis_summary,
        )

        # Insert the repetitive analysis
        base.insert_item(table, repetitive_db)
        logger.info(f"Successfully updated repetitive analysis for claim {claim_id}")
        return True

    except Exception as e:
        logger.error(f"Error updating repetitive analysis for claim {claim_id}: {str(e)}")
        raise


def update_unavailable_services_analysis(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    unavailable_services_analysis: "UnavailableServicesAnalysisResult",
) -> bool:
    """Update the unavailable services analysis for a claim."""
    try:
        # Create DB model for unavailable services analysis
        unavailable_services_db = UnavailableServicesAnalysisDB(
            claim_id=claim_id,
            partner_id=partner_id,
            service_mention_severity=unavailable_services_analysis.service_mention_severity,
            unavailable_services_found=unavailable_services_analysis.unavailable_services_found,
            services_mentioned=unavailable_services_analysis.services_mentioned,
            service_categories=unavailable_services_analysis.service_categories,
            analysis_summary=unavailable_services_analysis.analysis_summary,
        )

        # Insert the unavailable services analysis
        base.insert_item(table, unavailable_services_db)
        logger.info(f"Successfully updated unavailable services analysis for claim {claim_id}")
        return True

    except Exception as e:
        logger.error(f"Error updating unavailable services analysis for claim {claim_id}: {str(e)}")
        raise


# Getter functions for individual analyses


def get_latest_tone_analysis(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
) -> Optional[dict]:
    """Get the most recent tone analysis for a claim."""
    try:
        query_key = keys.qa_analyses_by_claim_key(partner_id, claim_id)

        response = table.query(
            KeyConditionExpression=Key(PK).eq(f"{query_key[PK]}#TONE") & Key(SK).begins_with(query_key[SK]),
            ScanIndexForward=False,  # Most recent first
            Limit=1,
        )

        items = response.get("Items", [])
        return items[0] if items else None
    except Exception as e:
        logger.error(f"Error getting latest tone analysis for claim {claim_id}: {str(e)}")
        raise


def get_latest_repetitive_analysis(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
) -> Optional[dict]:
    """Get the most recent repetitive analysis for a claim."""
    try:
        query_key = keys.qa_analyses_by_claim_key(partner_id, claim_id)

        response = table.query(
            KeyConditionExpression=Key(PK).eq(f"{query_key[PK]}#REPETITIVE") & Key(SK).begins_with(query_key[SK]),
            ScanIndexForward=False,  # Most recent first
            Limit=1,
        )

        items = response.get("Items", [])
        return items[0] if items else None
    except Exception as e:
        logger.error(f"Error getting latest repetitive analysis for claim {claim_id}: {str(e)}")
        raise


def get_latest_unavailable_services_analysis(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
) -> Optional[dict]:
    """Get the most recent unavailable services analysis for a claim."""
    try:
        query_key = keys.qa_analyses_by_claim_key(partner_id, claim_id)

        response = table.query(
            KeyConditionExpression=Key(PK).eq(f"{query_key[PK]}#UNAVAILABLE_SERVICES") & Key(SK).begins_with(query_key[SK]),
            ScanIndexForward=False,  # Most recent first
            Limit=1,
        )

        items = response.get("Items", [])
        return items[0] if items else None
    except Exception as e:
        logger.error(f"Error getting latest unavailable services analysis for claim {claim_id}: {str(e)}")
        raise

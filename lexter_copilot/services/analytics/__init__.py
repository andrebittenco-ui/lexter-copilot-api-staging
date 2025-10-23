"""Analytics Service - Intelligent data analysis using data lake and AI agents."""

from lexter_copilot.services.analytics.agent import data_analysis_agent, invoke_analysis_agent, invoke_sql_agent, sql_query_agent
from lexter_copilot.services.analytics.logic import AnalyticsService, analyze_question, create_analytics_service, get_sample_insights
from lexter_copilot.services.analytics.schemas import (
    AnalyticsConfig,
    AnalyticsQuery,
    AnalyticsResult,
    DataAnalysisResult,
    KnowledgeBaseContext,
    QueryType,
    SQLQueryResult,
)

__all__ = [
    # Main service classes
    "AnalyticsService",
    "analyze_question",
    "create_analytics_service",
    # Schema classes
    "AnalyticsConfig",
    "AnalyticsQuery",
    "AnalyticsResult",
    "DataAnalysisResult",
    "KnowledgeBaseContext",
    "QueryType",
    "SQLQueryResult",
    # Agent functions
    "sql_query_agent",
    "data_analysis_agent",
    "invoke_sql_agent",
    "invoke_analysis_agent",
    # Utility functions
    "get_sample_insights",
]

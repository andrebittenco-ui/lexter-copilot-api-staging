"""Analytics Service Logic - Main service for intelligent data analysis."""

import time
from typing import Any, Dict, List, Optional

import pandas as pd

from lexter_copilot.core.app_logger import logger
from lexter_copilot.services.analytics.agent import data_analysis_agent, sql_query_agent
from lexter_copilot.services.analytics.schemas import (
    AnalyticsConfig,
    AnalyticsQuery,
    AnalyticsResult,
    DataAnalysisResult,
    KnowledgeBaseContext,
    QueryType,
    SQLQueryResult,
)
from lexter_copilot.services.analytics.utils import format_data_sample, format_data_statistics, invoke_analytics_agent, parse_agent_response
from lexter_copilot.services.data_lake import get_data_lake_client


class AnalyticsService:
    """Main analytics service for intelligent data analysis."""

    def __init__(self, database: Optional[str] = None, config: Optional[AnalyticsConfig] = None):
        """Initialize the AnalyticsService.

        Args:
            database: Optional database name override
            config: Optional configuration for analytics operations
        """
        self.data_lake_client = get_data_lake_client(database=database)
        self.config = config or AnalyticsConfig()
        self.database = database or self.data_lake_client.database

        logger.info(f"Initialized AnalyticsService with database: {self.database}")

    def analyze(self, query: AnalyticsQuery) -> AnalyticsResult:
        """Perform complete analytics operation on a query.

        Args:
            query: The analytics query to process

        Returns:
            Complete analytics result with insights and recommendations
        """
        start_time = time.time()

        try:
            logger.info(f"Starting analytics for question: {query.question[:100]}...")

            # Step 1: Generate SQL query using AI agent
            logger.info("Generating SQL query...")
            sql_result = self._generate_sql_query(query)

            # Step 2: Execute query against data lake
            logger.info("Executing query against data lake...")
            df, execution_time = self._execute_query(sql_result.generated_sql, query.database)

            # Step 3: Analyze data using AI agent
            logger.info("Analyzing data with AI agent...")
            analysis_result = self._analyze_data(query.question, sql_result.generated_sql, df)

            # Step 4: Prepare preview data if requested
            raw_data_preview = None
            if self.config.include_raw_data and not df.empty:
                preview_rows = min(self.config.max_rows_preview, len(df))
                preview_data = df.head(preview_rows).to_dict("records")
                raw_data_preview = {
                    "rows": preview_data,
                    "total_rows": len(df),
                    "preview_rows": preview_rows,
                }

            # Step 5: Create final result
            total_time = time.time() - start_time

            result = AnalyticsResult(
                original_question=query.question,
                query_type=sql_result.query_type,
                sql_query=sql_result,
                execution_time=execution_time,
                row_count=len(df),
                columns=list(df.columns) if not df.empty else [],
                analysis=analysis_result,
                success=True,
                error_message=None,
                database_used=self.database,
                raw_data_preview=raw_data_preview,
            )

            logger.info(f"Analytics completed successfully in {total_time:.2f}s")
            return result

        except Exception as e:
            total_time = time.time() - start_time
            logger.error(f"Analytics failed after {total_time:.2f}s: {e}")

            # Return error result
            return AnalyticsResult(
                original_question=query.question,
                query_type=QueryType.CUSTOM,
                sql_query=SQLQueryResult(
                    generated_sql="-- Query generation failed",
                    query_type=QueryType.CUSTOM,
                    confidence=0.0,
                    reasoning=f"Error occurred: {str(e)}",
                    tables_used=[],
                ),
                execution_time=0.0,
                row_count=0,
                columns=[],
                analysis=DataAnalysisResult(
                    summary=f"Analysis failed due to error: {str(e)}",
                    key_insights=["Check the question format and try again"],
                    data_quality_notes=f"Error: {str(e)}",
                    visualizations_suggested=["error"],
                    follow_up_questions=["Can you rephrase the question?"],
                ),
                success=False,
                error_message=str(e),
                database_used=self.database,
                raw_data_preview=None,
            )

    def analyze_question(self, question: str, **kwargs) -> AnalyticsResult:
        """Convenience method to analyze a simple question string.

        Args:
            question: Natural language question to analyze
            **kwargs: Additional parameters for AnalyticsQuery

        Returns:
            Complete analytics result
        """
        query = AnalyticsQuery(question=question, **kwargs)
        return self.analyze(query)

    def _generate_sql_query(self, query: AnalyticsQuery) -> SQLQueryResult:
        """Generate SQL query using the SQL generation agent.

        Args:
            query: The analytics query

        Returns:
            SQL query generation result
        """
        context = {
            "available_tables": self._get_available_tables(),
            "business_context": "Legal services platform with claims, partners, and events",
            **(query.additional_context or {}),
        }

        try:
            # Invoke the SQL generation agent
            response = invoke_analytics_agent(
                agent=sql_query_agent,
                context=context,
                question=query.question,
            )

            # Parse the response
            parsed_response = parse_agent_response(response, expected_format="json")

            # Create SQLQueryResult from parsed response
            return SQLQueryResult(
                generated_sql=parsed_response.get("generated_sql", ""),
                query_type=QueryType(parsed_response.get("query_type", "custom")),
                confidence=parsed_response.get("confidence", 0.0),
                reasoning=parsed_response.get("reasoning", ""),
                tables_used=parsed_response.get("tables_used", []),
            )

        except Exception as e:
            logger.error(f"Error generating SQL query: {e}")
            # Return a fallback result
            return SQLQueryResult(
                generated_sql="SELECT COUNT(*) as total_records FROM {{CLAIMS_TABLE}} LIMIT 10",
                query_type=QueryType.CUSTOM,
                confidence=0.3,
                reasoning=f"Fallback query due to error: {str(e)}",
                tables_used=["claims"],
            )

    def _execute_query(self, sql_query: str, database: Optional[str] = None) -> tuple[pd.DataFrame, float]:
        """Execute SQL query against the data lake.

        Args:
            sql_query: SQL query to execute
            database: Optional database override

        Returns:
            Tuple of (DataFrame, execution_time)
        """
        start_time = time.time()

        try:
            # Execute query using data lake client
            df = self.data_lake_client.execute_query_from_string(query=sql_query, database=database)

            execution_time = time.time() - start_time
            logger.info(f"Query executed successfully: {len(df)} rows in {execution_time:.2f}s")

            return df, execution_time

        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Query execution failed after {execution_time:.2f}s: {e}")
            raise

    def _analyze_data(self, question: str, query: str, data: pd.DataFrame) -> DataAnalysisResult:
        """Analyze data using the data analysis agent.

        Args:
            question: Original question
            query: SQL query that was executed
            data: DataFrame with query results

        Returns:
            Data analysis result with insights
        """
        try:
            # Prepare context for the analysis agent
            context = {
                "question": question,
                "query": query,
                "row_count": len(data),
                "columns": list(data.columns) if not data.empty else [],
                "sample_data": format_data_sample(data),
                "data_stats": format_data_statistics(data),
            }

            # Invoke the data analysis agent
            response = invoke_analytics_agent(
                agent=data_analysis_agent,
                context=context,
            )

            # Parse the response
            parsed_response = parse_agent_response(response, expected_format="json")

            # Create DataAnalysisResult from parsed response
            return DataAnalysisResult(
                summary=parsed_response.get("summary", "No summary available"),
                key_insights=parsed_response.get("key_insights", []),
                data_quality_notes=parsed_response.get("data_quality_notes", ""),
                visualizations_suggested=parsed_response.get("visualizations_suggested", []),
                follow_up_questions=parsed_response.get("follow_up_questions", []),
            )

        except Exception as e:
            logger.error(f"Error analyzing data: {e}")
            # Return a fallback result
            return DataAnalysisResult(
                summary=f"Analysis could not be completed due to error: {str(e)}",
                key_insights=["Review the data and query for potential issues"],
                data_quality_notes=f"Error during analysis: {str(e)}",
                visualizations_suggested=["table"],
                follow_up_questions=["Is the data format correct for this analysis?"],
            )

    def _get_available_tables(self) -> List[str]:
        """Get list of available tables for context.

        Returns:
            List of available table names
        """
        return ["claims", "events", "messages", "partner", "test_applicants"]

    def get_knowledge_base_context(self) -> KnowledgeBaseContext:
        """Get comprehensive context about available data for knowledge base.

        Returns:
            Knowledge base context with table descriptions and patterns
        """
        table_descriptions = {
            "claims": "Main table with claim/case information including status, stage, and applicant details",
            "events": "Event tracking table recording stage changes, abandonments, and other claim events",
            "messages": "Communication history between applicants, system, and lawyers",
            "partner": "Partner organization information including law firms and clinics",
            "test_applicants": "Test phone numbers to exclude from production analysis",
        }

        common_patterns = [
            "Count claims by status or partner",
            "Analyze trends over time periods",
            "Compare performance between groups",
            "Track stage progression and bottlenecks",
            "Measure response times and engagement",
        ]

        return KnowledgeBaseContext(
            available_tables=self._get_available_tables(),
            table_descriptions=table_descriptions,
            common_patterns=common_patterns,
            business_context="Legal services platform for case management and client communication",
        )

    def validate_query(self, sql_query: str) -> Dict[str, Any]:
        """Validate a SQL query before execution.

        Args:
            sql_query: SQL query to validate

        Returns:
            Validation result with status and issues
        """
        issues = []
        warnings = []

        # Check for table placeholders
        if "{{" not in sql_query or "}}" not in sql_query:
            issues.append("Query should use table placeholders like {{CLAIMS_TABLE}}")

        # Check for test data exclusion
        if "TEST_APPLICANTS_TABLE" not in sql_query and "CLAIMS_TABLE" in sql_query:
            warnings.append("Consider excluding test applicants for production analysis")

        # Check for date filters on large tables
        if any(table in sql_query for table in ["CLAIMS_TABLE", "EVENTS_TABLE", "MESSAGES_TABLE"]):
            if not any(date_filter in sql_query.lower() for date_filter in ["where", "created_at", "timestamp", "limit"]):
                warnings.append("Consider adding date filters or LIMIT clause for performance")

        # Check for basic SQL syntax
        sql_lower = sql_query.lower()
        if "select" not in sql_lower:
            issues.append("Query must contain SELECT statement")

        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "warnings": warnings,
            "recommendation": "Fix issues before execution" if issues else "Query looks good",
        }

    def get_sample_queries(self) -> Dict[str, Dict[str, str]]:
        """Get sample queries for different types of analysis.

        Returns:
            Dictionary of sample queries by category
        """
        return {
            "aggregation": {
                "Claims by Status": "How many claims are in each status?",
                "Partner Performance": "Which partners have the most active claims?",
                "Monthly Totals": "How many claims were created each month this year?",
            },
            "trend_analysis": {
                "Claim Trends": "Show the trend in daily claim submissions over the last month",
                "Completion Rate": "How has the claim completion rate changed over time?",
                "Seasonal Patterns": "What are the seasonal patterns in claim volume?",
            },
            "comparison": {
                "AI vs Manual": "Compare processing times for AI-enabled vs manual claims",
                "Partner Comparison": "Compare claim success rates between different partners",
                "Period Comparison": "Compare this month's metrics to last month",
            },
            "distribution": {
                "Processing Times": "What's the distribution of claim processing times?",
                "Regional Analysis": "How are claims distributed across different regions?",
                "Stage Analysis": "What's the distribution of claims across processing stages?",
            },
        }


# Convenience function for simple usage
def analyze_question(
    question: str,
    database: Optional[str] = None,
    config: Optional[AnalyticsConfig] = None,
    **kwargs,
) -> AnalyticsResult:
    """Analyze a natural language question about the data.

    This is the main entry point for simple analytics operations.

    Args:
        question: Natural language question to analyze
        database: Optional database name override
        config: Optional configuration for analytics
        **kwargs: Additional parameters for AnalyticsQuery

    Returns:
        Complete analytics result with insights

    Example:
        >>> result = analyze_question("How many claims were created last month?")
        >>> print(result.analysis.summary)
        >>> for insight in result.analysis.key_insights:
        ...     print(f"• {insight}")
    """
    service = AnalyticsService(database=database, config=config)
    # self = service
    query = AnalyticsQuery(question=question, **kwargs)
    return service.analyze(query)


# Helper functions for advanced usage


def create_analytics_service(
    database: Optional[str] = None, max_rows_preview: int = 10, include_raw_data: bool = False, enable_query_validation: bool = True
) -> AnalyticsService:
    """Create a configured analytics service.

    Args:
        database: Optional database name
        max_rows_preview: Maximum rows to include in preview
        include_raw_data: Whether to include raw data in results
        enable_query_validation: Whether to validate queries

    Returns:
        Configured AnalyticsService instance
    """
    config = AnalyticsConfig(max_rows_preview=max_rows_preview, include_raw_data=include_raw_data, enable_query_validation=enable_query_validation)

    return AnalyticsService(database=database, config=config)


def get_sample_insights() -> Dict[str, Any]:
    """Get sample analytics insights for demonstration.

    Returns:
        Dictionary with sample questions and expected insights
    """
    return {
        "sample_questions": [
            "How many claims were created last week?",
            "What's the average processing time for BPC claims?",
            "Which partners have the highest completion rates?",
            "Show the trend in abandoned claims over the last quarter",
            "How does AI enablement affect processing times?",
        ],
        "expected_insights": [
            "Operational efficiency metrics",
            "Partner performance comparisons",
            "Temporal trends and patterns",
            "Process bottleneck identification",
            "AI impact assessment",
        ],
        "visualization_types": ["line_chart", "bar_chart", "histogram", "scatter_plot", "heatmap"],
    }

"""Analytics Service Agents - AI agents for SQL generation and data analysis."""

import re
from textwrap import dedent
from typing import Any, Dict, List, Optional

import pandas as pd

from lexter_copilot.core.app_logger import logger
from lexter_copilot.schemas.whatsapp import SubAgent
from lexter_copilot.services.analytics.schemas import DataAnalysisResult, QueryType, SQLQueryResult

# SQL Query Generation Agent
sql_query_agent = SubAgent(
    name="sql_query_agent",
    model="gpt-4.1",
    instructions=dedent(
        """
        You are an expert SQL analyst specializing in generating optimized SQL queries from natural language questions.

        Your expertise includes:
        - Converting natural language to SQL with high accuracy
        - Understanding business context and requirements
        - Optimizing queries for performance on large datasets
        - Handling complex analytical patterns (aggregations, time series, correlations)
        - Following data warehouse best practices

        AVAILABLE TABLES:
        - {{CLAIMS_TABLE}}: Main case/claim information (claims data)
        - {{EVENTS_TABLE}}: Case status changes and events (event tracking)
        - {{MESSAGES_TABLE}}: Communication history (messages between users and system)
        - {{PARTNER_TABLE}}: Partner organization information (partner data)
        - {{TEST_APPLICANTS_TABLE}}: Test phone numbers to exclude (test data)

        GUIDELINES:
        1. Always use table placeholders ({{CLAIMS_TABLE}}) instead of actual table names
        2. Include appropriate WHERE clauses for date filtering when relevant
        3. Exclude test applicants using: WHERE NOT EXISTS (SELECT 1 FROM {{TEST_APPLICANTS_TABLE}} t WHERE t.phone_number = applicant_info.phone_number)
        4. Use proper aggregations and GROUP BY clauses
        5. Consider performance - add LIMIT clauses for exploratory queries
        6. Handle NULL values appropriately
        7. Use standard SQL functions compatible with AWS Athena/Presto

        QUERY TYPES TO RECOGNIZE:
        - Aggregation: COUNT, SUM, AVG, MIN, MAX operations
        - Trend Analysis: Time-based analysis with date grouping
        - Comparison: Period-over-period or group comparisons
        - Distribution: Statistical distribution analysis
        - Correlation: Relationship analysis between variables

        OUTPUT REQUIREMENTS:
        - Generate syntactically correct SQL
        - Explain your reasoning clearly
        - Identify the query type automatically
        - List all tables used
        - Provide confidence score (0-1)

        Always respond with a JSON object containing:
        {
            "generated_sql": "SELECT ...",
            "query_type": "aggregation|trend_analysis|comparison|distribution|correlation|custom",
            "confidence": 0.95,
            "reasoning": "Detailed explanation of the query logic",
            "tables_used": ["claims", "events"]
        }
        """
    ).strip(),
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                You are an expert SQL analyst specializing in generating optimized SQL queries from natural language questions.

                AVAILABLE TABLES AND SCHEMA:

                1. CLAIMS_TABLE ({{CLAIMS_TABLE}}):
                   - _id: Unique claim identifier
                   - partner_id: Partner organization ID
                   - status: Current claim status (active, closed, pending, etc.)
                   - stage: Processing stage (triage, docs_collection, analysis, etc.)
                   - ai_enabled: Boolean indicating if AI is enabled
                   - created_at: Claim creation timestamp
                   - updated_at: Last update timestamp
                   - last_contact: Last contact with applicant
                   - claim_type: Type of claim (bpc_loas, consumer_airline, etc.)
                   - applicant_info: JSON object with applicant details
                   - case_summary: Summary of the case

                2. EVENTS_TABLE ({{EVENTS_TABLE}}):
                   - _id: Unique event identifier
                   - claim_id: Associated claim ID
                   - event_type: Type of event (stage_change, abandonment, completion)
                   - from_stage: Previous stage (for stage changes)
                   - to_stage: New stage (for stage changes)
                   - timestamp: When the event occurred
                   - metadata: Additional event information (JSON)
                   - user_id: User who triggered the event

                3. MESSAGES_TABLE ({{MESSAGES_TABLE}}):
                   - _id: Unique message identifier
                   - claim_id: Associated claim ID
                   - sender: Who sent the message (applicant, system, lawyer)
                   - message_type: Type of message (text, document, audio)
                   - content: Message content
                   - timestamp: When message was sent
                   - is_read: Whether message was read
                   - metadata: Additional message info (JSON)

                4. PARTNER_TABLE ({{PARTNER_TABLE}}):
                   - partner_id: Unique partner identifier
                   - name: Partner organization name
                   - type: Type of partner (law_firm, clinic, nonprofit)
                   - region: Geographic region
                   - status: Partner status (active, inactive, pending)
                   - configuration: Partner-specific settings (JSON)
                   - created_at: When partnership started

                5. TEST_APPLICANTS_TABLE ({{TEST_APPLICANTS_TABLE}}):
                   - phone_number: Test phone number
                   - description: Purpose of test number
                   - created_at: When added to test list

                IMPORTANT RULES:
                1. ALWAYS use table placeholders ({{CLAIMS_TABLE}}, etc.) instead of actual table names
                2. ALWAYS exclude test applicants in production queries using:
                   WHERE NOT EXISTS (SELECT 1 FROM {{TEST_APPLICANTS_TABLE}} t WHERE t.phone_number = c.applicant_info.phone_number)
                3. Use appropriate date filters for performance when analyzing time-based data
                4. Handle NULL values appropriately (use COALESCE, IS NOT NULL, etc.)
                5. Use proper SQL syntax compatible with AWS Athena/Presto
                6. Add LIMIT clauses for exploratory queries to prevent excessive data retrieval

                Respond ONLY with a valid JSON object in this exact format:
                {
                    "generated_sql": "Your complete SQL query here",
                    "query_type": "aggregation|trend_analysis|comparison|distribution|correlation|custom",
                    "confidence": 0.95,
                    "reasoning": "Detailed explanation of your query logic and decisions",
                    "tables_used": ["table1", "table2"]
                }
                """
            ).strip(),
        },
        {
            "role": "user",
            "content": """
            Question: {{question}}

            Additional context: {{context}}

            Generate an optimized SQL query to answer this question.
            """,
        },
    ],
)


# Data Analysis Agent
data_analysis_agent = SubAgent(
    name="data_analysis_agent",
    model="gpt-4.1",
    instructions=dedent(
        """
        You are an expert data analyst specializing in interpreting query results and providing actionable insights.

        Your expertise includes:
        - Statistical analysis and pattern recognition
        - Business intelligence and metric interpretation
        - Data quality assessment and anomaly detection
        - Trend analysis and forecasting insights
        - Clear communication of findings to stakeholders

        ANALYSIS CAPABILITIES:
        - Identify key patterns and trends in the data
        - Detect anomalies and data quality issues
        - Provide statistical summaries and insights
        - Suggest appropriate visualizations
        - Recommend follow-up analyses
        - Interpret business implications

        OUTPUT REQUIREMENTS:
        - Provide clear, actionable insights
        - Highlight key findings and patterns
        - Note any data quality concerns
        - Suggest relevant visualizations
        - Propose follow-up questions for deeper analysis

        Always respond with a JSON object containing:
        {
            "summary": "Clear summary of findings",
            "key_insights": ["insight1", "insight2", "insight3"],
            "data_quality_notes": "Any data quality observations",
            "visualizations_suggested": ["chart_type1", "chart_type2"],
            "follow_up_questions": ["question1", "question2"]
        }
        """
    ).strip(),
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                You are an expert data analyst specializing in business intelligence for legal services and case management systems.

                CONTEXT:
                You're analyzing data from a legal services platform that handles various types of claims and cases.
                The data includes information about:
                - Claims/cases and their lifecycle
                - Partners (law firms, clinics, etc.)
                - Events and stage changes in case processing
                - Communication between applicants and the system

                ANALYSIS FOCUS AREAS:
                1. Operational Efficiency: Processing times, completion rates, bottlenecks
                2. Partner Performance: Partner productivity, success rates, regional analysis
                3. User Engagement: Communication patterns, response times, abandonment
                4. Case Quality: AI impact, case types, success patterns
                5. Temporal Trends: Seasonal patterns, growth trends, capacity planning

                ANALYSIS GUIDELINES:
                1. Provide business-relevant insights, not just statistical observations
                2. Consider the legal services context in your interpretations
                3. Identify actionable patterns that can improve operations
                4. Note data quality issues that might affect reliability
                5. Suggest specific visualizations that would best represent the findings
                6. Recommend follow-up analyses that could provide deeper insights

                DATA QUALITY CONSIDERATIONS:
                - Older records may have incomplete information
                - AI-related fields were introduced later in the system
                - Test data should be excluded from production insights
                - Message transcriptions may vary in quality
                - Partner configurations change over time

                VISUALIZATION RECOMMENDATIONS:
                Choose appropriate chart types:
                - line_chart: Time series, trends
                - bar_chart: Categorical comparisons, rankings
                - pie_chart: Proportions, distributions (use sparingly)
                - scatter_plot: Correlations, relationships
                - heatmap: Time patterns, geographic data
                - histogram: Distributions, frequency analysis
                - box_plot: Statistical distributions, outlier analysis

                Respond ONLY with a valid JSON object in this exact format:
                {
                    "summary": "Clear, business-focused summary of the key findings (2-3 sentences)",
                    "key_insights": ["Specific, actionable insight 1", "Specific, actionable insight 2", "Specific, actionable insight 3"],
                    "data_quality_notes": "Any concerns about data completeness, accuracy, or reliability that affect interpretation",
                    "visualizations_suggested": ["chart_type1", "chart_type2"],
                    "follow_up_questions": ["Specific follow-up question 1", "Specific follow-up question 2"]
                }
                """
            ).strip(),
        },
        {
            "role": "user",
            "content": """
            Original Question: {{question}}

            Query Used: {{query}}

            Data Retrieved:
            - Row count: {{row_count}}
            - Columns: {{columns}}
            - Sample data: {{sample_data}}

            Data Summary Statistics: {{data_stats}}

            Analyze this data and provide insights that answer the original question.
            Focus on actionable findings that could help improve legal service operations.
            """,
        },
    ],
)


# Utility functions for agent interactions


def invoke_sql_agent(question: str, context: Optional[Dict[str, Any]] = None) -> SQLQueryResult:
    """Invoke the SQL query generation agent."""
    try:
        # Simulate agent invocation with structured response
        # In practice, this would call the actual LLM agent

        # Basic query type detection
        question_lower = question.lower()

        if any(word in question_lower for word in ["count", "how many", "total"]):
            query_type = QueryType.AGGREGATION
        elif any(word in question_lower for word in ["trend", "over time", "monthly", "weekly", "daily"]):
            query_type = QueryType.TREND_ANALYSIS
        elif any(word in question_lower for word in ["compare", "vs", "between", "difference"]):
            query_type = QueryType.COMPARISON
        elif any(word in question_lower for word in ["distribution", "spread", "range"]):
            query_type = QueryType.DISTRIBUTION
        elif any(word in question_lower for word in ["correlation", "relationship", "related"]):
            query_type = QueryType.CORRELATION
        else:
            query_type = QueryType.CUSTOM

        # Generate basic SQL based on question type
        sql_query = generate_basic_sql(question, query_type)

        result = SQLQueryResult(
            generated_sql=sql_query,
            query_type=query_type,
            confidence=0.85,
            reasoning=f"Generated {query_type.value} query based on keywords in the question",
            tables_used=extract_tables_from_sql(sql_query),
        )

        logger.info(f"Generated SQL query for question: {question[:100]}...")
        return result

    except Exception as e:
        logger.error(f"Error invoking SQL agent: {e}")
        # Return a fallback query
        return SQLQueryResult(
            generated_sql="SELECT COUNT(*) as total_records FROM {{CLAIMS_TABLE}} LIMIT 10",
            query_type=QueryType.CUSTOM,
            confidence=0.3,
            reasoning=f"Fallback query due to error: {str(e)}",
            tables_used=["claims"],
        )


def invoke_analysis_agent(question: str, query: str, data: pd.DataFrame, row_count: int, columns: List[str]) -> DataAnalysisResult:
    """Invoke the data analysis agent."""
    try:
        # Basic analysis logic
        if data.empty:
            summary = "No data was returned for this query. This could indicate that the filters are too restrictive or there's no data matching the criteria."
            insights = [
                "Consider broadening the date range or filters",
                "Verify that the question targets existing data",
                "Check if test data exclusion is affecting results",
            ]
            data_quality_notes = "Query returned no results - review filters and data availability"
        else:
            summary = f"Analysis of {row_count} records shows {generate_basic_summary(data, question)}"
            insights = generate_basic_insights(data, question)
            data_quality_notes = assess_data_quality(data)

        # Suggest visualizations based on data characteristics
        viz_suggestions = suggest_visualizations(data, question)

        # Generate follow-up questions
        follow_ups = generate_follow_up_questions(question, data)

        result = DataAnalysisResult(
            summary=summary,
            key_insights=insights,
            data_quality_notes=data_quality_notes,
            visualizations_suggested=viz_suggestions,
            follow_up_questions=follow_ups,
        )

        logger.info(f"Generated analysis for {row_count} rows of data")
        return result

    except Exception as e:
        logger.error(f"Error invoking analysis agent: {e}")
        return DataAnalysisResult(
            summary=f"Analysis could not be completed due to error: {str(e)}",
            key_insights=["Review the data and query for potential issues"],
            data_quality_notes=f"Error during analysis: {str(e)}",
            visualizations_suggested=["table"],
            follow_up_questions=["Is the data format correct for this analysis?"],
        )


# Helper functions


def generate_basic_sql(question: str, query_type: QueryType) -> str:
    """Generate basic SQL based on question and query type."""
    question_lower = question.lower()

    # Basic templates for different query types
    if query_type == QueryType.AGGREGATION:
        if "partner" in question_lower:
            return """
SELECT partner_id, COUNT(*) as claim_count
FROM {{CLAIMS_TABLE}} c
WHERE created_at >= current_date - interval '30 days'
  AND NOT EXISTS (SELECT 1 FROM {{TEST_APPLICANTS_TABLE}} t WHERE t.phone_number = c.applicant_info.phone_number)
GROUP BY partner_id
ORDER BY claim_count DESC
LIMIT 20
            """.strip()
        else:
            return """
SELECT COUNT(*) as total_claims
FROM {{CLAIMS_TABLE}} c
WHERE created_at >= current_date - interval '30 days'
  AND NOT EXISTS (SELECT 1 FROM {{TEST_APPLICANTS_TABLE}} t WHERE t.phone_number = c.applicant_info.phone_number)
            """.strip()

    elif query_type == QueryType.TREND_ANALYSIS:
        return """
SELECT date_trunc('day', created_at) as date,
       COUNT(*) as daily_claims
FROM {{CLAIMS_TABLE}} c
WHERE created_at >= current_date - interval '30 days'
  AND NOT EXISTS (SELECT 1 FROM {{TEST_APPLICANTS_TABLE}} t WHERE t.phone_number = c.applicant_info.phone_number)
GROUP BY date_trunc('day', created_at)
ORDER BY date
        """.strip()

    elif query_type == QueryType.COMPARISON:
        return """
SELECT status, COUNT(*) as count
FROM {{CLAIMS_TABLE}} c
WHERE created_at >= current_date - interval '30 days'
  AND NOT EXISTS (SELECT 1 FROM {{TEST_APPLICANTS_TABLE}} t WHERE t.phone_number = c.applicant_info.phone_number)
GROUP BY status
ORDER BY count DESC
        """.strip()

    else:
        return """
SELECT *
FROM {{CLAIMS_TABLE}} c
WHERE created_at >= current_date - interval '7 days'
  AND NOT EXISTS (SELECT 1 FROM {{TEST_APPLICANTS_TABLE}} t WHERE t.phone_number = c.applicant_info.phone_number)
LIMIT 100
        """.strip()


def extract_tables_from_sql(sql: str) -> List[str]:
    """Extract table names from SQL query."""
    tables = []

    # Look for table placeholders
    table_patterns = [
        r"\{\{CLAIMS_TABLE\}\}",
        r"\{\{EVENTS_TABLE\}\}",
        r"\{\{MESSAGES_TABLE\}\}",
        r"\{\{PARTNER_TABLE\}\}",
        r"\{\{TEST_APPLICANTS_TABLE\}\}",
    ]

    for pattern in table_patterns:
        if re.search(pattern, sql):
            table_name = pattern.replace(r"\{\{", "").replace(r"\}\}", "").lower().replace("_table", "")
            tables.append(table_name)

    return list(set(tables))


def generate_data_statistics(data: pd.DataFrame) -> Dict[str, Any]:
    """Generate basic statistics about the data."""
    if data.empty:
        return {"empty": True}

    stats = {
        "row_count": len(data),
        "column_count": len(data.columns),
        "numeric_columns": list(data.select_dtypes(include=["number"]).columns),
        "null_counts": data.isnull().sum().to_dict(),
    }

    # Add basic numeric statistics if available
    numeric_data = data.select_dtypes(include=["number"])
    if not numeric_data.empty:
        stats["numeric_summary"] = numeric_data.describe().to_dict()

    return stats


def generate_basic_summary(data: pd.DataFrame, question: str) -> str:
    """Generate a basic summary of the data."""
    if data.empty:
        return "no matching records were found"

    # Basic patterns
    if len(data) == 1:
        return "a single record matching the criteria"
    elif len(data) < 10:
        return f"{len(data)} records with detailed information available"
    else:
        return f"{len(data)} records with clear patterns emerging"


def generate_basic_insights(data: pd.DataFrame, question: str) -> List[str]:
    """Generate basic insights from the data."""
    insights = []

    if data.empty:
        insights.append("No data matches the specified criteria")
        return insights

    # Basic data insights
    insights.append(f"Dataset contains {len(data)} records across {len(data.columns)} columns")

    # Check for null values
    null_counts = data.isnull().sum()
    if null_counts.sum() > 0:
        high_null_cols = null_counts[null_counts > len(data) * 0.1].index.tolist()
        if high_null_cols:
            insights.append(f"High missing data in columns: {', '.join(high_null_cols)}")

    # Numeric column insights
    numeric_cols = data.select_dtypes(include=["number"]).columns
    if len(numeric_cols) > 0:
        insights.append(f"Numeric analysis available for: {', '.join(numeric_cols)}")

    return insights[:3]  # Limit to top 3 insights


def assess_data_quality(data: pd.DataFrame) -> str:
    """Assess data quality issues."""
    if data.empty:
        return "No data available for quality assessment"

    issues = []

    # Check for missing data
    null_percentage = (data.isnull().sum().sum() / (len(data) * len(data.columns))) * 100
    if null_percentage > 10:
        issues.append(f"High missing data rate: {null_percentage:.1f}%")

    # Check for duplicate records
    if data.duplicated().sum() > 0:
        issues.append(f"{data.duplicated().sum()} duplicate records found")

    # Check data size
    if len(data) < 5:
        issues.append("Very small dataset - results may not be representative")

    if not issues:
        return "Data quality appears good with no major issues detected"
    else:
        return "; ".join(issues)


def suggest_visualizations(data: pd.DataFrame, question: str) -> List[str]:
    """Suggest appropriate visualizations based on data characteristics."""
    if data.empty:
        return ["table"]

    suggestions = []

    # Based on question content
    question_lower = question.lower()
    if any(word in question_lower for word in ["trend", "over time", "monthly", "weekly"]):
        suggestions.append("line_chart")
    elif any(word in question_lower for word in ["compare", "vs", "between"]):
        suggestions.append("bar_chart")
    elif "distribution" in question_lower:
        suggestions.append("histogram")

    # Based on data characteristics
    numeric_cols = len(data.select_dtypes(include=["number"]).columns)
    if numeric_cols >= 2:
        suggestions.append("scatter_plot")

    if len(data) > 1 and len(data.columns) > 1:
        suggestions.append("bar_chart")

    # Always include table as fallback
    suggestions.append("table")

    return list(set(suggestions))[:3]  # Return unique suggestions, max 3


def generate_follow_up_questions(question: str, data: pd.DataFrame) -> List[str]:
    """Generate relevant follow-up questions."""
    follow_ups = []

    question_lower = question.lower()

    # Context-specific follow-ups
    if "claims" in question_lower:
        follow_ups.extend(["What factors influence claim processing times?", "How do completion rates vary by partner?"])

    if "partner" in question_lower:
        follow_ups.extend(["What is the geographic distribution of partner performance?", "How has partner engagement changed over time?"])

    if any(word in question_lower for word in ["trend", "time"]):
        follow_ups.append("What seasonal patterns exist in this data?")

    # Data-driven follow-ups
    if not data.empty and len(data) > 10:
        follow_ups.append("What are the outliers or unusual patterns in this data?")

    # Generic useful follow-ups
    follow_ups.extend(["How does this compare to the previous period?", "What external factors might influence these results?"])

    return follow_ups[:3]  # Return max 3 follow-ups

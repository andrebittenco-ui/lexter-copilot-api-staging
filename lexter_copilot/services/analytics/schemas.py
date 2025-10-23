"""Analytics Service Schemas - Data models for analytics operations."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

import pandas as pd
from pydantic import BaseModel, Field


class QueryType(Enum):
    """Types of analytical queries that can be performed."""

    AGGREGATION = "aggregation"  # COUNT, SUM, AVG, etc.
    TREND_ANALYSIS = "trend_analysis"  # Time series analysis
    COMPARISON = "comparison"  # Compare different periods/groups
    DISTRIBUTION = "distribution"  # Data distribution analysis
    CORRELATION = "correlation"  # Relationship analysis
    CUSTOM = "custom"  # Custom queries


class AnalyticsQuery(BaseModel):
    """Schema for analytics query requests."""

    question: str = Field(..., description="Natural language question to analyze")
    query_type: Optional[QueryType] = Field(default=None, description="Type of analysis to perform")
    database: Optional[str] = Field(default=None, description="Override database for query")
    additional_context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context for the query")

    class Config:
        arbitrary_types_allowed = True


class SQLQueryResult(BaseModel):
    """Schema for SQL query generation results."""

    generated_sql: str = Field(..., description="Generated SQL query")
    query_type: QueryType = Field(..., description="Detected query type")
    confidence: float = Field(..., description="Confidence score for the query (0-1)")
    reasoning: str = Field(..., description="Explanation of the query logic")
    tables_used: List[str] = Field(default=[], description="Tables referenced in the query")

    class Config:
        arbitrary_types_allowed = True


class DataAnalysisResult(BaseModel):
    """Schema for data analysis results."""

    summary: str = Field(..., description="Natural language summary of findings")
    key_insights: List[str] = Field(default=[], description="Key insights from the analysis")
    data_quality_notes: Optional[str] = Field(default=None, description="Notes about data quality issues")
    visualizations_suggested: List[str] = Field(default=[], description="Suggested visualization types")
    follow_up_questions: List[str] = Field(default=[], description="Suggested follow-up questions")

    class Config:
        arbitrary_types_allowed = True


class AnalyticsResult(BaseModel):
    """Schema for complete analytics operation results."""

    # Input information
    original_question: str = Field(..., description="Original question asked")
    query_type: QueryType = Field(..., description="Type of analysis performed")

    # SQL Generation
    sql_query: SQLQueryResult = Field(..., description="Generated SQL query details")

    # Data Execution
    execution_time: float = Field(..., description="Query execution time in seconds")
    row_count: int = Field(..., description="Number of rows returned")
    columns: List[str] = Field(..., description="Column names in the result")

    # Analysis Results
    analysis: DataAnalysisResult = Field(..., description="Analysis results and insights")

    # Status and metadata
    success: bool = Field(..., description="Whether the operation completed successfully")
    error_message: Optional[str] = Field(default=None, description="Error message if operation failed")
    timestamp: datetime = Field(default_factory=datetime.now, description="When the analysis was performed")
    database_used: str = Field(..., description="Database that was queried")

    # Raw data (optional, for debugging or further analysis)
    raw_data_preview: Optional[Dict[str, Any]] = Field(default=None, description="Preview of raw data returned")

    class Config:
        arbitrary_types_allowed = True
        json_encoders = {datetime: lambda v: v.isoformat(), pd.DataFrame: lambda v: v.to_dict("records") if not v.empty else []}


class AnalyticsConfig(BaseModel):
    """Configuration for analytics operations."""

    max_rows_preview: int = Field(default=10, description="Maximum rows to include in preview")
    include_raw_data: bool = Field(default=False, description="Whether to include raw data in results")
    enable_query_validation: bool = Field(default=True, description="Whether to validate generated queries")
    default_query_timeout: int = Field(default=300, description="Default query timeout in seconds")

    class Config:
        arbitrary_types_allowed = True


class KnowledgeBaseContext(BaseModel):
    """Context information for knowledge base queries."""

    available_tables: List[str] = Field(default=[], description="Available tables in the database")
    table_descriptions: Dict[str, str] = Field(default={}, description="Descriptions of available tables")
    common_patterns: List[str] = Field(default=[], description="Common query patterns")
    business_context: Optional[str] = Field(default=None, description="Business context for the analysis")

    class Config:
        arbitrary_types_allowed = True

"""Data Lake Service Schemas - Generic data models for data lake operations."""

from typing import List, Optional

from pydantic import BaseModel, Field


class DataLakeQueryResult(BaseModel):
    """Schema for data lake query results."""

    query_path: str = Field(..., description="Path of the executed query")
    database: str = Field(..., description="Database used for the query")
    execution_time: float = Field(..., description="Query execution time in seconds")
    row_count: int = Field(..., description="Number of rows returned")
    columns: List[str] = Field(..., description="Column names in the result")
    success: bool = Field(..., description="Whether the query executed successfully")
    error_message: Optional[str] = Field(default=None, description="Error message if query failed")

    class Config:
        arbitrary_types_allowed = True


class DataLakeConnection(BaseModel):
    """Schema for data lake connection configuration."""

    database: str = Field(..., description="Database name")
    region: Optional[str] = Field(default=None, description="AWS region")
    work_group: Optional[str] = Field(default=None, description="Athena work group")
    s3_staging_dir: Optional[str] = Field(default=None, description="S3 staging directory")

    class Config:
        arbitrary_types_allowed = True

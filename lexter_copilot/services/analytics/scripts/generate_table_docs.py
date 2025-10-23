#!/usr/bin/env python3
"""
Table Documentation Generator

This script connects to the data lake, queries all tables in the database,
retrieves detailed schema information, and generates comprehensive markdown
documentation for each table in the docs folder.

Usage:
    python lexter_copilot/services/analytics/scripts/generate_table_docs.py
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from lexter_copilot.core.app_logger import logger
from lexter_copilot.services.data_lake import get_data_lake_client


class TableDocumentationGenerator:
    """Generates comprehensive table documentation from data lake schemas."""

    def __init__(self, database: Optional[str] = None):
        """Initialize the documentation generator.

        Args:
            database: Optional database name override
        """
        # Force production database for comprehensive table documentation
        self.client = get_data_lake_client(database=database or "gold_data_eng_production")
        self.database = self.client.database
        self.docs_path = Path(__file__).parent.parent / "docs"
        self.tables_docs_path = self.docs_path / "tables"

        # Key schemas to document based on data lake configuration
        self.schemas_to_document = [
            "gold_data_eng_production",
            "silver_mongo_legal_core_production",
            "ftran_google_sheets",
            "silver_lexter_copilot_assistant_production",
        ]

        # Ensure directories exist
        self.docs_path.mkdir(exist_ok=True)
        self.tables_docs_path.mkdir(exist_ok=True)

        logger.info(f"Initialized TableDocumentationGenerator for database: {self.database}")
        logger.info(f"Will document schemas: {', '.join(self.schemas_to_document)}")

    def get_all_tables(self) -> pd.DataFrame:
        """Get list of all tables across key schemas.

        Returns:
            DataFrame with table information
        """
        # Build query to get tables from all schemas we want to document
        schema_conditions = " OR ".join([f"table_schema = '{schema}'" for schema in self.schemas_to_document])

        query = f"""
        SELECT
            table_schema,
            table_name,
            table_type,
            COALESCE(table_comment, 'No description available') as table_comment
        FROM information_schema.tables
        WHERE ({schema_conditions})
        ORDER BY table_schema, table_name
        """

        logger.info(f"Querying tables across schemas: {', '.join(self.schemas_to_document)}")
        return self.client.execute_query_from_string(query)

    def get_table_columns(self, table_schema: str, table_name: str) -> pd.DataFrame:
        """Get detailed column information for a specific table.

        Args:
            table_schema: Schema name
            table_name: Table name

        Returns:
            DataFrame with column information
        """
        query = f"""
        SELECT
            column_name,
            data_type,
            is_nullable,
            column_default,
            ordinal_position,
            COALESCE(column_comment, 'No description available') as column_comment
        FROM information_schema.columns
        WHERE table_schema = '{table_schema}'
            AND table_name = '{table_name}'
        ORDER BY ordinal_position
        """

        return self.client.execute_query_from_string(query)

    def get_table_sample_data(self, full_table_name: str, limit: int = 5) -> pd.DataFrame:
        """Get sample data from a table.

        Args:
            full_table_name: Full table name (schema.table)
            limit: Number of sample rows to retrieve

        Returns:
            DataFrame with sample data
        """
        try:
            query = f"SELECT * FROM {full_table_name} LIMIT {limit}"
            return self.client.execute_query_from_string(query)
        except Exception as e:
            logger.warning(f"Could not retrieve sample data for {full_table_name}: {e}")
            return pd.DataFrame()

    def get_table_stats(self, full_table_name: str) -> Dict[str, Any]:
        """Get basic statistics for a table.

        Args:
            full_table_name: Full table name (schema.table)

        Returns:
            Dictionary with table statistics
        """
        try:
            # Get row count
            count_query = f"SELECT COUNT(*) as row_count FROM {full_table_name}"
            count_result = self.client.execute_query_from_string(count_query)
            row_count = count_result["row_count"].iloc[0] if not count_result.empty else 0

            # Get basic info about data freshness (if created_at or updated_at columns exist)
            freshness_info = {}
            try:
                freshness_query = f"""
                SELECT
                    MIN(created_at) as earliest_record,
                    MAX(created_at) as latest_record,
                    MAX(updated_at) as last_updated
                FROM {full_table_name}
                WHERE created_at IS NOT NULL
                """
                freshness_result = self.client.execute_query_from_string(freshness_query)
                if not freshness_result.empty:
                    freshness_info = freshness_result.iloc[0].to_dict()
            except Exception as e:
                logger.warning(f"Could not retrieve freshness info for {full_table_name}: {e}")
                # Table might not have these columns
                pass

            return {"row_count": row_count, **freshness_info}
        except Exception as e:
            logger.warning(f"Could not retrieve statistics for {full_table_name}: {e}")
            return {"row_count": "Unknown"}

    def format_table_documentation(self, table_info: Dict, columns_df: pd.DataFrame, sample_df: pd.DataFrame, stats: Dict) -> str:
        """Format table information into markdown documentation.

        Args:
            table_info: Basic table information
            columns_df: DataFrame with column information
            sample_df: DataFrame with sample data
            stats: Dictionary with table statistics

        Returns:
            Formatted markdown string
        """
        schema = table_info["table_schema"]
        table = table_info["table_name"]
        full_name = f"{schema}.{table}"

        md_content = f"""# {table.replace('_', ' ').title()} Table

**Full Table Name**: `{full_name}`
**Table Type**: {table_info['table_type']}
**Description**: {table_info['table_comment']}

## Overview

{table_info['table_comment']}

## Table Statistics

"""

        # Add statistics
        if stats.get("row_count"):
            md_content += f"- **Total Rows**: {stats['row_count']:,}\n"

        if stats.get("earliest_record"):
            md_content += f"- **Earliest Record**: {stats['earliest_record']}\n"

        if stats.get("latest_record"):
            md_content += f"- **Latest Record**: {stats['latest_record']}\n"

        if stats.get("last_updated"):
            md_content += f"- **Last Updated**: {stats['last_updated']}\n"

        md_content += "\n## Column Schema\n\n"

        # Add column table
        md_content += "| Column | Type | Nullable | Default | Description |\n"
        md_content += "|--------|------|----------|---------|-------------|\n"

        for _, col in columns_df.iterrows():
            nullable = "✓" if col["is_nullable"] == "YES" else "✗"
            default = col["column_default"] if col["column_default"] is not None and str(col["column_default"]) != "nan" else "-"
            description = col["column_comment"] if str(col["column_comment"]) != "No description available" else "-"

            md_content += f"| `{col['column_name']}` | {col['data_type']} | {nullable} | {default} | {description} |\n"

        # Add sample data if available
        if len(sample_df) > 0:
            md_content += "\n## Sample Data\n\n"
            md_content += "```sql\n"
            md_content += f"SELECT * FROM {full_name} LIMIT 5;\n"
            md_content += "```\n\n"

            # Convert sample data to markdown table
            md_content += "| " + " | ".join(sample_df.columns) + " |\n"
            md_content += "|" + " --- |" * len(sample_df.columns) + "\n"

            for _, row in sample_df.iterrows():
                formatted_values = []
                for val in row:
                    if pd.isna(val):
                        formatted_values.append("NULL")
                    elif isinstance(val, str) and len(str(val)) > 50:
                        formatted_values.append(f"{str(val)[:47]}...")
                    else:
                        formatted_values.append(str(val))
                md_content += "| " + " | ".join(formatted_values) + " |\n"

        # Add common query examples
        md_content += "\n## Common Query Patterns\n\n"
        md_content += "### Basic Count\n"
        md_content += "```sql\n"
        md_content += f"SELECT COUNT(*) as total_records\nFROM {full_name};\n"
        md_content += "```\n\n"

        # Add time-based queries if we have date columns
        date_columns = columns_df[columns_df["data_type"].str.contains("timestamp|date", case=False, na=False)]
        if len(date_columns) > 0:
            date_col = date_columns.iloc[0]["column_name"]
            md_content += "### Recent Data\n"
            md_content += "```sql\n"
            md_content += f"SELECT *\nFROM {full_name}\nWHERE {date_col} >= current_date - interval '7 days'\nORDER BY {date_col} DESC;\n"
            md_content += "```\n\n"

        # Add footer
        md_content += "\n---\n\n"
        md_content += f"*Documentation generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UTC*\n"
        md_content += f"*Source: {full_name}*\n"

        return md_content

    def generate_table_docs(self) -> None:
        """Generate documentation for all tables in the database."""
        logger.info("Starting table documentation generation...")

        # Get all tables
        tables_df = self.get_all_tables()
        logger.info(f"Found {len(tables_df)} tables to document")

        if tables_df.empty:
            logger.warning("No tables found in the database")
            return

        generated_files = []

        for _, table_row in tables_df.iterrows():
            table_schema = str(table_row["table_schema"])
            table_name = str(table_row["table_name"])
            full_table_name = f"{table_schema}.{table_name}"

            logger.info(f"Documenting table: {full_table_name}")

            try:
                # Get table details
                table_info = table_row.to_dict()
                columns_df = self.get_table_columns(table_schema, table_name)
                sample_df = self.get_table_sample_data(full_table_name)
                stats = self.get_table_stats(full_table_name)

                # Generate documentation
                documentation = self.format_table_documentation(table_info, columns_df, sample_df, stats)

                # Save to file
                filename = f"{table_name}.md"
                file_path = self.tables_docs_path / filename

                with open(file_path, "w") as f:
                    f.write(documentation)

                generated_files.append(file_path)
                logger.info(f"Generated documentation: {file_path}")

            except Exception as e:
                logger.error(f"Failed to document table {full_table_name}: {e}")
                continue

        # Generate index file
        self.generate_index_file(tables_df, generated_files)

        logger.info(f"Documentation generation complete. Generated {len(generated_files)} files.")

    def generate_index_file(self, tables_df: pd.DataFrame, generated_files: List[Path]) -> None:
        """Generate an index file listing all documented tables.

        Args:
            tables_df: DataFrame with all table information
            generated_files: List of generated documentation files
        """
        index_content = f"""# Database Tables Documentation

**Database**: `{self.database}`
**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UTC
**Total Tables**: {len(tables_df)}

## Table Index

| Table Name | Type | Description | Documentation |
|------------|------|-------------|---------------|
"""

        for _, table_row in tables_df.iterrows():
            table_name = table_row["table_name"]
            table_type = table_row["table_type"]
            description = table_row["table_comment"]

            # Check if documentation was generated
            doc_file = self.tables_docs_path / f"{table_name}.md"
            if doc_file in generated_files:
                doc_link = f"[📖 View Details](tables/{table_name}.md)"
            else:
                doc_link = "❌ Generation failed"

            index_content += f"| `{table_name}` | {table_type} | {description} | {doc_link} |\n"

        index_content += f"""

## Usage

Each table documentation includes:
- **Schema Details**: Column names, types, constraints
- **Sample Data**: Example records from the table
- **Statistics**: Row counts and data freshness info
- **Query Examples**: Common SQL patterns for the table

## Navigation

Click on the "📖 View Details" links above to view individual table documentation.

---

*This documentation is automatically generated from the data lake schema.*
*Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} UTC*
"""

        index_path = self.docs_path / "tables_index.md"
        with open(index_path, "w") as f:
            f.write(index_content)

        logger.info(f"Generated table index: {index_path}")


if __name__ == "__main__":
    """Main function to run the table documentation generator."""
    print("🚀 Starting Table Documentation Generator...")

    # Initialize generator
    generator = TableDocumentationGenerator()

    # Generate documentation
    generator.generate_table_docs()

    print("✅ Table documentation generation completed successfully!")
    print(f"📂 Documentation saved to: {generator.docs_path}")
    print(f"📋 Table details saved to: {generator.tables_docs_path}")

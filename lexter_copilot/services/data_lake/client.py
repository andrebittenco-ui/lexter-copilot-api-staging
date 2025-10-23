"""Data Lake Client - Generic client for data lake operations."""

import os
import time
from pathlib import Path
from typing import Any, Dict, Optional

import awswrangler as wr
import pandas as pd

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.services.data_lake.schemas import DataLakeConnection, DataLakeQueryResult


class DataLakeClient:
    """Generic client for data lake operations."""

    def __init__(self, database: Optional[str] = None):
        """Initialize the DataLakeClient.

        Args:
            database: Optional database name. If not provided, uses config or defaults.
        """
        assert cfg.data_lake is not None
        self.cfg = cfg.data_lake
        self.database = database or self.cfg.DATABASE
        logger.info(f"Initialized DataLakeClient with database: {self.database}")

    def execute_query(
        self,
        query_path: Path,
        params: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None,
        should_print_query: bool = False,
    ) -> pd.DataFrame:
        """Execute a SQL query from file against the data lake.

        Args:
            query_path: Path to the SQL query file
            params: Optional parameters for query replacement
            database: Optional database override
            stage: Optional stage override for environment-specific queries

        Returns:
            DataFrame with query results
        """
        db_name = database or self.database

        logger.info(f"Executing query from {query_path} against database {db_name}")
        start_time = time.time()

        try:
            # Read query file
            with open(query_path, "r") as f:
                query = f.read()

            # Replace parameters if provided
            if params:
                for key, value in params.items():
                    query = query.replace(f"{{{{{key}}}}}", str(value))

            # Replace config placeholders
            query = self._replace_config_placeholders(query)

            if should_print_query:
                print(query)

            # Execute query
            logger.debug(f"Executing SQL query: {query[:200]}...")
            df = wr.athena.read_sql_query(sql=query, database=db_name, ctas_approach=False)

            execution_time = time.time() - start_time
            logger.info(f"Query completed in {execution_time:.2f}s, returned {len(df)} rows")

            return df

        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Error executing query {query_path}: {e}")
            logger.error(f"Query failed after {execution_time:.2f}s")
            return pd.DataFrame()

    def execute_query_with_metrics(
        self,
        query_path: Path,
        params: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None,
    ) -> DataLakeQueryResult:
        """Execute query and return detailed metrics.

        Args:
            query_path: Path to the SQL query file
            params: Optional parameters for query replacement
            database: Optional database override
            stage: Optional stage override

        Returns:
            DataLakeQueryResult with query results and metrics
        """
        db_name = database or self.database
        start_time = time.time()

        try:
            df = self.execute_query(query_path, params, database)
            execution_time = time.time() - start_time

            return DataLakeQueryResult(
                query_path=str(query_path),
                database=db_name,
                execution_time=execution_time,
                row_count=len(df),
                columns=[str(col) for col in df.columns.tolist()],
                success=True,
                error_message=None,
            )

        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Query execution failed: {e}")

            return DataLakeQueryResult(
                query_path=str(query_path),
                database=db_name,
                execution_time=execution_time,
                row_count=0,
                columns=[],
                success=False,
                error_message=str(e),
            )

    def execute_query_from_string(
        self,
        query: str,
        database: Optional[str] = None,
        params: Optional[Dict[str, Any]] = None,
        should_print_query: bool = False,
    ) -> pd.DataFrame:
        """Execute a SQL query from string against the data lake.

        Args:
            query: SQL query string
            database: Optional database override
            params: Optional parameters for query replacement

        Returns:
            DataFrame with query results
        """
        db_name = database or self.database

        logger.info(f"Executing query string against database {db_name}")
        start_time = time.time()

        try:
            # Replace parameters if provided
            if params:
                for key, value in params.items():
                    query = query.replace(f"{{{{{key}}}}}", str(value))

            # Replace config placeholders
            query = self._replace_config_placeholders(query)

            if should_print_query:
                print(query)

            # Execute query
            logger.debug(f"Executing SQL query: {query[:200]}...")
            df = wr.athena.read_sql_query(sql=query, database=db_name, ctas_approach=False)

            execution_time = time.time() - start_time
            logger.info(f"Query completed in {execution_time:.2f}s, returned {len(df)} rows")

            return df

        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Error executing query: {e}")
            logger.error(f"Query failed after {execution_time:.2f}s")
            return pd.DataFrame()

    def _replace_config_placeholders(self, query: str) -> str:
        """Replace configuration placeholders in query.

        Args:
            query: SQL query string with placeholders

        Returns:
            Query string with placeholders replaced
        """
        if not self.cfg:
            logger.warning("Data lake configuration not found, skipping placeholder replacement")
            return query

        replacements = {
            "{{CLAIMS_TABLE}}": self.cfg.CLAIMS_TABLE,
            "{{EVENTS_TABLE}}": self.cfg.EVENTS_TABLE,
            "{{TASKS_TABLE}}": self.cfg.TASKS_TABLE,
            "{{NOTES_TABLE}}": self.cfg.NOTES_TABLE,
            "{{MESSAGES_TABLE}}": self.cfg.MESSAGES_TABLE,
            "{{PARTNER_TABLE}}": self.cfg.PARTNER_TABLE,
            "{{TEST_APPLICANTS_TABLE}}": self.cfg.TEST_APPLICANTS_TABLE,
        }

        for placeholder, value in replacements.items():
            if placeholder in query:
                query = query.replace(placeholder, value)
                logger.debug(f"Replaced {placeholder} with {value}")

        return query

    def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """Get information about a data lake table.

        Args:
            table_name: Name of the table

        Returns:
            Dictionary with table information
        """
        try:
            # Query table schema
            query = f"DESCRIBE {table_name}"
            df = wr.athena.read_sql_query(sql=query, database=self.database, ctas_approach=False)

            return {
                "table_name": table_name,
                "database": self.database,
                "columns": df.to_dict("records"),
                "column_count": len(df),
            }

        except Exception as e:
            logger.error(f"Error getting table info for {table_name}: {e}")
            return {
                "table_name": table_name,
                "database": self.database,
                "error": str(e),
            }

    def test_connection(self) -> bool:
        """Test the data lake connection.

        Returns:
            True if connection is successful, False otherwise
        """
        try:
            # Simple test query
            query = "SELECT 1 as test_column"
            df = wr.athena.read_sql_query(sql=query, database=self.database, ctas_approach=False)

            success = len(df) > 0 and df.iloc[0]["test_column"] == 1
            logger.info(f"Data lake connection test: {'SUCCESS' if success else 'FAILED'}")
            return success

        except Exception as e:
            logger.error(f"Data lake connection test failed: {e}")
            return False

    def get_connection_info(self) -> DataLakeConnection:
        """Get current connection information.

        Returns:
            DataLakeConnection with current settings
        """
        return DataLakeConnection(
            database=self.database,
            region=os.getenv("AWS_DEFAULT_REGION"),
            work_group=os.getenv("ATHENA_WORK_GROUP"),
            s3_staging_dir=os.getenv("ATHENA_S3_STAGING_DIR"),
        )


if __name__ == "__main__":
    # Helper functions for testing/debugging
    def test_basic_query():
        client = DataLakeClient()
        if client.test_connection():
            print("Connection successful")
            print(client.get_connection_info())
        else:
            print("Connection failed")

    def test_select_query():
        client = DataLakeClient()
        # Example query using CLAIMS_TABLE from config
        assert client.cfg is not None

        table_info = client.get_table_info(client.cfg.CLAIMS_TABLE)
        print(table_info)

        query = f"SELECT * FROM {client.cfg.CLAIMS_TABLE} LIMIT 10"
        try:
            df = wr.athena.read_sql_query(sql=query, database=client.database, ctas_approach=False)
            print("\nExample query results:")
            print(df)
        except Exception as e:
            print(f"Query failed: {e}")

    # Run tests
    test_basic_query()
    test_select_query()

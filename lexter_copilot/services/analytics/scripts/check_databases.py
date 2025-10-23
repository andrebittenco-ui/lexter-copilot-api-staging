#!/usr/bin/env python3
"""
Database and Table Checker

This script checks what databases and tables are available in the data lake.

Usage:
    python lexter_copilot/services/analytics/scripts/check_databases.py
"""

from lexter_copilot.services.data_lake import get_data_lake_client


def check_databases():
    """Check available databases and their tables."""
    print("🔍 Checking available databases and tables...")

    # Try both staging and production databases
    databases_to_check = ["gold_data_eng_production", "gold_data_eng_staging", "information_schema"]

    for db_name in databases_to_check:
        print(f"\n📊 Checking database: {db_name}")

        try:
            client = get_data_lake_client(database=db_name)

            # Try to list tables
            query = f"""
            SELECT
                table_schema,
                table_name,
                table_type,
                COALESCE(table_comment, 'No description') as table_comment
            FROM information_schema.tables
            WHERE table_schema = '{db_name}'
            ORDER BY table_name
            LIMIT 20
            """

            tables_df = client.execute_query_from_string(query)

            if not tables_df.empty:
                print(f"✅ Found {len(tables_df)} tables:")
                for _, row in tables_df.iterrows():
                    print(f"   - {row['table_schema']}.{row['table_name']} ({row['table_type']})")
            else:
                print("❌ No tables found")

        except Exception as e:
            print(f"❌ Error accessing {db_name}: {e}")

    # Try to list all available schemas
    print("\n🗂️ Listing all available schemas...")
    try:
        client = get_data_lake_client()

        schemas_query = """
        SELECT DISTINCT table_schema
        FROM information_schema.tables
        ORDER BY table_schema
        """

        schemas_df = client.execute_query_from_string(schemas_query)

        if not schemas_df.empty:
            print(f"✅ Found {len(schemas_df)} schemas:")
            for _, row in schemas_df.iterrows():
                schema = row["table_schema"]
                print(f"   - {schema}")

                # Get table count for each schema
                try:
                    count_query = f"""
                    SELECT COUNT(*) as table_count
                    FROM information_schema.tables
                    WHERE table_schema = '{schema}'
                    """
                    count_df = client.execute_query_from_string(count_query)
                    table_count = count_df["table_count"].iloc[0] if not count_df.empty else 0
                    print(f"     ({table_count} tables)")
                except Exception as e:
                    print(f"     (unknown table count): {e}")
        else:
            print("❌ No schemas found")

    except Exception as e:
        print(f"❌ Error listing schemas: {e}")


if __name__ == "__main__":
    check_databases()

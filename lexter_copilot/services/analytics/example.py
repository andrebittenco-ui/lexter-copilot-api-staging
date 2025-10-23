#!/usr/bin/env python3
"""
Example usage of the Analytics Service

This script demonstrates how to use the Analytics Service to ask natural language
questions about your data and get AI-powered insights.
"""

from lexter_copilot.services.analytics import AnalyticsConfig, AnalyticsQuery, AnalyticsService, QueryType, analyze_question, get_sample_insights


def demo_simple_analysis():
    """Demonstrate simple question analysis."""
    print("\n1. Simple Question Analysis")
    print("-" * 30)

    try:
        # This is the simplest way to use the service
        question = "How many claims were created last month?"
        result = analyze_question(question)

        print(f"✅ Success: {result.success}")
        print(f"📊 Query Type: {result.query_type.value}")
        print(f"⏱️ Execution Time: {result.execution_time:.2f}s")
        print(f"📋 Summary: {result.analysis.summary}")

        print("\n💡 Key Insights:")
        for i, insight in enumerate(result.analysis.key_insights, 1):
            print(f"   {i}. {insight}")

        if result.analysis.data_quality_notes:
            print(f"\n⚠️ Data Quality: {result.analysis.data_quality_notes}")

        print(f"\n📈 Suggested Visualizations: {', '.join(result.analysis.visualizations_suggested)}")

    except Exception as e:
        print(f"❌ Error: {e}")


def demo_advanced_configuration():
    """Demonstrate advanced configuration."""
    print("\n\n2. Advanced Configuration")
    print("-" * 30)

    try:
        # Create service with custom configuration
        config = AnalyticsConfig(max_rows_preview=20, include_raw_data=True, enable_query_validation=True)

        service = AnalyticsService(config=config)

        # Create a more complex query
        query = AnalyticsQuery(
            question="What's the trend in claim completion rates over the last 6 months?",
            query_type=QueryType.TREND_ANALYSIS,
            additional_context={"focus": "completion_trends", "time_granularity": "monthly"},
        )

        result = service.analyze(query)

        print(f"✅ Success: {result.success}")
        print(f"📊 Query Type: {result.query_type.value}")
        print(f"🔍 SQL Confidence: {result.sql_query.confidence:.2f}")
        print(f"📋 Summary: {result.analysis.summary}")

        print(f"\n🧠 SQL Reasoning: {result.sql_query.reasoning}")

        print("\n🔄 Follow-up Questions:")
        for i, question in enumerate(result.analysis.follow_up_questions, 1):
            print(f"   {i}. {question}")

    except Exception as e:
        print(f"❌ Error: {e}")


def demo_query_validation():
    """Demonstrate query validation."""
    print("\n\n3. Query Validation")
    print("-" * 30)

    try:
        service = AnalyticsService()

        # Validate a custom SQL query
        test_sql = """
        SELECT partner_id, COUNT(*) as claim_count
        FROM {{CLAIMS_TABLE}} c
        WHERE created_at >= current_date - interval '30 days'
          AND NOT EXISTS (SELECT 1 FROM {{TEST_APPLICANTS_TABLE}} t WHERE t.phone_number = c.applicant_info.phone_number)
        GROUP BY partner_id
        ORDER BY claim_count DESC
        LIMIT 20
        """

        validation = service.validate_query(test_sql)

        print(f"✅ Query Valid: {validation['valid']}")
        print(f"📝 Recommendation: {validation['recommendation']}")

        if validation["issues"]:
            print(f"❌ Issues: {', '.join(validation['issues'])}")

        if validation["warnings"]:
            print(f"⚠️ Warnings: {', '.join(validation['warnings'])}")

    except Exception as e:
        print(f"❌ Error: {e}")


def demo_sample_insights():
    """Demonstrate sample questions and insights."""
    print("\n\n4. Sample Questions and Insights")
    print("-" * 30)

    try:
        samples = get_sample_insights()

        print("📝 Sample Questions:")
        for i, question in enumerate(samples["sample_questions"][:3], 1):
            print(f"   {i}. {question}")

        print(f"\n🎯 Expected Insights: {', '.join(samples['expected_insights'][:3])}")
        print(f"📊 Visualization Types: {', '.join(samples['visualization_types'][:3])}")

    except Exception as e:
        print(f"❌ Error: {e}")


def demo_knowledge_base():
    """Demonstrate knowledge base context."""
    print("\n\n5. Knowledge Base Context")
    print("-" * 30)

    try:
        service = AnalyticsService()
        context = service.get_knowledge_base_context()

        print(f"📋 Available Tables: {', '.join(context.available_tables)}")
        print(f"🎯 Business Context: {context.business_context}")

        print("\n📊 Common Patterns:")
        for i, pattern in enumerate(context.common_patterns[:3], 1):
            print(f"   {i}. {pattern}")

    except Exception as e:
        print(f"❌ Error: {e}")


def main():
    """Demonstrate Analytics Service usage."""
    print("🚀 Analytics Service Example")
    print("=" * 50)

    demo_simple_analysis()
    demo_advanced_configuration()
    demo_query_validation()
    demo_sample_insights()
    demo_knowledge_base()

    print("\n\n🎉 Analytics Service Examples Complete!")
    print("Check the docs/ folder for more detailed documentation.")


if __name__ == "__main__":
    main()

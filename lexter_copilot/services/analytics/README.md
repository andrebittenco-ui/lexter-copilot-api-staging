# Analytics Service

A comprehensive analytics service that combines natural language processing with AI-powered SQL generation and data analysis. This service integrates with the Data Lake Service to provide intelligent insights from legal case management data.

## 🚀 Quick Start

```python
from lexter_copilot.services.analytics import analyze_question

# Ask a question in natural language
result = analyze_question("How many claims were created last month?")

# Get the summary
print(result.analysis.summary)

# View key insights
for insight in result.analysis.key_insights:
    print(f"• {insight}")

# Check for data quality issues
if result.analysis.data_quality_notes:
    print(f"⚠️ Data Quality: {result.analysis.data_quality_notes}")
```

## 🏗️ Architecture

```mermaid
graph LR
    A[Natural Language Question] --> B[SQL Query Agent]
    B --> C[Data Lake Service]
    C --> D[AWS Athena]
    D --> E[Query Results]
    E --> F[Data Analysis Agent]
    F --> G[Insights & Recommendations]
```

### Components

1. **SQL Query Agent**: Converts natural language to optimized SQL
2. **Data Lake Service**: Executes queries against AWS Athena
3. **Data Analysis Agent**: Analyzes results and generates insights
4. **Analytics Service**: Orchestrates the entire workflow

## 📊 Supported Query Types

| Type | Description | Example |
|------|-------------|---------|
| **Aggregation** | Count, sum, average operations | "How many claims were created by each partner?" |
| **Trend Analysis** | Time-based patterns | "Show weekly claim trends over the last quarter" |
| **Comparison** | Period or group comparisons | "Compare Q1 vs Q2 completion rates" |
| **Distribution** | Statistical distributions | "What's the distribution of processing times?" |
| **Correlation** | Relationship analysis | "Is there correlation between partner size and success rate?" |

## 🛠️ Installation & Setup

### Prerequisites

- Access to the data lake service
- AWS Athena credentials configured
- Required Python packages (see requirements)

### Configuration

```python
from lexter_copilot.services.analytics import AnalyticsService, AnalyticsConfig

# Custom configuration
config = AnalyticsConfig(
    max_rows_preview=50,
    include_raw_data=True,
    enable_query_validation=True,
    default_query_timeout=600
)

service = AnalyticsService(
    database="gold_data_eng_production",
    config=config
)
```

## 📖 Usage Examples

### Basic Analysis

```python
from lexter_copilot.services.analytics import analyze_question

# Simple question
result = analyze_question("How many active claims do we have?")
print(f"Found {result.row_count} rows")
print(result.analysis.summary)
```

### Advanced Analysis

```python
from lexter_copilot.services.analytics import AnalyticsService, AnalyticsQuery

service = AnalyticsService()

# Complex query with context
query = AnalyticsQuery(
    question="What's the trend in claim completion rates over the last 6 months?",
    query_type=QueryType.TREND_ANALYSIS,
    additional_context={
        "focus": "completion_trends",
        "exclude_test_data": True
    }
)

result = service.analyze(query)

# Access detailed results
print(f"Query Type: {result.query_type}")
print(f"Execution Time: {result.execution_time:.2f}s")
print(f"Generated SQL: {result.sql_query.generated_sql}")

for insight in result.analysis.key_insights:
    print(f"💡 {insight}")
```

### Batch Analysis

```python
questions = [
    "How many claims were created this week?",
    "What's the average processing time for BPC claims?",
    "Which partners have the highest completion rates?",
    "Show abandoned claims by day for the last month"
]

results = []
for question in questions:
    result = analyze_question(question)
    results.append({
        'question': question,
        'summary': result.analysis.summary,
        'insights': result.analysis.key_insights[:2]  # Top 2 insights
    })

# Display results
for i, r in enumerate(results, 1):
    print(f"\n{i}. {r['question']}")
    print(f"   📋 {r['summary']}")
    for insight in r['insights']:
        print(f"   💡 {insight}")
```

## 🔍 Available Data

### Core Tables

- **Claims Table**: Main case information, status, stages, applicant details
- **Events Table**: Case status changes, abandonments, completions
- **Messages Table**: Communication history between users and system
- **Partner Table**: Law firm and clinic information
- **Test Applicants Table**: Test data exclusions

For detailed schema information, see [Database Schemas](docs/database_schemas.md).

## 🎯 Sample Questions

### Operational Metrics
```python
# Volume analysis
analyze_question("How many claims were created each day this month?")

# Processing efficiency
analyze_question("What's the average time from creation to completion?")

# Stage analysis
analyze_question("How many claims are stuck in each processing stage?")
```

### Partner Performance
```python
# Partner comparison
analyze_question("Which partners have the most active claims?")

# Regional analysis
analyze_question("How do completion rates vary by partner region?")

# Performance trends
analyze_question("How has partner engagement changed over time?")
```

### AI Impact Analysis
```python
# AI vs manual comparison
analyze_question("Compare processing times for AI-enabled vs manual claims")

# AI adoption trends
analyze_question("What percentage of claims use AI assistance each month?")

# AI effectiveness
analyze_question("Do AI-enabled claims have better completion rates?")
```

### Communication Analysis
```python
# Response times
analyze_question("What's the average response time to applicant messages?")

# Message volume
analyze_question("Show daily message volume trends over the last month")

# Engagement patterns
analyze_question("How many messages are exchanged per claim on average?")
```

## 📈 Visualization Recommendations

The service automatically suggests appropriate visualizations:

| Data Type | Recommended Charts | Use Case |
|-----------|-------------------|----------|
| Time Series | Line Chart | Trends over time |
| Categories | Bar Chart | Comparing groups |
| Distributions | Histogram | Value distributions |
| Correlations | Scatter Plot | Relationships |
| Geographic | Heatmap | Regional patterns |
| Statistical | Box Plot | Outlier analysis |

```python
result = analyze_question("Show weekly claim trends")

# Get visualization suggestions
for viz in result.analysis.visualizations_suggested:
    print(f"📊 Suggested: {viz}")

# Example visualization with matplotlib
if "line_chart" in result.analysis.visualizations_suggested:
    import matplotlib.pyplot as plt
    # Use the raw data from result.raw_data_preview
    # to create your visualization
```

## 🔧 Advanced Features

### Query Validation

```python
service = AnalyticsService()

# Validate a custom SQL query
validation = service.validate_query("""
    SELECT COUNT(*) FROM {{CLAIMS_TABLE}}
    WHERE created_at >= current_date - interval '30 days'
""")

print(f"Valid: {validation['valid']}")
if validation['issues']:
    print("Issues:", validation['issues'])
if validation['warnings']:
    print("Warnings:", validation['warnings'])
```

### Custom SQL Generation

```python
from lexter_copilot.services.analytics.agent import invoke_sql_agent

# Generate SQL for complex questions
sql_result = invoke_sql_agent(
    question="What's the correlation between partner size and claim success rate?",
    context={
        "focus": "statistical_analysis",
        "include_confidence_intervals": True
    }
)

print(f"Generated SQL: {sql_result.generated_sql}")
print(f"Confidence: {sql_result.confidence}")
print(f"Reasoning: {sql_result.reasoning}")
```

### Direct Data Analysis

```python
from lexter_copilot.services.analytics.agent import invoke_analysis_agent
import pandas as pd

# Analyze your own DataFrame
df = pd.read_csv("my_data.csv")  # Your data
analysis = invoke_analysis_agent(
    question="What patterns do you see in this customer data?",
    query="Custom data load",
    data=df,
    row_count=len(df),
    columns=list(df.columns)
)

print(analysis.summary)
for insight in analysis.key_insights:
    print(f"• {insight}")
```

## 🚨 Error Handling

```python
result = analyze_question("Your question here")

if not result.success:
    print(f"❌ Analysis failed: {result.error_message}")

    # Check SQL generation
    if result.sql_query.confidence < 0.5:
        print("💡 Try rephrasing your question more specifically")

    # Check data availability
    if result.row_count == 0:
        print("💡 No data found - try broadening your criteria")
else:
    print(f"✅ Analysis completed: {result.row_count} rows analyzed")
```

## 🔌 Integration Examples

### Streamlit Dashboard

```python
import streamlit as st
from lexter_copilot.services.analytics import analyze_question

st.title("Legal Analytics Dashboard")

# User input
question = st.text_input("Ask a question about your data:")

if question:
    with st.spinner("Analyzing..."):
        result = analyze_question(question)

    if result.success:
        st.success(f"Found {result.row_count} records")
        st.write("**Summary:**", result.analysis.summary)

        st.write("**Key Insights:**")
        for insight in result.analysis.key_insights:
            st.write(f"• {insight}")

        # Show SQL query in expander
        with st.expander("View Generated SQL"):
            st.code(result.sql_query.generated_sql, language="sql")

        # Data quality notes
        if result.analysis.data_quality_notes:
            st.warning(f"Data Quality: {result.analysis.data_quality_notes}")
    else:
        st.error(f"Analysis failed: {result.error_message}")
```

### Jupyter Notebook

```python
from lexter_copilot.services.analytics import analyze_question
import matplotlib.pyplot as plt
import seaborn as sns

# Quick analysis
result = analyze_question("Show daily claim volume for the last month")

print(f"📊 {result.analysis.summary}")

# Create visualization if data is available
if result.raw_data_preview and "line_chart" in result.analysis.visualizations_suggested:
    df = pd.DataFrame(result.raw_data_preview)

    plt.figure(figsize=(12, 6))
    # Your plotting code here based on the data structure
    plt.title("Daily Claim Volume Trend")
    plt.show()

# Follow-up analysis
if result.analysis.follow_up_questions:
    print("\n🔍 Suggested follow-up questions:")
    for i, question in enumerate(result.analysis.follow_up_questions, 1):
        print(f"{i}. {question}")
```

### REST API Integration

```python
from flask import Flask, jsonify, request
from lexter_copilot.services.analytics import analyze_question

app = Flask(__name__)

@app.route('/analytics', methods=['POST'])
def analytics_endpoint():
    data = request.get_json()
    question = data.get('question')

    if not question:
        return jsonify({'error': 'Question is required'}), 400

    try:
        result = analyze_question(question)

        return jsonify({
            'success': result.success,
            'summary': result.analysis.summary,
            'insights': result.analysis.key_insights,
            'row_count': result.row_count,
            'execution_time': result.execution_time,
            'visualizations': result.analysis.visualizations_suggested,
            'follow_up_questions': result.analysis.follow_up_questions
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
```

## ⚡ Performance Tips

### Query Optimization
```python
# Good: Specific time ranges
analyze_question("How many claims were created in January 2024?")

# Avoid: Open-ended queries
analyze_question("Show me all claims ever created")  # Too broad
```

### Efficient Patterns
```python
# Use specific filters
analyze_question("How many BPC claims were completed last week?")

# Include relevant context
analyze_question("Compare partner performance for consumer airline cases in Q1")

# Be specific about metrics
analyze_question("What's the median processing time for claims in the analysis stage?")
```

## 🧪 Testing

### Unit Tests
```python
import pytest
from lexter_copilot.services.analytics import AnalyticsService

def test_basic_analysis():
    service = AnalyticsService()
    result = service.analyze_question("How many claims exist?")

    assert result.success
    assert result.row_count >= 0
    assert len(result.analysis.summary) > 0

def test_sql_generation():
    from lexter_copilot.services.analytics.agent import invoke_sql_agent

    sql_result = invoke_sql_agent("Count active claims")

    assert "SELECT" in sql_result.generated_sql.upper()
    assert sql_result.confidence > 0.5
    assert len(sql_result.tables_used) > 0
```

### Integration Tests
```python
def test_end_to_end_analysis():
    questions = [
        "How many claims were created today?",
        "What's the distribution of claim statuses?",
        "Which partner created the most claims this month?"
    ]

    for question in questions:
        result = analyze_question(question)
        assert result.success or result.error_message  # Should either succeed or have clear error
```

## 🔒 Security & Privacy

- All queries are executed through the secure Data Lake Service
- Test data is automatically excluded from production analytics
- No sensitive applicant data is exposed in logs
- Query validation prevents SQL injection attempts
- Results can be configured to exclude raw data

## 📚 API Reference

### Core Classes

- **`AnalyticsService`**: Main service class for analytics operations
- **`AnalyticsQuery`**: Input schema for analytics requests
- **`AnalyticsResult`**: Complete result with insights and metadata
- **`AnalyticsConfig`**: Configuration options for the service

### Key Functions

- **`analyze_question(question: str)`**: Quick analysis of natural language questions
- **`create_analytics_service()`**: Factory function for configured service instances
- **`invoke_sql_agent()`**: Direct access to SQL generation
- **`invoke_analysis_agent()`**: Direct access to data analysis

See the [API Documentation](docs/api_reference.md) for complete details.

## 🆘 Troubleshooting

### Common Issues

| Problem | Solution |
|---------|----------|
| "No data returned" | Check date ranges and filters in your question |
| "Query generation failed" | Rephrase question more specifically |
| "Timeout error" | Add date filters to limit data scope |
| "Invalid SQL" | Review table names and column references |

### Debug Mode

```python
import logging
logging.getLogger('lexter_copilot.services.analytics').setLevel(logging.DEBUG)

result = analyze_question("Your question", debug=True)
```

### Getting Help

1. Check the [FAQ](docs/faq.md)
2. Review [Database Schemas](docs/database_schemas.md)
3. Try the sample questions provided
4. Use query validation for custom SQL

## 🚀 What's Next?

- **Enhanced AI Models**: More sophisticated query understanding
- **Real-time Analytics**: Live data streaming and alerts
- **Custom Visualizations**: Built-in charting capabilities
- **Advanced Statistics**: Machine learning insights
- **Natural Language Reporting**: Automated report generation

## 📄 License

This service is part of the Lexter Copilot API platform.

---

**Need help?** Check out the [documentation](docs/) or reach out to the development team.

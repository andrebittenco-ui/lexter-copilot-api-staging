# Analytics Service Documentation

## Overview

The Analytics Service provides intelligent data analysis capabilities by combining natural language queries with AI-powered SQL generation and data analysis. It integrates with the Data Lake Service to execute queries and uses LangChain agents to provide insights.

## Key Features

- **Natural Language to SQL**: Convert natural language questions into optimized SQL queries
- **Intelligent Data Analysis**: AI-powered analysis of query results with insights and recommendations
- **Multi-Query Support**: Supports various types of analytics (aggregation, trends, comparisons, etc.)
- **Data Quality Assessment**: Automatic detection and reporting of data quality issues
- **Follow-up Suggestions**: Intelligent suggestions for related questions and deeper analysis

## Architecture

```
User Question → SQL Query Agent → Data Lake Query → Data Analysis Agent → Insights & Answers
```

1. **SQL Query Agent**: Analyzes the natural language question and generates appropriate SQL
2. **Data Lake Service**: Executes the SQL query against AWS Athena
3. **Data Analysis Agent**: Analyzes the returned data and generates insights
4. **Results**: Comprehensive analysis with summaries, insights, and recommendations

## Quick Start

```python
from lexter_copilot.services.analytics import analyze_question

# Simple usage
result = analyze_question("How many claims were created last month?")
print(result.analysis.summary)

# Advanced usage with custom configuration
from lexter_copilot.services.analytics import AnalyticsService, AnalyticsQuery

service = AnalyticsService()
query = AnalyticsQuery(
    question="What's the trend in claim completion rates over the last 6 months?",
    additional_context={"focus": "completion_trends"}
)
result = service.analyze(query)
```

## Database Schema Overview

The Analytics Service has access to the main data lake tables through the Data Lake Service. Below are the key tables and their schemas:

### Core Tables

- **Claims Table**: Main case information
- **Events Table**: Case status changes and events
- **Messages Table**: Communication history
- **Partner Table**: Partner configuration
- **Test Applicants Table**: Test data exclusions

For detailed schema information, see the individual schema files in this directory.

## Query Types

The service supports several types of analytical queries:

### Aggregation Queries
- Count, sum, average calculations
- Grouping and filtering operations
- Example: "How many claims were created by each partner last month?"

### Trend Analysis
- Time series analysis
- Growth/decline patterns
- Example: "Show the trend in weekly claim submissions over the last quarter"

### Comparison Analysis
- Period-over-period comparisons
- Cohort analysis
- Example: "Compare claim approval rates between Q1 and Q2"

### Distribution Analysis
- Data distribution patterns
- Statistical analysis
- Example: "What's the distribution of claim processing times?"

### Correlation Analysis
- Relationship analysis
- Dependency identification
- Example: "Is there a correlation between partner size and claim success rate?"

## Configuration

The service can be configured through the `AnalyticsConfig` schema:

```python
from lexter_copilot.services.analytics.schemas import AnalyticsConfig

config = AnalyticsConfig(
    max_rows_preview=50,
    include_raw_data=True,
    enable_query_validation=True,
    default_query_timeout=600
)
```

## Best Practices

### Question Formulation
- Be specific about time periods: "last month", "Q1 2024", etc.
- Specify metrics clearly: "completion rate", "average time", etc.
- Include context when needed: "for BPC claims", "excluding test cases", etc.

### Performance Optimization
- Use date filters to limit data scope
- Be specific about required aggregation levels
- Consider using sampling for exploratory analysis

### Data Quality
- Review data quality notes in results
- Validate results against known benchmarks
- Consider data completeness when interpreting results

## Error Handling

The service provides comprehensive error handling:

```python
result = analyze_question("Your question here")

if not result.success:
    print(f"Analysis failed: {result.error_message}")
else:
    print(f"Analysis completed successfully with {result.row_count} rows")
```

## Integration Examples

### With Streamlit Dashboards
```python
import streamlit as st
from lexter_copilot.services.analytics import analyze_question

user_question = st.text_input("Ask a question about your data:")
if user_question:
    result = analyze_question(user_question)
    st.write(result.analysis.summary)

    for insight in result.analysis.key_insights:
        st.write(f"• {insight}")
```

### With Jupyter Notebooks
```python
from lexter_copilot.services.analytics import AnalyticsService
import matplotlib.pyplot as plt

service = AnalyticsService()
result = service.analyze_question("Show monthly claim trends")

# The service suggests visualization types
if "line_chart" in result.analysis.visualizations_suggested:
    # Create your visualization based on the returned data
    pass
```

## Troubleshooting

### Common Issues

1. **Query Generation Fails**
   - Check if the question is specific enough
   - Verify table names and column references
   - Review the reasoning in `sql_query.reasoning`

2. **No Data Returned**
   - Check date ranges in your question
   - Verify filters are not too restrictive
   - Review `data_quality_notes` for insights

3. **Performance Issues**
   - Add date filters to limit data scope
   - Use specific filters rather than broad queries
   - Consider using LIMIT clauses for exploration

### Debug Mode

Enable detailed logging for troubleshooting:

```python
import logging
logging.getLogger('lexter_copilot.services.analytics').setLevel(logging.DEBUG)

result = analyze_question("Your question", debug=True)
```

## Advanced Usage

### Custom SQL Generation
```python
from lexter_copilot.services.analytics.agent import sql_query_agent

sql_result = sql_query_agent.invoke({
    "question": "Custom complex question",
    "context": "Additional business context"
})
```

### Direct Data Analysis
```python
from lexter_copilot.services.analytics.agent import data_analysis_agent
import pandas as pd

df = pd.read_sql("SELECT * FROM claims LIMIT 100", connection)
analysis = data_analysis_agent.invoke({
    "data": df,
    "question": "What patterns do you see in this data?"
})
```

# Sample Questions for SQL RAG and Agents Flows

Use these prompts to exercise the app and rebuild the knowledge base.

> **Note**: The SQL RAG tab now dynamically generates schema-aware sample questions based on your uploaded dataset. Use the "Refresh Analysis Prompts" button to get questions tailored to your current data columns.

## SQL RAG Questions (dataset-driven)
- What percentage of transactions are fraud?
- Show the top 10 largest fraud transactions.
- Average amount by transaction type, sorted descending.
- How many transactions have oldbalanceDest = 0 but newbalanceDest > 0?
- List accounts with more than 3 frauds and their total fraud amount.
- Compute fraud rate by transaction type and sort from highest to lowest.

## Agents Flow Questions (multi-agent workflows)
- Run the SQL RAG workflow to show the top 10 largest fraud transactions (include SQL and critique).
- Find accounts with more than 3 frauds and explain why they are risky.
- Generate SQL to compute fraud rate by transaction type and explain the results.
- Identify transactions where oldbalanceDest = 0 but newbalanceDest > 0 and summarize the anomaly.
- Summarize the SQL RAG workflow steps in plain English and highlight where errors might occur.
